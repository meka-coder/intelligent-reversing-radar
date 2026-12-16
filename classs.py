from typing import Optional


class SerialDevice:
    """Base class for all devices controlled through Serial."""

    def __init__(self, serial_conn):
        self.serial = serial_conn

    def _send(self, command: str) -> None:
        """Send a newline-terminated command."""

        if not self.serial.is_open:
            raise ConnectionError("Serial connection is closed.")

        self.serial.write(f"{command}\n".encode("ascii"))


class LEDIndicator(SerialDevice):
    """Control one LED."""

    VALID_PREFIXES = {"R", "Y", "G"}

    def __init__(self, serial_conn, prefix: str):
        super().__init__(serial_conn)

        prefix = prefix.upper()

        if prefix not in self.VALID_PREFIXES:
            raise ValueError(
                f"Invalid LED prefix '{prefix}'. "
                f"Expected one of {self.VALID_PREFIXES}."
            )

        self.prefix = prefix
        self._state: Optional[int] = None

    def set_state(self, state: int) -> None:
        """Set LED state to ON (1) or OFF (0)."""

        if state not in (0, 1):
            raise ValueError("LED state must be 0 or 1.")

        # Don't send the same command repeatedly.
        if self._state == state:
            return

        self._send(f"{self.prefix}{state}")
        self._state = state

    @property
    def state(self) -> Optional[int]:
        return self._state


class ServoMotor(SerialDevice):
    """Control a servo motor."""

    def __init__(self, serial_conn):
        super().__init__(serial_conn)

        self._angle: Optional[int] = None

    def rotate(self, angle: int) -> None:
        """Move servo to an angle between 0 and 180 degrees."""

        angle = max(0, min(180, int(angle)))

        # Don't send the same angle repeatedly.
        if self._angle == angle:
            return

        self._send(f"S{angle}")
        self._angle = angle

    @property
    def angle(self) -> Optional[int]:
        return self._angle


class BuzzerDevice(SerialDevice):
    """
    Control buzzer operating modes.

    Modes:
        OFF
        SLOW
        FAST
        CONTINUOUS
    """

    VALID_MODES = {
        "OFF",
        "SLOW",
        "FAST",
        "CONTINUOUS",
    }

    COMMANDS = {
        "OFF": "B0",
        "CONTINUOUS": "B1",
        "FAST": "B2",
        "SLOW": "B3",
    }

    def __init__(self, serial_conn):
        super().__init__(serial_conn)

        # None means that no command has been sent yet.
        self._mode: Optional[str] = None

    def set_mode(self, mode: str) -> None:
        """Set the buzzer operating mode."""

        mode = mode.upper()

        if mode not in self.VALID_MODES:
            raise ValueError(
                f"Invalid buzzer mode '{mode}'. "
                f"Expected one of {self.VALID_MODES}."
            )

        # Don't send the same command repeatedly.
        if self._mode == mode:
            return

        self._send(self.COMMANDS[mode])
        self._mode = mode

    @property
    def mode(self) -> Optional[str]:
        return self._mode