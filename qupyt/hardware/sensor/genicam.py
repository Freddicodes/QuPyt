from typing import TYPE_CHECKING, Any

from qupyt.exceptions import ConfigurationError

from .base import Sensor

if TYPE_CHECKING:
    from qupyt.hardware.synchroniser.base import Synchroniser

import logging
from time import time

import numpy as np

from qupyt.utils.imports import install_hint

logger = logging.getLogger(__name__)


class GenICamHarvester(Sensor, sensor_types=("EoSense1.1CXP",)):
    """
    Sensor class implementation for all simple GenICam compliant cameras.
    This class relies on the excellent
    `harvesters <https://github.com/genicam/harvesters>`_ library.
    You will need to provide your own GenTL producer file for this to work.
    Check the recommendations `here <https://github.com/genicam/harvesters>`_
    or get it from your GenICam compliant camera manufacturer.

    Args:
        configuration: Configuration dictionary. Keys will be used
            to select setter methods from an attribute map dicionary to set
            associated values.

            Possible configuration values:

              - **exposure_time** (int, µs)
              - **image_roi** (list[int]): Region Of Interest of the sensor in
                the following format: [height, width, x_offset, y_offset].
                The roi_shape attribute of the :class:`Sensor` base class will
                be derived from this.
              - **GenTL_producer_cti** (string): Path to the GenTL producer (cti)
                file on your computer.

            Note that these configuration attributes extend those from the
            :class:`Sensor` base class.

    Note:
        Currently this class preconfigures the following:
          - **CXP link configuration**: CXP12_X4. This means the frame grabber expects
            to communicate via CoaXPress 12 on 4 lanes.
          - **pixel_format**: Mono10
          - **trigger_source**: Line0
          - **trigger_mode**: FrameStart

    Raises:
        FileNotFoundError: Raised by ``__init__`` if the GenTL producer
            file is not found.
    """

    def __init__(self, configuration: dict[str, Any]) -> None:
        with install_hint("genicam"):
            from harvesters.core import Harvester

        if not configuration or "GenTL_producer_cti" not in configuration:
            error = ConfigurationError(
                "GenTL_producer_cti",
                None,
                "the path to the GenTL producer (.cti) file (required)",
            )
            logger.error(error)
            raise error
        self.harvester = Harvester()
        self.cti_file = configuration["GenTL_producer_cti"]
        try:
            self.harvester.add_file(self.cti_file)
        except (FileNotFoundError, OSError) as err:
            logger.exception(
                "Finding GenTL producer file (.cti)", extra={"right": "failed"}
            )
            logger.exception(f"Tried to locate file at {self.cti_file}")
            raise err
        self.harvester.update()
        self.cam = self.harvester.create()
        try:
            self._configure(configuration)
        except BaseException:
            logger.exception("Configuring GenICam camera", extra={"right": "failed"})
            self.close()
            raise

    def _configure(self, configuration: dict[str, Any] | None) -> None:
        super().__init__(configuration)
        self.cam.remote_device.node_map.CxpLinkConfiguration.value = "CXP12_X4"
        self.cam.remote_device.node_map.PixelFormat.value = "Mono10"
        self.cam.remote_device.node_map.TriggerMode.value = "On"
        self.cam.remote_device.node_map.TriggerSource.value = "Line0"
        self.cam.remote_device.node_map.TriggerSelector.value = "FrameStart"
        self.cam.remote_device.node_map.ExposureTime.value = 20
        self.cam.remote_device.node_map.OffsetX.value = 0
        self.cam.remote_device.node_map.OffsetY.value = 0
        self.cam.remote_device.node_map.Height.value = 800
        self.cam.remote_device.node_map.Width.value = 1200
        self.roi_shape = [
            self.cam.remote_device.node_map.Height.value,
            self.cam.remote_device.node_map.Width.value,
        ]
        self.attribute_map["exposure_time"] = self._set_exposure_time
        self.attribute_map["image_roi"] = self._set_roi
        self.attribute_map["gain"] = self._set_gain
        self.initial_configuration_dict = configuration
        # GenTL needs to be set above.
        self.attribute_map["GenTL_producer_cti"] = self._throw_away_cti
        if configuration is not None:
            self._update_from_configuration(configuration)

    def __repr__(self) -> str:
        return f"GenICamHarvester(configuration: {self.initial_configuration_dict})"

    def __str__(self) -> str:
        return f"GenICam Harvester compliant camera instance: GenICamHarvester(configuration: {self.initial_configuration_dict})"

    def _throw_away_cti(self, cti_file: str) -> None:
        """cti must be set at the start. It is therefore ignored here."""

    def _set_exposure_time(self, exposure_time: int) -> None:
        self.cam.remote_device.node_map.ExposureTime.value = exposure_time

    def _set_gain(self, gain: int) -> None:
        self.cam.remote_device.node_map.Gain.value = gain

    def _set_roi(self, roi_shape_and_offset: list[int]) -> None:
        """
        Set the region of interest (ROI) on the camera sensor.

        This method configures the ROI on the camera sensor by setting the height, width,
        and the X and Y offsets. The ROI shape and offsets are specified in a list.

        Args:
            roi_shape_and_offset (list[int]): A list containing four integers:
                - The first two integers specify the height and width of the ROI.
                - The last two integers specify the X and Y offsets of the ROI.

        Raises:
            Exception: If setting any of the ROI parameters on the camera fails, an exception is logged and raised.

        Example:
            roi_shape_and_offset = [height, width, offsetX, offsetY]
            _set_roi(roi_shape_and_offset)

        The method logs the outcome of setting the ROI:
            - On success: Logs the height, width, and offsets with "done" on the right.
            - On failure: Logs the height, width, and offsets with "failed" on the right and raises the exception.
        """
        roi_height_and_width = roi_shape_and_offset[:2]
        roi_offset_x_and_y = roi_shape_and_offset[2:]
        try:
            self.cam.remote_device.node_map.Height.value = roi_height_and_width[0]
            self.cam.remote_device.node_map.Width.value = roi_height_and_width[1]
            self.cam.remote_device.node_map.OffsetX.value = roi_offset_x_and_y[0]
            self.cam.remote_device.node_map.OffsetY.value = roi_offset_x_and_y[1]
            self.roi_shape = roi_height_and_width
            logger.info(
                f"Set sensor ROI to height {roi_height_and_width[0]}, width {roi_height_and_width[1]}, "
                f"offset X {roi_offset_x_and_y[0]}, Y {roi_offset_x_and_y[1]}",
                extra={"right": "done"},
            )
        except Exception as exc:
            logger.exception(
                f"Set sensor ROI to height {roi_height_and_width[0]}, width {roi_height_and_width[1]}, "
                f"offset X {roi_offset_x_and_y[0]}, Y {roi_offset_x_and_y[1]}",
                extra={"right": "failed"},
            )
            raise exc

    def acquire_data(self, synchroniser: Synchroniser | None = None) -> np.ndarray:
        """
        See :meth:`Sensor.acquire_data`.
        """
        start_time_s = time()
        height = self.cam.remote_device.node_map.Height.value
        width = self.cam.remote_device.node_map.Width.value
        self.cam.start()
        data = np.zeros((self.number_measurements, height * width), dtype=np.uint32)
        if synchroniser is not None:
            synchroniser.trigger()
        for frame_index in range(self.number_measurements):
            with self.cam.fetch() as buffer:
                component = buffer.payload.components[0]
                data[frame_index] = component.data
        self.cam.stop()
        end_time_s = time()
        logger.info(
            f"GenICam data acquisition took {end_time_s - start_time_s} s", extra={"right": "done"}
        )
        return data.reshape((self.number_measurements, height, width))

    def open(self) -> None:
        """
        This function simply passes, since all necessary setup happens
        in __init__. This is necessary to configure the camera.
        """

    def close(self) -> None:
        """
        Destroys the camera instance, and resets Harvester.
        Without this, you won't be able to make a new camera instance,
        as the camera will be exclusively owned by this one.
        """
        self.cam.destroy()
        self.harvester.reset()
        logger.info("Closed GenICam camera connection", extra={"right": "done"})
