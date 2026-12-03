"""
Contains all decorators used across QuPyt
"""

import logging
from collections.abc import Callable
from functools import wraps

from qupyt.utils.types import ChannelValue, ParameterInput

logger = logging.getLogger(__name__)


def coerce_device_config_shape[S, R](
    func: Callable[[S, list[ChannelValue]], R],
) -> Callable[[S, ParameterInput], R]:
    """
    Coerces specific configuration input
    to QuPyt devices to adhere to a unified shape.
    User configuration can thus be kept simple.
    Their shape is adapted in this decorator.

    Raises:
        ValueError
    """

    @wraps(func)
    def wrapper(self: S, arg: ParameterInput) -> R:
        if isinstance(arg, list):
            return func(self, arg)
        if isinstance(arg, tuple):
            return func(self, [arg])
        if isinstance(arg, (float, int, str)):
            return func(self, [("channel_1", arg)])
        error = ValueError(f"Unsupported parameter input {arg!r}")
        logger.error(error)
        raise error

    return wrapper


def loop_inputs[S](
    func: Callable[[S, ChannelValue], None],
) -> Callable[[S, list[ChannelValue]], None]:
    """
    Call ``func`` once per ``(channel_name, value)`` pair, with the channel
    number (``"channel_2"`` -> ``"2"``) and numeric strings converted to float.

    Raises:
        ValueError: If a channel name does not end in a number.
    """

    @wraps(func)
    def wrapper(self: S, arg: list[ChannelValue]) -> None:
        for channel_name, value in arg:
            channel = str(channel_name).split("_")[-1]
            if not channel.isdigit():
                error = ValueError(
                    f"Invalid channel name: {channel_name!r}; expected 'channel_<n>'."
                )
                logger.error(error)
                raise error
            if isinstance(value, str):
                try:
                    value = float(value)
                except ValueError:
                    # A real string option, e.g. "gate".
                    logger.debug(f"Keeping {value!r} as a string")
            func(self, (channel, value))

    return wrapper
