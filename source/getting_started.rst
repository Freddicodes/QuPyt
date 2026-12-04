Getting Started
===============

Installation
------------

QuPyt needs Python 3.14 or newer. Install it from the repository root:

.. code-block:: console

   $ python -m pip install .

Hardware drivers are optional extras, one per device family, e.g.:

.. code-block:: console

   $ python -m pip install ".[basler]"     # Basler cameras (pypylon)
   $ python -m pip install ".[visa]"       # VISA signal sources
   $ python -m pip install ".[all]"        # every driver on PyPI

The extras are ``basler``, ``daq``, ``genicam``, ``pulsestreamer``,
``windfreak``, ``konrad``, ``visa``, ``tekawg`` and ``all``. Some drivers are
not on PyPI and must be installed from the vendor: ``egrabber`` (Euresys,
Phantom S710), ``libHeLIC`` (Heliotis, HeliCam C3) and SpinAPI (SpinCore,
PulseBlaster). If a driver is missing, QuPyt raises an ``ImportError`` that
names the extra or the vendor package to install.

Starting QuPyt
--------------

.. code-block:: console

   $ qupyt

On start, QuPyt

#. creates its folders in ``~/.qupyt`` if they do not exist
   (see :doc:`configuration` to move them),
#. starts logging to ``~/.qupyt/log/log_<date>.log``,
#. marks interrupted runs of an earlier session as failed and queues YAML
   files that are already in the waiting room,
#. watches the waiting room for new YAML files.

Stop QuPyt with :kbd:`Ctrl+C`.

Folders
~~~~~~~

.. list-table::
   :header-rows: 1

   * - Path
     - Content
   * - ``~/.qupyt/waiting_room/``
     - Measurement YAML files to run (see :doc:`measurement_specification`).
   * - ``~/.qupyt/sequences/``
     - Pulse sequence files written by the pulse sequence script
       (``sequence_<n>.yaml``) and the AWG compile output.
   * - ``~/.qupyt/log/``
     - One log file per day.
   * - ``~/.qupyt/status.txt``
     - ``busy`` while a measurement is prepared or running, ``ready``
       otherwise.
   * - ``~/.qupyt/config.toml``
     - Optional settings file (see :doc:`configuration`).

The measurement data is saved in the folder QuPyt was started from, see
:doc:`data_handling`.

A first measurement without hardware
------------------------------------

All hardware types have a mock variant that does not talk to any hardware
(``MockCam``, ``MockSynchroniser``, ``Mock`` signal source). The example
``ODMR_cam.yaml`` uses them:

#. Start QuPyt in a terminal (``qupyt``).
#. Copy :download:`ODMR_cam.yaml <example_configs/ODMR_cam.yaml>` and set
   ``ps_path`` to the full path of
   ``source/example_pulse_sequences/odmr_cam.py`` in your QuPyt checkout.
#. Save it in ``~/.qupyt/waiting_room/``.

QuPyt runs the measurement and writes ``ODMR_cam_<timestamp>.npy`` (the data)
and ``ODMR_cam_<timestamp>.yaml`` (all settings and the outcome) to the folder
QuPyt was started from. The instruction file is removed from the waiting room
after a successful run; after a failed run it is renamed to
``<name>.yaml_failed_<timestamp>``.

.. tip::

   Write the file under another name first and rename it to ``.yaml`` when it
   is complete (e.g. ``job.tmp`` → ``job.yaml``). QuPyt only reacts to
   ``.yaml`` files, so it never reads a half-written file.
