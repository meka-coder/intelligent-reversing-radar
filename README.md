# intelligent-reversing-radar
Intelligent reversing radar and safety system using Arduino (Ultrasonic sensor, Servo, Buzzer, LEDs) with Python-based real-time monitoring, median filtering, and hysteresis state machine.
# Intelligent Reversing Radar & Safety System

An embedded safety and obstacle-detection system built with **Arduino** and **Python**. It combines ultrasonic distance measurement with real-time signal filtering, a hysteresis-based state machine, and hardware actuation (LEDs, Buzzer, and Servo motor).

---

## Key Features

* **Non-Blocking Architecture:** Both the Arduino firmware (`millis()`-based) and the Python controller operate without blocking delays to ensure real-time responsiveness.
* **Noise Reduction (Median Filter):** Applies a rolling median filter (`FILTER_SIZE = 5`) in Python to eliminate erratic ultrasonic readings.
* **Hysteresis State Machine:** Prevents rapid state oscillation when an object hovers near zone boundaries.
* **Fail-Safe Mechanism:** Automatically detects sensor or serial communication timeouts (`> 1.0s`) and switches the system to a safe state.
* **Object-Oriented Hardware Abstraction:** Clean Python device classes (`LEDIndicator`, `ServoMotor`, `BuzzerDevice`) that prevent redundant serial commands.

---

## Hardware Pinout (Arduino)

| Component | Arduino Pin | Description |
| :--- | :---: | :--- |
| **Ultrasonic TRIG** | `D9` | Trigger pulse output |
| **Ultrasonic ECHO** | `D8` | Echo pulse input |
| **Red LED** | `D3` | Danger / Fail-Safe indicator |
| **Yellow LED** | `D4` | Warning zone indicator |
| **Green LED** | `D5` | Green zone indicator |
| **Buzzer** | `D6` | Audible alarm (`350 Hz`) |
| **Servo Motor** | `D7` | Safety barrier / actuator control |

---

## System States & Hysteresis Thresholds

| State | Distance Range | LEDs | Servo Angle | Buzzer Mode |
| :--- | :--- | :---: | :---: | :--- |
| **SAFE** | `> 50 cm` (Enters at `>= 52 cm`) | All OFF | `90°` (Open) | `OFF` |
| **GREEN** | `38 cm – 50 cm` (Enters at `<= 48 cm`) | Green ON | `90°` (Open) | `SLOW` |
| **WARNING** | `16 cm – 37 cm` (Enters at `<= 36 cm`) | Yellow ON | `90°` (Open) | `FAST` |
| **DANGER** | `<= 15 cm` (Exits at `>= 18 cm`) | Red ON | `0°` (Closed) | `CONTINUOUS` |
| **FAIL_SAFE** | Sensor timeout (`>= 1.0 s`) | Red ON | `90°` (Safe) | `OFF` |

---

## Serial Communication Protocol

* **Baud Rate:** `9600`
* **Arduino $\rightarrow$ Python:** Sends raw valid distance in centimeters as ASCII integers (`1` to `400`).
* **Python $\rightarrow$ Arduino:** Sends newline-terminated (`\n`) commands:
  * `R1` / `R0`: Red LED ON / OFF
  * `Y1` / `Y0`: Yellow LED ON / OFF
  * `G1` / `G0`: Green LED ON / OFF
  * `S<angle>`: Rotate Servo (`0` to `180`)
  * `B0` / `B1` / `B2` / `B3`: Buzzer OFF, Continuous, Fast, or Slow

---

## How to Run

### 1. Arduino Setup
1. Open the `.ino` file in the **Arduino IDE**.
2. Ensure the built-in `Servo` library is installed.
3. Connect your board and upload the firmware.

### 2. Python Setup
1. Install the required dependency:
   ```bash
   pip install pyserial
   ```
2. Update `SERIAL_PORT` in the main Python script if needed (default is `"COM3"`).
3. Ensure both the main script and `classs.py` are in the same directory, then run:
   ```bash
   python main.py
   ```
