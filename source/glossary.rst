Glossary
========

Acronyms listed here may be used in code names (see the code style in
:doc:`development`).

Acronyms
--------

.. glossary::
   :sorted:

   AFG
      Arbitrary function generator, here the Tektronix AFG (device type
      ``TekAFG``).

   AI
      Analog input of a :term:`DAQ` board, e.g. ``ai0``.

   APD
      Avalanche photodiode. ``apd_input`` is the DAQ input the detector is
      connected to.

   AWG
      Arbitrary waveform generator, here the Tektronix AWG (synchroniser
      ``TekAWG``). Plays sampled analog waveforms plus marker outputs.

   CPMG
      Carr–Purcell–Meiboom–Gill: dynamical decoupling sequence with π pulses
      of one phase.

   CTI
      File extension of a :term:`GenTL` producer library.

   CXP
      CoaXPress, camera interface (e.g. ``CXP12_X4``: 12.5 Gbit/s on 4
      lanes).

   DAC
      Digital-to-analog converter; ``dac_resolution`` is the AWG output
      resolution in bit.

   DAQ
      Data acquisition board, here National Instruments boards read with
      ``nidaqmx`` (sensor ``DAQ``).

   DROID60
      Dynamical decoupling sequence (disorder-robust interaction decoupling),
      written by ``ArbitrarySequenceWriter``.

   ESR
      Electron spin resonance.

   GenICam
      Camera interface standard; ``GenICamHarvester`` uses it through the
      ``harvesters`` library.

   GenTL
      GenICam transport layer; a GenTL producer (``.cti`` file) is the
      camera vendor's library that ``harvesters`` loads.

   IDN
      ``*IDN?``: SCPI query for the identity of an instrument.

   LG4
      Decoupling sequence written by ``ArbitrarySequenceWriter``
      (``LG4_phases``, ``LG4_freqs`` in ``prepare_sequence``).

   MW
      Microwave.

   NV
      Nitrogen-vacancy centre in diamond, the typical sensor in QuPyt
      measurements.

   ODMR
      Optically detected magnetic resonance.

   OPC
      Operation complete: SCPI query (``*OPC?``) that returns when the
      instrument has finished all commands.

   PB
      PulseBlaster (SpinCore TTL pulse generator, synchroniser
      ``PulseBlaster``).

   PFI
      Programmable function interface: digital input of a :term:`DAQ` board,
      e.g. ``PFI0`` for the start trigger.

   PS
      Pulse sequence, e.g. ``ps_path``, ``ps_steps``. Not the PulseStreamer.

   RF
      Radio frequency.

   ROI
      Region of interest: the part of the camera sensor that is read out,
      ``[height, width, x_offset, y_offset]``.

   SCPI
      Standard Commands for Programmable Instruments: the text command
      language of VISA instruments.

   slist
      Frequency/amplitude list of the R&S SMA/SMB signal generators, stepped
      by an external trigger.

   SMA, SMB
      Rohde & Schwarz signal generator series (device types ``SMA``,
      ``SMB``).

   SRS
      Stanford Research Systems signal generator (device type ``SRS``).

   TTL
      Digital logic signal, e.g. the outputs of the PulseBlaster.

   UD
      Robust dynamical decoupling with ``n`` equidistant π pulses whose
      phases follow a quadratic rule (``UD<n>`` in
      ``ComplexSequence.gen_phases``), after the supplemental material of
      "Arbitrarily accurate pulse sequences for robust dynamical decoupling"
      (Genov et al., 2017).

   UML
      Unified Modeling Language, used for the diagrams in this
      documentation.

   VISA
      Virtual Instrument Software Architecture: standard API to talk to
      instruments over TCP/IP, USB or GPIB (``pyvisa``).

   XY4, XY8, XY16
      Dynamical decoupling sequences with π pulses about x and y; XY16 adds
      the phase-inverted XY8 (Gullion et al., J. Magn. Reson. 89, 479
      (1990)).

QuPyt terms
-----------

.. glossary::
   :sorted:

   device
      Hardware that acts on the sample (signal source, power supply). Listed
      under ``static_devices`` or ``dynamic_devices``.

   dynamic device
      A :term:`device` whose values change in every :term:`dynamic step`.

   dynamic step
      One point of a sweep of the dynamic devices (e.g. one microwave
      frequency of an ODMR spectrum). ``dynamic_steps`` sets how many.

   pulse sequence script
      The Python file at ``ps_path``; its ``generate_sequence`` writes the
      :term:`sequence files <sequence file>`.

   pulse sequence step
      One :term:`sequence file` played for all dynamic steps;
      ``pulse_sequence_steps`` sets how many (e.g. a sweep of a pulse
      length).

   reference channel
      Interleaved measurements of one acquisition that are stored
      separately, e.g. signal and reference (microwave on/off).

   sensor
      The hardware that records the data (camera, DAQ).

   sequence block
      A named part of a sequence file with its own pulses; blocks are played
      in ``sequencing_order``, each repeated ``sequencing_repeats`` times.

   sequence file
      ``sequence_<n>.yaml`` in the sequence folder: the pulses of one
      :term:`pulse sequence step`.

   static device
      A :term:`device` whose values are set once per measurement.

   synchroniser
      The pulse generator that plays the pulse sequence and triggers the
      sensor (AWG, PulseBlaster, PulseStreamer).

   waiting room
      The folder QuPyt watches (``~/.qupyt/waiting_room``); every YAML file
      placed there is run as a measurement.
