Measurement Specification
=========================

A measurement is described by one YAML file in the :term:`waiting room`. This
page lists every key. :doc:`measurement_flow` shows when each part is used.

Complete example
----------------

.. literalinclude:: example_configs/ODMR_cam.yaml
   :language: yaml

Top-level keys
--------------

.. list-table::
   :header-rows: 1
   :widths: 22 12 12 54

   * - Key
     - Type
     - Default
     - Meaning
   * - ``experiment_type``
     - str
     - required
     - Prefix of the output files ``<experiment_type>_<timestamp>.npy`` and
       ``.yaml``. Has no other effect.
   * - ``averages``
     - int
     - required
     - Number of acquisitions per :term:`dynamic step`. The saved data is
       divided by this number.
   * - ``sleep``
     - float (s)
     - ``0``
     - Pause before every acquisition.
   * - ``dynamic_steps``
     - int
     - required
     - Number of :term:`dynamic steps <dynamic step>`. Must equal
       ``data.dynamic_steps``.
   * - ``pulse_sequence_steps``
     - int
     - ``1``
     - Number of :term:`pulse sequence steps <pulse sequence step>`; one
       sequence file ``sequence_<n>.yaml`` is loaded per step. Must equal
       ``data.ps_steps``.
   * - ``sensor``
     - mapping
     - required
     - See `sensor`_.
   * - ``synchroniser``
     - mapping
     - required
     - See `synchroniser`_.
   * - ``static_devices``
     - mapping or empty
     - required
     - See `static_devices and dynamic_devices`_. Leave the value empty if
       there are none.
   * - ``dynamic_devices``
     - mapping or empty
     - required
     - See `static_devices and dynamic_devices`_.
   * - ``data``
     - mapping
     - required
     - See `data`_.
   * - ``ps_path``
     - path
     - required
     - Python file that writes the pulse sequence, see :doc:`pulse_sequences`.
   * - ``pulse_sequence``
     - mapping
     - required
     - Passed unchanged to ``generate_sequence`` in ``ps_path``.

.. note::

   YAML reads numbers like ``2.0e9`` (without a sign in the exponent) as text.
   QuPyt converts such values to numbers where it expects numbers, so both
   ``2.0e9`` and ``2.0e+9`` work.

sensor
------

.. code-block:: yaml

   sensor:
     type: 'MockCam'
     config:
       number_measurements: 100
       image_roi: [100, 100, 0, 0]

``type`` is the registered name of the sensor (see :doc:`hardware`).
``config`` sets the sensor's configuration keys; an unknown key stops the
measurement with ``KeyError: 'Unknown attribute: <key>'``.

synchroniser
------------

.. code-block:: yaml

   synchroniser:
     type: 'MockSynchroniser'
     upload: true
     config:
       address: 'TCPIP::some::INSTR'
     channel_mapping:
       MW: 0
       LASER: 8
       READ: 1

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Key
     - Meaning
   * - ``type``
     - Registered name of the synchroniser (see :doc:`hardware`).
   * - ``upload``
     - Default ``true``: load ``sequence_<n>.yaml`` before every
       :term:`pulse sequence step`. ``false`` reuses the sequence that is
       already on the device (not possible for the PulseStreamer, which
       then stops the measurement with an error).
   * - ``config``
     - The synchroniser's configuration keys; all synchronisers accept
       ``address``.
   * - ``channel_mapping``
     - Maps the channel names used in the pulse sequence (``MW``, ``LASER``,
       ...) to outputs of the device. What the numbers mean depends on the
       synchroniser, see :ref:`channel mapping <channel-mapping>`.

static_devices and dynamic_devices
----------------------------------

Both are mappings from a name of your choice to one device:

.. code-block:: yaml

   static_devices:
     second_source:
       address: 'TCPIP::some::INSTR'
       device_type: 'Mock'
       config:
         frequency: ['channel_1', 3.7e9]
         amplitude:
         - ['channel_2', 1]
         - ['channel_3', 3]

   dynamic_devices:
     mw_source:
       address: 'TCPIP::some::INSTR'
       device_type: 'Mock'
       config:
         frequency: [2.0e9, 3.7e9]
         amplitude: ['channel_1', [1, 1]]

``address`` is the VISA address or serial port, ``device_type`` the registered
name (see :doc:`hardware`).

A device stays open between measurements if the next measurement requests it
with the same name, address and device type; otherwise it is closed.

Static device values
~~~~~~~~~~~~~~~~~~~~

Applied once, before the measurement starts. Each key accepts:

* a value: ``frequency: 3.7e9`` (sets channel 1),
* a channel and a value: ``frequency: ['channel_2', 3.7e9]``,
* a list of those: ``amplitude: [['channel_2', 1], ['channel_3', 3]]``.

Dynamic device values
~~~~~~~~~~~~~~~~~~~~~

Applied at the start of every :term:`dynamic step`. Each key accepts:

* ``[start, stop]``: ``dynamic_steps`` values from ``start`` to ``stop``,
  evenly spaced (``numpy.linspace``),
* a list with exactly ``dynamic_steps`` values,
* either of these with a channel: ``['channel_2', [start, stop]]``,
* a list of channel entries.

.. warning::

   A list with two values is always read as ``[start, stop]``.

data
----

.. code-block:: yaml

   data:
     averaging_mode: 'sum'
     dynamic_steps: 10
     reference_channels: 2

.. list-table::
   :header-rows: 1
   :widths: 22 12 12 54

   * - Key
     - Type
     - Default
     - Meaning
   * - ``averaging_mode``
     - ``sum`` / ``spread``
     - required
     - ``sum`` adds all measurements of one acquisition per
       :term:`reference channel`; ``spread`` keeps them. See
       :doc:`data_handling`.
   * - ``dynamic_steps``
     - int ≥ 1
     - required
     - Must equal the top-level ``dynamic_steps``.
   * - ``ps_steps``
     - int
     - ``1``
     - Must equal the top-level ``pulse_sequence_steps``.
   * - ``reference_channels``
     - int
     - ``2``
     - Number of interleaved :term:`reference channels <reference channel>`.
       ``number_measurements`` of the sensor must be divisible by it.
   * - ``live_compression``
     - bool
     - ``false``
     - Store the mean over all pixels of each measurement instead of the
       image.
   * - ``compress``
     - bool
     - —
     - Old name of ``live_compression``; logs a deprecation warning.
   * - ``save_in_chunks``
     - int
     - ``0`` (off)
     - Save a partial result every ``save_in_chunks`` averages. ``averages``
       must be divisible by it.

The number of measurements and the region of interest are taken from the
sensor; values given under ``data`` are overwritten.

Checks before the hardware is used
----------------------------------

QuPyt stops a measurement before any device value is set and before the
synchroniser is opened if

* ``dynamic_steps`` and ``data.dynamic_steps``, or ``pulse_sequence_steps``
  and ``data.ps_steps``, differ (checked before the synchroniser and sensor
  are even created),
* ``averaging_mode`` is not ``sum`` or ``spread``,
* ``number_measurements`` is not divisible by ``reference_channels``,
* ``averages`` is not divisible by ``save_in_chunks``.
