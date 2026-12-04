Supported Hardware
==================

``type`` (sensor, synchroniser) and ``device_type`` (devices) in the
measurement YAML select one of the registered names below. Each class accepts
the configuration keys listed for it plus those of its family. An unknown key
stops the measurement with ``KeyError: 'Unknown attribute: <key>'``.

The class documentation is in the :doc:`api_reference/api_reference`.

Sensors
-------

All sensors accept ``number_measurements`` (measurements per acquisition) and
``target_data_type`` (NumPy data type of the returned data).

.. list-table::
   :header-rows: 1
   :widths: 18 22 60

   * - Name
     - Class
     - Additional keys
   * - ``MockCam``
     - ``MockCam``
     - ``image_roi``. Returns Poisson-distributed random values, no
       hardware.
   * - ``Basler1920``
     - ``BaslerCam``
     - ``exposure_time`` (µs), ``image_roi`` ``[height, width, x_offset,
       y_offset]``, ``binning_horizontal``, ``binning_vertical``,
       ``binning_mode_horizontal``, ``binning_mode_vertical`` (``Sum`` /
       ``Average``), ``trigger_mode`` (``on`` / ``off``), ``trigger_line``.
       Default ROI 540 × 220.
   * - ``EoSense1.1CXP``
     - ``GenICamHarvester``
     - ``GenTL_producer_cti`` (path of the GenTL producer, required),
       ``exposure_time`` (µs), ``image_roi``, ``gain``. Default ROI
       800 × 1200.
   * - ``PhantomS710``
     - ``GenICamPhantom``
     - ``exposure_time`` (µs), ``image_roi`` (height 32–800 in steps of 8,
       width 128–1280 in steps of 128, always centred), ``pixel_bits``
       (``Mono8``, ``Mono12``, ``Mono16``), ``trigger_mode``,
       ``trigger_source``.
   * - ``HeliC3``
     - ``HeliCam``
     - ``exposure_time`` (µs, converted to camera clock cycles),
       ``SensNavM2``. Each frame holds two sub-frames, so
       ``number_measurements`` must be even and at least 2.
   * - ``DAQ``
     - ``DAQ``
     - ``apd_input`` (default ``Dev3/ai0``), ``min_voltage`` /
       ``max_voltage`` (default −1 / 1 V), ``sample_clk`` (default ``PFI1``),
       ``start_trig`` (default ``PFI0``), ``max_samp_rate`` (default
       625 000 samples/s).

Synchronisers
-------------

All synchronisers accept ``address``. ``channel_mapping`` is explained in
:ref:`channel mapping <channel-mapping>`.

.. list-table::
   :header-rows: 1
   :widths: 18 18 64

   * - Name
     - Class
     - Additional keys
   * - ``MockSynchroniser``
     - ``MockGenerator``
     - ``awg_max_sequence_steps``, ``awg_max_step_repeat``. Checks the
       sequence files, plays nothing.
   * - ``PulseBlaster``
     - ``PulseBlaster``
     - ``sampling_rate`` (MHz, default 500), ``min_instr_clk_cycles``
       (default 5). Needs the SpinAPI library (setting ``spinapi_library``
       or ``SPINAPI_LIBRARY``).
   * - ``SwabInstPS``
     - ``PStreamer``
     - ``address``: IP address; missing, ``null`` or ``'None'`` searches
       the network for a PulseStreamer.
   * - ``TekAWG``
     - ``AWGenerator``
     - ``sampling_rate`` (samples/s, default 5·10⁹), ``channels`` (default
       ``[1, 2]``), ``awg_max_sequence_steps`` (default 16 384),
       ``awg_max_step_repeat`` (default 1 048 576), ``device_type``.

Devices
-------

