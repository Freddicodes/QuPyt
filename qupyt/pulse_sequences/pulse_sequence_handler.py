"""
This file handles the use of different synchronisers.
By reading the parameters passed through the instructions file
"""

import importlib.util
import logging
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Protocol, cast

from qupyt.config import get_settings

logger = logging.getLogger(__name__)


# pylint: disable=too-few-public-methods
class UserPulseSeqProtocol(Protocol):
    """
    Protocol to define that every generate_sequence
    function takes a dict as input and returns either
    None or another dict.
    """

    def generate_sequence(self, params: dict[str, Any]) -> dict[str | Any] | None:
        """
        Args:
            params: Input to pass the parameters needed to constuct the pulse
                sequence.

        Returns:
            Either returns a dictionary with updated, or dependent parameters,
            or None.
        """


def _load_module_from_path(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("user_pulse_seq", path)
    if spec is None or spec.loader is None:
        error = ImportError(f"Module user_pulse_seq cannot be loaded from path {path}")
        logger.error(error)
        raise error
    module = importlib.util.module_from_spec(spec)
    # Ensure the loader can execute the module
    if hasattr(spec.loader, "exec_module"):
        # dataclasses (and typing) look the module up in sys.modules.
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            logger.exception(
                f"Loading user pulse sequence {path}", extra={"right": "failed"}
            )
            sys.modules.pop(spec.name, None)
            raise
    else:
        error = ImportError("The loader for user_pulse_seq doesn't support execution")
        logger.error(error)
        raise error
    return module


def write_user_ps(path: Path, params: dict[str, Any]) -> dict[str, Any] | None:
    """
    Load user specified pulse sequence definition and
    execute it to generate the pulse sequence.
    """
    old_sequence_files = get_settings().sequence_dir.glob("sequence_*.yaml")
    for old_sequence_file in old_sequence_files:
        # remove files of previous runs
        old_sequence_file.unlink()

    user_ps = cast(UserPulseSeqProtocol, _load_module_from_path(path))
    dependent_parameters = user_ps.generate_sequence(params)
    return dependent_parameters


def update_params_dict(
    params: dict[str, Any], update_params: dict[str, Any] | None
) -> dict[str, Any]:
    """
    Update the parameters dictonary. This is done via recursion to reach
    nested parameter dicts without overwriting the full config.

    Args:
        params: Full configuration dictionary to be updated.
        update_params: dictionary with the values to be updated.
    """
    if update_params is None:
        return params
    for key, value in update_params.items():
        if isinstance(value, dict):
            existing = params.get(key, {})
            params[key] = update_params_dict(
                existing if isinstance(existing, dict) else {}, value
            )
        else:
            params[key] = value
    return params
