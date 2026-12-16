import serial
import time
from enum import Enum, auto
from collections import deque
from statistics import median

from classs import (
    LEDIndicator,
    ServoMotor,
    BuzzerDevice,
)


# ============================================================
# CONFIGURATION
# ============================================================

SERIAL_PORT = "COM3"
BAUD_RATE = 9600

# If Python receives no valid distance for this amount of time,
# the system enters FAIL_SAFE.
SENSOR_TIMEOUT = 1.0  # seconds

# Maximum acceptable ultrasonic distance.
MAX_VALID_DISTANCE = 400


# ============================================================
# DISTANCE ZONES
# ============================================================

# Normal operating zones:

# SAFE:
# distance > 50 cm

# GREEN:
# 38 cm <= distance <= 50 cm

# WARNING:
# 15 cm < distance < 38 cm

# DANGER:
# distance <= 15 cm


# ============================================================
# HYSTERESIS
# ============================================================

# SAFE -> GREEN
# We leave SAFE only when distance falls to 48 cm or below.
SAFE_TO_GREEN = 48

# GREEN -> SAFE
# We return to SAFE only when distance reaches 52 cm or above.
GREEN_TO_SAFE = 52

# GREEN -> WARNING
# We leave GREEN only when distance reaches 36 cm or below.
GREEN_TO_WARNING = 36

# WARNING -> GREEN
# We return to GREEN only when distance reaches 40 cm or above.
WARNING_TO_GREEN = 40

# WARNING -> DANGER
# We enter DANGER at 15 cm or below.
WARNING_TO_DANGER = 15

# DANGER -> WARNING
# We leave DANGER only after reaching 18 cm or above.
DANGER_TO_WARNING = 18


# ============================================================
# SENSOR FILTER
# ============================================================

# Number of recent measurements used by the median filter.
FILTER_SIZE = 5

distance_buffer = deque(maxlen=FILTER_SIZE)


# ============================================================
# ACTUATOR POSITIONS
# ============================================================

SERVO_OPEN_ANGLE = 90
SERVO_CLOSED_ANGLE = 0

# Safe position used when sensor communication is lost.
SERVO_SAFE_ANGLE = 90


# ============================================================
# SYSTEM STATES
# ============================================================

class SystemState(Enum):
    STARTUP = auto()
    SAFE = auto()
    GREEN = auto()
    WARNING = auto()
    DANGER = auto()
    FAIL_SAFE = auto()


# ============================================================
# SERIAL CONNECTION
# ============================================================

try:

    arduino = serial.Serial(
        port=SERIAL_PORT,
        baudrate=BAUD_RATE,
        timeout=0
    )

    # Arduino usually resets when Serial is opened.
    time.sleep(2)

    arduino.reset_input_buffer()
    arduino.reset_output_buffer()

    print("==========================================")
    print("   Intelligent Safety System - V3")
    print("==========================================")
    print(f"Serial port : {SERIAL_PORT}")
    print(f"Baud rate   : {BAUD_RATE}")
    print("Status      : CONNECTED")
    print("==========================================")

except serial.SerialException as e:

    print(f"Serial connection failed: {e}")
    raise SystemExit(1)


# ============================================================
# DEVICES
# ============================================================

red_led = LEDIndicator(arduino, "R")
yellow_led = LEDIndicator(arduino, "Y")
green_led = LEDIndicator(arduino, "G")

buzzer = BuzzerDevice(arduino)
servo = ServoMotor(arduino)


# ============================================================
# SYSTEM VARIABLES
# ============================================================

current_state = SystemState.STARTUP

last_valid_distance = None
last_filtered_distance = None

last_sensor_time = time.monotonic()


# ============================================================
# LED CONTROL
# ============================================================

def set_leds(red: int, yellow: int, green: int) -> None:
    """Set all LEDs."""

    red_led.set_state(red)
    yellow_led.set_state(yellow)
    green_led.set_state(green)


# ============================================================
# STATE ACTIONS
# ============================================================