.. list-table::
   :header-rows: 1
   :widths: 22 26 52

   * - Name
     - Class
     - Keys
   * - ``Mock``
     - ``MockSignalSource``
     - ``frequency``, ``amplitude``, ``phase``. No hardware.
   * - ``SRS``
     - ``SRSSignalSource``
     - ``frequency``, ``amplitude``.
   * - ``SMA``, ``SMB``
     - ``SMAandSMBVisaSignalSource``
     - ``frequency``, ``amplitude``, ``slist_frequencies``,
       ``slist_amplitudes`` (frequency list stepped by an external trigger;
       both lists must have the same length).
   * - ``Rigol``
     - ``RigolSignalSource``
     - ``frequency``, ``amplitude``, ``phase`` (burst phase, −360…360°),
       ``gating`` (``off`` / ``gate``), ``triggered_n_cycles`` (cycles per
       trigger in burst mode).
   * - ``TekAFG``
     - ``AFGSignalSource``
     - ``frequency``, ``amplitude``, ``phase`` (0…360°), ``gating``
       (``off`` / ``gate``, channel 1 only).
   * - ``TekAWG``
     - ``TekAWGSignalSource``
     - None: the AWG as a device has no frequency or amplitude command.
   * - ``WindFreak``
     - ``WindFreakOfficial``
     - ``frequency`` (Hz), ``amplitude``, ``output_on_off``.
   * - ``WindFreakSNV``, ``WindFreakHDM``, ``WindFreakSHDMini``
     - ``WindFreakSNV``, ``WindFreakHDM``, ``WindFreakSHDMini``
     - ``frequency`` (given in Hz, sent in MHz), ``amplitude``,
       ``power_level``, ``output_on_off``.
   * - ``KonradKD3000``, ``KonradKD6000``
     - ``KonradKD300060000``
     - ``output`` (``true`` / ``false``).

``frequency`` and ``amplitude`` are sent in the unit the device expects
(e.g. dBm or V for the amplitude); see the device manual. All channel-based
keys accept the forms described in :doc:`measurement_specification`.

Adding new hardware
-------------------

Sensors, synchronisers and devices use the same mechanism: a subclass
registers itself under one or more names with a class keyword, and
``create`` builds the class registered for a name. Configuration keys are
entries of ``attribute_map`` that point to setter methods.

.. uml::
   :caption: Registry and configuration mechanism

   @startuml
   class ConfigurationMixin <<mixin>> {
     _update_from_configuration(configuration)
   }
   abstract class Device {
     {static} _registry : dict[str, type]
     attribute_map : dict[str, setter]
     {static} create(device_type, address, configuration)
     {static} available()
     set_values()
     update_configuration(config)
     {abstract} close()
   }
   abstract class Sensor {
     {static} create(sensor_type, configuration)
     {abstract} open()
     {abstract} acquire_data(synchroniser)
     {abstract} close()
   }
   abstract class Synchroniser {
     {static} create(synchroniser_type, configuration, channel_mapping)
     {abstract} open()
     {abstract} load_sequence(ps_yaml_file)
     {abstract} run()
     {abstract} trigger()
     {abstract} stop()
     {abstract} close()
   }
   class "MyCamera" as MyCamera <<sensor_types=("MyCam",)>>
   ConfigurationMixin <|-- Device
   ConfigurationMixin <|-- Sensor
   ConfigurationMixin <|-- Synchroniser
   Sensor <|-- MyCamera
   @enduml

A new sensor, for example:

.. code-block:: python

   import logging
   from typing import Any

   import numpy as np

   from qupyt.hardware.sensor.base import Sensor
   from qupyt.hardware.synchroniser.base import Synchroniser

   logger = logging.getLogger(__name__)


   class MyCamera(Sensor, sensor_types=("MyCam",)):
       def __init__(self, configuration: dict[str, Any] | None) -> None:
           super().__init__(configuration)
           self.roi_shape = [100, 100]
           self.attribute_map["exposure_time"] = self._set_exposure_time
           if configuration is not None:
               self._update_from_configuration(configuration)

       def _set_exposure_time(self, exposure_time_us: float) -> None:
           ...

       def open(self) -> None: ...

       def acquire_data(self, synchroniser: Synchroniser | None = None) -> np.ndarray:
           if synchroniser is not None:
               synchroniser.trigger()
           ...  # return shape (number_measurements, *roi_shape)

       def close(self) -> None: ...

Put the module in ``qupyt/hardware/sensor/`` (devices:
``qupyt/hardware/device/``, synchronisers:
``qupyt/hardware/synchroniser/``); every module in these folders is imported
on start, which registers the class. Registering a name twice raises a
``TypeError``.

Import vendor libraries inside ``__init__`` with ``install_hint`` (see
``qupyt.utils.imports``), so QuPyt still starts when the driver is missing.
