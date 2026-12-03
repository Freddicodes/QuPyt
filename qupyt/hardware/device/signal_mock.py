import logging
from time import sleep
from typing import Any

from pydantic import validate_call

from qupyt.utils.decorators import (
    coerce_device_config_shape,
    loop_inputs,
)
from qupyt.utils.types import ParameterInput

from .signal_source import SignalSource

logger = logging.getLogger(__name__)


class MockSignalSource(
    SignalSource,
    device_types=("Mock",),
):
    def __init__(self, address: str, configuration: dict[str, Any]) -> None:
        self.address = address
        super().__init__(configuration)
        self.attribute_map["phase"] = self.set_phase

    def __repr__(self) -> str:
        return f"MockSignalSource(address: {self.address})"

    def __str__(self) -> str:
        return f"Signal source of type MockSignalSource(address: {self.address})"

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_frequency(self, frequency: ParameterInput) -> None:
        channel, frequency = frequency
        sleep(0.1)
        logger.info(f"Mock set frequency channel {channel} to", extra={"right": frequency})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_amplitude(self, amplitude: ParameterInput) -> None:
        channel, amplitude = amplitude
        sleep(0.1)
        logger.info(f"Mock set amplitude channel {channel} to", extra={"right": amplitude})

    @validate_call
    @coerce_device_config_shape
    @loop_inputs
    def set_phase(self, phase: ParameterInput) -> None:
        channel, phase = phase
        sleep(0.1)
        logger.info(f"Mock set phase channel {channel} to", extra={"right": phase})

    def close(self) -> None:
        pass
