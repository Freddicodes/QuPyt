Architecture
============

This page shows how the parts of QuPyt fit together. :doc:`measurement_flow`
shows the order in which they are used.

Packages
--------

.. uml::
   :caption: Packages of ``qupyt`` and their main dependencies

   @startuml
   package qupyt {
     [main] as main
     [config] as config
     package measurement_logic {
       [run_measurement] as rm
       [data_handling] as dh
     }
     package pulse_sequences {
       [pulse_sequence_handler] as psh
       [yaml_sequence] as ys
       [sequence_designer] as sd
     }
     package hardware {
       [device_handler] as dvh
       [device] as dev
       [sensor] as sen
       [synchroniser] as syn
       [visa_handler] as visa
       [wrappers] as wrap
     }
     package utils {
       [log_format] as lf
       [decorators] as deco
       [imports] as imp
     }
   }
   main --> config
   main --> lf
   main --> psh
   main --> rm
   main --> dvh
   main --> sen
   main --> syn
   rm --> dh
   rm --> dvh
   dvh --> dev
   dev --> visa
   dev --> deco
   syn --> sd
   syn --> visa
   syn --> wrap
   psh --> config
   ys --> config
   @enduml

.. list-table::
   :header-rows: 1
   :widths: 32 68

   * - Module
     - Responsibility
   * - ``main``
     - Start-up, file watcher, worker loop, ``status.txt``, instruction file
       states.
   * - ``config``
     - Application settings (folders, logging), see :doc:`configuration`.
   * - ``measurement_logic.run_measurement``
     - The measurement loops over pulse sequence steps, dynamic steps and
       averages.
   * - ``measurement_logic.data_handling``
     - The data array, averaging modes, saving (``Data``).
   * - ``pulse_sequences.pulse_sequence_handler``
     - Runs the user's pulse sequence script and merges its result.
   * - ``pulse_sequences.yaml_sequence``
     - ``YamlSequence`` and helpers for writing sequence files.
   * - ``pulse_sequences.sequence_designer``
     - Translates sequence files for the TekAWG (waveforms) and the
       PulseBlaster (bit masks).
   * - ``hardware.device_handler``
     - Opens, reuses and closes devices; builds the sweep values of dynamic
       devices.
   * - ``hardware.device`` / ``sensor`` / ``synchroniser``
     - One base class with a registry per family and one module per
       hardware type.
   * - ``hardware.visa_handler``
     - Shared VISA connection handling and command tables.
   * - ``hardware.wrappers``
     - Vendor library wrapper (SpinAPI).
   * - ``utils``
     - Log formatter, configuration decorators, install hints, type aliases.

Runtime components
------------------

.. uml::
   :caption: Components during a measurement

   @startuml
   actor User
   folder "waiting room" as WR
   folder "sequence dir" as SQ
   folder "working folder" as OUT
   component "file watcher\n(watchdog Observer)" as FW
   queue "queue" as Q
   component "worker\n(parse_input)" as W
   component "pulse sequence script" as PS
   component "DeviceHandler /\nDynamicDeviceHandler" as DH
   component "Sensor" as SE
   component "Synchroniser" as SY
   component "Data" as D

   User --> WR : measurement YAML
   WR --> FW : file events
   FW --> Q : path
   Q --> W : path
   W --> PS : pulse_sequence
   PS --> SQ : sequence_<n>.yaml
   W --> DH : devices
   W --> SE
   W --> SY
   SY --> SQ : load_sequence
   SE --> D : measurements
   D --> OUT : .npy
   W --> OUT : .yaml
   @enduml

Configuration mechanism
-----------------------

Every configurable class (devices, sensors, synchronisers and ``Data``) uses
``ConfigurationMixin``: it has an ``attribute_map`` from configuration key to
setter method, and ``_update_from_configuration`` calls the setter for every
key of a configuration mapping. A key that is not in the map raises
``KeyError: 'Unknown attribute: <key>'``.

Device setters take one of the value forms from
:doc:`measurement_specification`. Two decorators bring them into one shape:

