from typing import Any, ClassVar


class ConfigurationError(Exception):
    """Error type to be raised for hardware misconfigurations"""

    def __init__(self, config_param: Any, value: Any, valid_values: Any) -> None:
        self.config_param = config_param
        self.value = value
        self.valid_values = valid_values
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        return (
            f"Invalid configuration values!\n"
            f"It seems you tried to configure {self.config_param} as {self.value}\n"
            f"Try using one of the following configuration options instead:\n\n"
            " ===>   "
            f"{self.valid_values}\n\n"
        )

    def __reduce__(self) -> str | tuple[Any, ...]:
        return (type(self), (self.config_param, self.value, self.valid_values))


class UnknownHardwareTypeError(Exception):
    """A registry was asked for a name that no class registered."""

    kind: ClassVar[str] = "hardware"  # overridden per family

    def __init__(self, value: str, valid_values: list[str]) -> None:
        self.value: str = value
        self.valid_values: list[str] = valid_values

    def __str__(self) -> str:
        return f"Unknown {self.kind} type {self.value!r}. Available: {self.valid_values}"


class UnknownSensorError(UnknownHardwareTypeError):
    """Raised by :meth:`Sensor.create` for an unregistered sensor name."""

    kind = "sensor"


class UnknownSynchroniserError(UnknownHardwareTypeError):
    """Raised by :meth:`Synchroniser.create` for an unregistered synchroniser name."""

    kind = "synchroniser"


class UnknownDeviceError(UnknownHardwareTypeError):
    """Raised by :meth:`Device.create` for an unregistered device name."""

    kind = "device"


class PulseSequenceError(Exception):
    "PulseStreamer sequence definintion contains non valid input (amplitude, frequency,...)"