def enter_state(new_state: SystemState) -> None:
    """
    Change the system state and apply its actuator configuration.
    """

    global current_state

    if current_state == new_state:
        return

    old_state = current_state
    current_state = new_state

    print(
        f"[STATE] {old_state.name} -> {new_state.name}"
    )

    # --------------------------------------------------------
    # SAFE
    # --------------------------------------------------------

    if new_state == SystemState.SAFE:

        print("[SYSTEM] SAFE")

        set_leds(
            red=0,
            yellow=0,
            green=0
        )

        servo.rotate(SERVO_OPEN_ANGLE)

        buzzer.set_mode("OFF")

    # --------------------------------------------------------
    # GREEN
    # --------------------------------------------------------

    elif new_state == SystemState.GREEN:

        print("[SYSTEM] GREEN ZONE")

        set_leds(
            red=0,
            yellow=0,
            green=1
        )

        servo.rotate(SERVO_OPEN_ANGLE)

        # Slow intermittent alarm
        buzzer.set_mode("SLOW")

    # --------------------------------------------------------
    # WARNING
    # --------------------------------------------------------

    elif new_state == SystemState.WARNING:

        print("[SYSTEM] WARNING ZONE")

        set_leds(
            red=0,
            yellow=1,
            green=0
        )

        servo.rotate(SERVO_OPEN_ANGLE)

        # Fast intermittent alarm
        buzzer.set_mode("FAST")

    # --------------------------------------------------------
    # DANGER
    # --------------------------------------------------------

    elif new_state == SystemState.DANGER:

        print("[SYSTEM] DANGER ZONE")

        set_leds(
            red=1,
            yellow=0,
            green=0
        )

        servo.rotate(SERVO_CLOSED_ANGLE)

        # Continuous alarm
        buzzer.set_mode("CONTINUOUS")

    # --------------------------------------------------------
    # FAIL SAFE
    # --------------------------------------------------------

    elif new_state == SystemState.FAIL_SAFE:

        print("WARNING: FAIL-SAFE ACTIVATED")

        set_leds(
            red=1,
            yellow=0,
            green=0
        )

        servo.rotate(SERVO_SAFE_ANGLE)

        buzzer.set_mode("OFF")

    # --------------------------------------------------------
    # STARTUP
    # --------------------------------------------------------

    elif new_state == SystemState.STARTUP:

        set_leds(
            red=0,
            yellow=0,
            green=0
        )

        servo.rotate(SERVO_SAFE_ANGLE)

        buzzer.set_mode("OFF")


# ============================================================
# STATE MACHINE WITH HYSTERESIS
# ============================================================

def determine_next_state(distance: int) -> SystemState:
    """
    Determine next state using hysteresis.

    The hysteresis prevents rapid switching when the sensor
    fluctuates around a boundary.
    """

    global current_state

    # --------------------------------------------------------
    # SAFE
    # --------------------------------------------------------

    if current_state == SystemState.SAFE:

        # Remain SAFE until distance becomes sufficiently close.
        if distance <= SAFE_TO_GREEN:
            return SystemState.GREEN

        return SystemState.SAFE

    # --------------------------------------------------------
    # GREEN
    # --------------------------------------------------------

    elif current_state == SystemState.GREEN:

        # Move to SAFE only after reaching 52 cm.
        if distance >= GREEN_TO_SAFE:
            return SystemState.SAFE

        # Move to WARNING only after reaching 36 cm.
        if distance <= GREEN_TO_WARNING:

            if distance <= WARNING_TO_DANGER:
                return SystemState.DANGER

            return SystemState.WARNING

        return SystemState.GREEN

    # --------------------------------------------------------
    # WARNING
    # --------------------------------------------------------

    elif current_state == SystemState.WARNING:

        # Move to GREEN only after reaching 40 cm.
        if distance >= WARNING_TO_GREEN:
            return SystemState.GREEN

        # Move to DANGER at 15 cm or below.
        if distance <= WARNING_TO_DANGER:
            return SystemState.DANGER

        return SystemState.WARNING

    # --------------------------------------------------------
    # DANGER
    # --------------------------------------------------------

    elif current_state == SystemState.DANGER:

        # Stay in DANGER until distance reaches 18 cm.
        if distance < DANGER_TO_WARNING:
            return SystemState.DANGER

        # Once danger is cleared, go to WARNING.
        if distance < WARNING_TO_GREEN:
            return SystemState.WARNING

        # If object moved far enough away,
        # determine the appropriate safe state.
        if distance >= WARNING_TO_GREEN:

            if distance >= GREEN_TO_SAFE:
                return SystemState.SAFE

            return SystemState.GREEN

    # --------------------------------------------------------
    # STARTUP / FAIL SAFE
    # --------------------------------------------------------

    elif current_state in (
        SystemState.STARTUP,
        SystemState.FAIL_SAFE
    ):

        if distance > 50:
            return SystemState.SAFE

        elif distance >= 38:
            return SystemState.GREEN

        elif distance > 15:
            return SystemState.WARNING

        else:
            return SystemState.DANGER

    return SystemState.FAIL_SAFE