.. uml::
   :caption: How a device setter receives its value

   @startuml
   participant "set_values()" as SV
   participant "coerce_device_config_shape" as C
   participant "loop_inputs" as L
   participant "setter\n(e.g. set_frequency)" as S

   SV -> C : 3.7e9 | ('channel_2', 3.7e9) | [(...), (...)]
   C -> L : [('channel_1', 3.7e9), ...]
   loop for each (channel, value)
     L -> S : ('1', 3.7e9)
     note right : channel number only,\nnumeric text converted to float
   end
   @enduml

Registries
----------

Each family (``Device``, ``Sensor``, ``Synchroniser``) keeps a registry from
name to class. A subclass is added with a class keyword
(``device_types=``, ``sensor_types=``, ``synchroniser_types=``) when its
module is imported; the package ``__init__`` imports every module of its
folder. ``create(name, ...)`` looks the name up and builds the class; an
unknown name raises ``UnknownDeviceError`` / ``UnknownSensorError`` /
``UnknownSynchroniserError`` with the list of known names. See
:doc:`hardware` for the class diagram and an example.

.. uml::
   :caption: Synchroniser classes

   @startuml
   abstract class Synchroniser
   class VisaObject
   class AWGenerator <<TekAWG>>
   class PulseBlaster <<PulseBlaster>>
   class PStreamer <<SwabInstPS>>
   class MockGenerator <<MockSynchroniser>>
   Synchroniser <|-- AWGenerator
   VisaObject <|-- AWGenerator
   Synchroniser <|-- PulseBlaster
   Synchroniser <|-- PStreamer
   Synchroniser <|-- MockGenerator
   @enduml

.. uml::
   :caption: Device classes

   @startuml
   abstract class Device
   abstract class SignalSource
   abstract class PowerSupply
   class VisaObject
   class VisaSignalSource
   class PhaseMixin
   class MockSignalSource <<Mock>>
   class SRSSignalSource <<SRS>>
   class SMAandSMBVisaSignalSource <<SMA, SMB>>
   class RigolSignalSource <<Rigol>>
   class AFGSignalSource <<TekAFG>>
   class TekAWGSignalSource <<TekAWG>>
   class WindFreakOfficial <<WindFreak>>
   class WindFreakSNV <<WindFreakSNV>>
   class WindFreakHDM <<WindFreakHDM>>
   class WindFreakSHDMini <<WindFreakSHDMini>>
   class KonradKD300060000 <<KonradKD3000, KonradKD6000>>
   Device <|-- SignalSource
   Device <|-- PowerSupply
   SignalSource <|-- MockSignalSource
   SignalSource <|-- VisaSignalSource
   VisaObject <|-- VisaSignalSource
   VisaSignalSource <|-- SRSSignalSource
   VisaSignalSource <|-- SMAandSMBVisaSignalSource
   VisaSignalSource <|-- RigolSignalSource
   VisaSignalSource <|-- AFGSignalSource
   VisaSignalSource <|-- TekAWGSignalSource
   PhaseMixin <|-- RigolSignalSource
   PhaseMixin <|-- AFGSignalSource
   SignalSource <|-- WindFreakOfficial
   SignalSource <|-- WindFreakSNV
   SignalSource <|-- WindFreakHDM
   SignalSource <|-- WindFreakSHDMini
   PowerSupply <|-- KonradKD300060000
   @enduml

.. uml::
   :caption: Sensor classes

   @startuml
   abstract class Sensor
   class MockCam <<MockCam>>
   class BaslerCam <<Basler1920>>
   class GenICamHarvester <<EoSense1.1CXP>>
   class GenICamPhantom <<PhantomS710>>
   class HeliCam <<HeliC3>>
   class DAQ <<DAQ>>
   Sensor <|-- MockCam
   Sensor <|-- BaslerCam
   Sensor <|-- GenICamHarvester
   Sensor <|-- GenICamPhantom
   Sensor <|-- HeliCam
   Sensor <|-- DAQ
   @enduml

The stereotype ``<<...>>`` shows the registered names.
