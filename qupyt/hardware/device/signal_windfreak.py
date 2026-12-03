import logging
from typing import Any

from pydantic import validate_call

from qupyt.exceptions import ConfigurationError
from qupyt.utils.decorators import coerce_device_config_shape, loop_inputs
from qupyt.utils.imports import install_hint
from qupyt.utils.types import ParameterInput

from .signal_source import SignalSource

logger = logging.getLogger(__name__)


class WindFreakSNV(SignalSource, device_types=("WindFreakSNV",)):
    def __init__(self, address: str, configuration: dict[str, Any]) -> None:
        with install_hint("windfreak"):
            import serial

        self.address: str = address
        super().__init__(configuration)
        try:
            self.instance: serial.Serial = serial.Serial(self.address, timeout=1)
            logger.info(f"Connected to WindFreak on {address}", extra={"right": "done"})
        except serial.SerialException:
            logger.error(
                f"Connection to WindFreak on {address}", extra={"right": "failed"}
            )
            raise

        try:
            self._set_power_level(1)
        except serial.SerialException:
            logger.exception(
                f"Setting initial power level on WindFreak {self.address}",
                extra={"right": "failed"},
            )
            self.instance.close()
            raise

        self.attribute_map["power_level"] = self._set_power_level
        self.attribute_map["output_on_off"] = self._set_output_on_off

    def __repr__(self) -> str:
        return f"WindFreak(address: {self.address})"

    def __str__(self) -> str:
        return f"Signal source of type (synth-nv) WindFreak(address: {self.address})"

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_amplitude(self, amplitude: ParameterInput) -> None:
        _channel, amplitude = amplitude
        self.instance.write(f"a{amplitude}".encode())  # min 0 , max 63
        logger.info("WindFreak set amplitude to", extra={"right": amplitude})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_frequency(self, frequency: ParameterInput) -> None:
        _channel, frequency = frequency
        frequency_mhz = frequency / 1.0e6
        self.instance.write(f"f{round(frequency_mhz, 1)}".encode())
        logger.info("WindFreak set frequency (MHz) to", extra={"right": frequency_mhz})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_power_level(self, power_level: ParameterInput) -> None:
        # High - 1, Low - 0
        _channel, power_level = power_level
        self.instance.write(f"h{power_level}".encode())
        logger.info("WindFreak set power level to", extra={"right": power_level})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_output_on_off(self, on_off: ParameterInput) -> None:
        _channel, on_off = on_off
        if on_off not in (0, 1):
            error = ConfigurationError("output_on_off", on_off, [0, 1, True, False])
            logger.error(error)
            raise error
        on_off = int(on_off)
        self.instance.write(f"o{on_off}".encode())
        logger.info("WindFreak set output to", extra={"right": "on" if on_off == 1 else "off"})

    def close(self) -> None:
        self.instance.close()
        logger.info("Closed WindFreak instance", extra={"right": "done"})


class WindFreakHDM(SignalSource, device_types=("WindFreakHDM",)):
    def __init__(self, address: str, configuration: dict[str, Any]) -> None:
        with install_hint("windfreak"):
            import serial

        self.address: str = address
        super().__init__(configuration)
        self.instance: serial.Serial = serial.Serial(self.address, timeout=1)
        try:
            self._set_power_level(1)
        except serial.SerialException:
            logger.exception(
                f"Setting initial power level on WindFreak {self.address}",
                extra={"right": "failed"},
            )
            self.instance.close()
            raise
        self.attribute_map["power_level"] = self._set_power_level
        self.attribute_map["output_on_off"] = self._set_output_on_off

    def __repr__(self) -> str:
        return f"WindFreakHDM(address: {self.address})"

    def __str__(self) -> str:
        return f"Signal source of type (synth-hd) WindFreakHDM(address: {self.address})"

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_amplitude(self, amplitude: ParameterInput) -> None:
        channel, amplitude = amplitude
        self.instance.write(f"C{channel}".encode())
        self.instance.write(f"W{amplitude}".encode())  # min 0 , max 63
        logger.info("WindFreak set amplitude to", extra={"right": amplitude})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_frequency(self, frequency: ParameterInput) -> None:
        channel, frequency = frequency
        self.instance.write(f"C{channel}".encode())
        frequency_mhz = frequency / 1.0e6
        self.instance.write(f"f{round(frequency_mhz, 8)}".encode())
        logger.info("WindFreak set frequency (MHz) to", extra={"right": frequency_mhz})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_power_level(self, power_level: ParameterInput) -> None:
        # High - 1, Low - 0
        _channel, power_level = power_level
        self.instance.write(f"h{power_level}".encode())
        logger.info("WindFreak set power level to", extra={"right": power_level})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_output_on_off(self, on_off: ParameterInput) -> None:
        _channel, on_off = on_off
        if on_off not in (0, 1):
            error = ConfigurationError("output_on_off", on_off, [0, 1, True, False])
            logger.error(error)
            raise error
        on_off = int(on_off)
        self.instance.write(f"o{on_off}".encode())
        logger.info("WindFreak set output to", extra={"right": "on" if on_off == 1 else "off"})

    def close(self) -> None:
        self.instance.close()
        logger.info("Closed WindFreak instance", extra={"right": "done"})