# ============================================================
# DISTANCE FILTER
# ============================================================

def filter_distance(distance: int) -> int:
    """
    Apply median filtering to recent sensor readings.

    Median filtering is useful against occasional abnormal
    ultrasonic measurements.
    """

    distance_buffer.append(distance)

    filtered = int(median(distance_buffer))

    return filtered


# ============================================================
# SERIAL SENSOR READER
# ============================================================

def process_serial_data() -> None:
    """
    Read all available Serial lines without blocking.
    """

    global last_valid_distance
    global last_filtered_distance
    global last_sensor_time

    while arduino.in_waiting > 0:

        raw_line = arduino.readline()

        if not raw_line:
            break

        try:

            line = raw_line.decode(
                "ascii",
                errors="ignore"
            ).strip()

        except Exception:

            continue

        # Ignore empty lines.
        if not line:
            continue

        # ----------------------------------------------------
        # Validate sensor data
        # ----------------------------------------------------

        if not line.isdigit():

            print(f"[Serial] Ignored: {line}")

            continue

        distance = int(line)

        # ----------------------------------------------------
        # Validate distance
        # ----------------------------------------------------

        if distance <= 0:
            continue

        if distance > MAX_VALID_DISTANCE:
            continue

        # ----------------------------------------------------
        # Valid raw sensor reading
        # ----------------------------------------------------

        last_valid_distance = distance
        last_sensor_time = time.monotonic()

        # ----------------------------------------------------
        # Apply median filter
        # ----------------------------------------------------

        filtered_distance = filter_distance(distance)

        last_filtered_distance = filtered_distance

        print(
            f"[SENSOR] Raw: {distance:3d} cm | "
            f"Filtered: {filtered_distance:3d} cm"
        )

        # ----------------------------------------------------
        # State machine
        # ----------------------------------------------------

        next_state = determine_next_state(
            filtered_distance
        )

        enter_state(next_state)


# ============================================================
# SENSOR TIMEOUT
# ============================================================

def check_sensor_timeout() -> None:
    """
    Detect loss of sensor data.
    """

    elapsed = time.monotonic() - last_sensor_time

    if elapsed >= SENSOR_TIMEOUT:

        if current_state != SystemState.FAIL_SAFE:

            print(
                f"Sensor timeout: "
                f"{elapsed:.2f}s without valid data"
            )

            enter_state(
                SystemState.FAIL_SAFE
            )


# ============================================================
# STARTUP
# ============================================================

enter_state(SystemState.STARTUP)

print("[SYSTEM] Waiting for sensor data...")


# ============================================================
# MAIN LOOP
# ============================================================

try:

    while True:

        # 1. Read Serial without blocking.
        process_serial_data()

        # 2. Check sensor communication.
        check_sensor_timeout()

        # 3. Small CPU-friendly pause.
        time.sleep(0.01)


# ============================================================
# SAFE SHUTDOWN
# ============================================================

except KeyboardInterrupt:

    print(
        "\n[SYSTEM] Keyboard interrupt received."
    )


except serial.SerialException as e:

    print(
        f"\nSerial communication error: {e}"
    )


except Exception as e:

    print(
        f"\nUnexpected error: {e}"
    )


finally:

    print(
        "[SYSTEM] Performing safe shutdown..."
    )

    try:

        set_leds(
            red=0,
            yellow=0,
            green=0
        )

        buzzer.set_mode("OFF")

        servo.rotate(
            SERVO_SAFE_ANGLE
        )

    except Exception as e:

        print(
            f"[Shutdown warning] {e}"
        )

    try:

        if arduino.is_open:
            arduino.close()

    except Exception:
        pass

    print(
        "[SYSTEM] Shutdown complete."
    )