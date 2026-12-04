Data Handling
=============

The measured data is collected in a NumPy array (class
``qupyt.measurement_logic.data_handling.Data``) and saved when the measurement
ends.

Output files
------------

Both files are written to the folder QuPyt was started from:

``<experiment_type>_<timestamp>.npy``
   The data array (see below). ``<timestamp>`` is the start time
   (``YYYY-MM-DD-HH-MM-SS``); if a file with that name already exists,
   ``_1``, ``_2``, … is appended.

``<experiment_type>_<timestamp>.yaml``
   All measurement parameters, including values returned by the pulse
   sequence script, plus ``filename``, ``measurement_status`` (``success`` or
   ``failed``) and ``qupyt_version``.

After a successful run the data is the **mean** over ``averages``. After a
failed run the array holds the **sum** of all acquisitions done so far, not
divided, because the number of completed averages is not recorded.

Shape of the data array
-----------------------

.. code-block:: text

   [reference_channels, pulse_sequence_steps, dynamic_steps, measurements, *roi]

.. list-table::
   :header-rows: 1
   :widths: 28 72

   * - Axis
     - Size
   * - reference channel
     - ``data.reference_channels`` (default 2)
   * - pulse sequence step
     - ``data.ps_steps`` (default 1)
   * - dynamic step
     - ``data.dynamic_steps``
   * - measurement
     - ``spread``: ``number_measurements / reference_channels``;
       ``sum``: 1
   * - ``*roi``
     - Shape of one measurement of the sensor, e.g. ``[height, width]`` of
       the camera :term:`ROI`; ``[1]`` with ``live_compression``

Example: a camera with ``number_measurements: 4`` and ROI 3 × 5, two
reference channels, ``dynamic_steps: 2``:

* ``sum`` → shape ``(2, 1, 2, 1, 3, 5)``
* ``spread`` → shape ``(2, 1, 2, 2, 3, 5)``

Reference channels
------------------

The measurements of one acquisition are split over the
:term:`reference channels <reference channel>` in turn: with two channels,
measurements 0, 2, 4, … go to channel 0 and 1, 3, 5, … to channel 1. A pulse
sequence that alternates signal and reference measurement (e.g. microwave on
and off) therefore ends up with the signal in channel 0 and the reference in
channel 1.

.. uml::
   :caption: ``update_data`` for one acquisition (two reference channels)

   @startuml
   start
   :acquisition: measurements m0, m1, m2, m3;
   if (live_compression?) then (yes)
     :replace each measurement by the mean over its pixels;
   endif
   if (averaging_mode) then (sum)
     :channel 0 += m0 + m2;
     :channel 1 += m1 + m3;
   else (spread)
     :channel 0 += [m0, m2];
     :channel 1 += [m1, m3];
   endif
   if (save_in_chunks > 0 and\naverage number is a multiple of it?) then (yes)
     :save chunk file, reset chunk;
   endif
   stop
   @enduml

All values are added up as 64-bit floats, so integer sensor data cannot
overflow.

Saving in chunks
----------------

With ``save_in_chunks: k``, a separate array that collects only the last
``k`` averages is saved every ``k`` averages as
``<experiment_type>_ch-<i>_<timestamp>.npy`` (``i`` counts from 0), divided
by ``k``. The complete result is still saved at the end. ``averages`` must be
divisible by ``k``.