class WindFreakOfficial(SignalSource, device_types=("WindFreak",)):
    def __init__(self, address: str, configuration: dict[str, Any]) -> None:
        with install_hint("windfreak"):
            from windfreak import SynthHD

        self.address = address
        super().__init__(configuration)
        self.instance = SynthHD(self.address)
        self.instance.init()
        # self._set_power_level(1)
        # self.attribute_map["power_level"] = self._set_power_level
        self.attribute_map["output_on_off"] = self._set_output_on_off
        self._set_output_on_off(("channel_0", True))
        self._set_output_on_off(("channel_1", True))

    def __repr__(self) -> str:
        return f"WindFreakMini(address: {self.address})"

    def __str__(self) -> str:
        return (
            f"Signal source of type (synth-mini) WindFreakMini(address: {self.address})"
        )

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_amplitude(self, amplitude: ParameterInput) -> None:
        channel, amplitude = amplitude
        channel = int(channel)
        amplitude = float(amplitude)
        self.instance[channel].power = amplitude
        logger.info(f"WindFreak set channel {channel} amplitude to", extra={"right": amplitude})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_frequency(self, frequency: ParameterInput) -> None:
        channel, frequency = frequency
        channel = int(channel)
        frequency = float(frequency)
        # might need rouding
        self.instance[channel].frequency = frequency
        logger.info(
            f"WindFreak set channel {channel} frequency (Hz) to", extra={"right": frequency}
        )

    # def _set_power_level(self, power_level: ParameterInput) -> None:
    #     # High - 1, Low - 0
    #     _channel, power_level = power_level
    #     self.instance.write(f"h{power_level}".encode())
    #     logger.info("WindFreak set power level to", extra={"right": power_level})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_output_on_off(self, on_off: ParameterInput) -> None:
        channel, on_off = on_off
        channel = int(channel)
        on_off = on_off == 1
        self.instance[channel].enable = on_off
        logger.info("WindFreak set output to", extra={"right": "on" if on_off == 1 else "off"})

    def close(self) -> None:
        self.instance.close()
        logger.info("Closed WindFreak instance", extra={"right": "done"})


class WindFreakSHDMini(SignalSource, device_types=("WindFreakSHDMini",)):
    def __init__(self, address: str, configuration: dict[str, Any]) -> None:
        with install_hint("windfreak"):
            import serial

        self.address = address
        super().__init__(configuration)
        self.instance = serial.Serial(self.address, timeout=1)
        try:
            self._set_power_level(1)
        except serial.SerialException:
            logger.exception(
                f"Setting initial power level on WindFreak {self.address}",
                extra={"right": "failed"},
            )
            self.instance.close()
            raise
        self.attribute_map["power_level"] = self._set_power_level
        self.attribute_map["output_on_off"] = self._set_output_on_off

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_amplitude(self, amplitude: ParameterInput) -> None:
        channel, amplitude = amplitude
        channel = int(channel)
        amplitude = float(amplitude)
        self.instance.write(f"W{amplitude}".encode())  # min -13.000, max 20.000
        logger.info("WindFreak set amplitude to", extra={"right": amplitude})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_frequency(self, frequency: ParameterInput) -> None:
        channel, frequency = frequency
        channel = int(channel)
        frequency = float(frequency)
        frequency_mhz = frequency / 1.0e6
        self.instance.write(f"f{round(frequency_mhz, 8)}".encode())
        logger.info("WindFreak set frequency (MHz) to", extra={"right": frequency_mhz})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_power_level(self, power_level: ParameterInput) -> None:
        _channel, power_level = power_level
        # High - 1, Low - 0;  only in high power mode the output actually changes with the assigned dBm
        self.instance.write(f"h{power_level}".encode())
        logger.info("WindFreak set power level to", extra={"right": power_level})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def _set_output_on_off(self, on_off: ParameterInput) -> None:
        _channel, on_off = on_off
        if on_off not in (0, 1):
            error = ConfigurationError("output_on_off", on_off, [0, 1, True, False])
            logger.error(error)
            raise error
        on_off = int(on_off)
        self.instance.write(f"E{on_off}".encode())
        logger.info("WindFreak set output to", extra={"right": "on" if on_off == 1 else "off"})

    def __repr__(self) -> str:
        return f"WindFreak SynthHD Mini (address: {self.address})"

    def __str__(self) -> str:
        return f"Signal source of type WindFreak SynthHD Mini (address: {self.address})"

    def close(self) -> None:
        self.instance.close()
        logger.info("Closed WindFreak SynthHD Mini instance", extra={"right": "done"})
