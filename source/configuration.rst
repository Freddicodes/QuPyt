Configuration and Logging
=========================

Application settings
--------------------

Settings control where QuPyt keeps its files and how it logs. They are not
part of the measurement YAML.

.. list-table::
   :header-rows: 1
   :widths: 22 33 45

   * - Setting
     - Default
     - Meaning
   * - ``home_dir``
     - ``~/.qupyt``
     - QuPyt user folder; also holds ``status.txt``.
   * - ``log_dir``
     - ``<home_dir>/log``
     - Log files.
   * - ``sequence_dir``
     - ``<home_dir>/sequences``
     - :term:`Sequence files <sequence file>`.
   * - ``waiting_room_dir``
     - ``<home_dir>/waiting_room``
     - The :term:`waiting room`.
   * - ``log_level``
     - ``INFO``
     - Console level when ``log_to_console`` is set.
   * - ``log_to_console``
     - ``false``
     - Print messages from ``log_level`` up to the console, not only
       warnings.
   * - ``spinapi_library``
     - not set
     - Path of the SpinCore SpinAPI library (PulseBlaster).
   * - ``config_file``
     - ``~/.qupyt/config.toml``
     - TOML settings file (command line or environment only).
   * - ``env_file``
     - ``.env``
     - File with ``QUPYT_*`` variables (command line or environment only).

A folder that is not set explicitly follows ``home_dir``. ``~`` is expanded
in all paths.

Where settings come from
~~~~~~~~~~~~~~~~~~~~~~~~

Highest priority first:

#. command line, e.g. ``qupyt --log-level DEBUG --home-dir /data/qupyt``
   (``qupyt --help`` lists all options; ``--verbose`` is the same as
   ``--log-to-console``),
#. environment variables with the prefix ``QUPYT_``, e.g.
   ``QUPYT_LOG_LEVEL=DEBUG``,
#. the env file (``.env`` in the working folder),
#. the TOML file (``~/.qupyt/config.toml``),
#. the defaults above.

``config.example.toml`` in the repository lists all keys of the TOML file.

Logging
-------

Every message goes to the log file ``<log_dir>/log_<date>.log``. The console
shows warnings and errors only, or every message from ``log_level`` up with
``--verbose``.

Each line shows the level, the time, the module that logged it and the
message. Messages with a result have it at the right end of the line,
aligned to 100 characters (after ``..`` when the line is longer):

.. code-block:: text

   INFO     2026/12/04 10:15:02 AM qupyt.hardware.synchroniser.mock: Opened MockSynchroniser .......... done
   INFO     2026/12/04 10:15:03 AM qupyt.hardware.device.signal_mock: Mock set frequency channel 1 to .. 2870000000.0
   WARNING  2026/12/04 10:15:03 AM qupyt.measurement_logic.data_handling: ...

Errors are logged where they are raised and again where they are handled,
so the log shows both the cause and the effect of a failure. Errors that are
part of the normal flow (e.g. a missing cache file) are logged at DEBUG.
Third-party libraries also log at DEBUG, e.g. ``watchdog`` for every file
event.
