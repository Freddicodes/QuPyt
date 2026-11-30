"""
Contains all decorators used across QuPyt
"""

from collections.abc import Callable
from functools import wraps

from qupyt.utils.types import ChannelValue, ParameterInput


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
        raise ValueError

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
                raise ValueError(
                    f"Invalid channel name: {channel_name!r}; expected 'channel_<n>'."
                )
            if isinstance(value, str):
                try:
                    value = float(value)
                except ValueError:
                    pass  # a real string option, e.g. "gate"
            func(self, (channel, value))

    return wrapper
