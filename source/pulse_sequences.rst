Pulse Sequences
===============

The pulse sequence is not written in the measurement YAML. Instead,
``ps_path`` points to a Python file (the :term:`pulse sequence script`) that
writes one :term:`sequence file` per :term:`pulse sequence step`. The
synchroniser then translates the sequence file into its own format.

.. uml::
   :caption: From the pulse sequence script to the hardware

   @startuml
   participant "worker\n(parse_input)" as W
   participant "write_user_ps" as WU
   participant "pulse sequence script\n(ps_path)" as PS
   participant YamlSequence as YS
   participant "sequence dir" as DIR
   participant "run_measurement" as RM
   participant Synchroniser as SY

   W -> WU : ps_path, pulse_sequence
   WU -> DIR : delete sequence_*.yaml
   WU -> PS : import, generate_sequence(pulse_sequence)
   loop for each pulse sequence step n
     PS -> YS : add_pulse(...)
     PS -> YS : write(n)
     YS -> DIR : sequence_<n>.yaml
   end
   PS --> WU : dict of updated parameters (or None)
   WU --> W : merged into the measurement parameters
   W -> RM : run_measurement(...)
   loop for each pulse sequence step n
     RM -> SY : load_sequence(sequence_<n>.yaml)
     SY -> DIR : read
     SY -> SY : translate and upload
   end
   @enduml

The pulse sequence script
-------------------------

The file at ``ps_path`` must define

.. code-block:: python

   def generate_sequence(params: dict[str, Any]) -> dict[str, Any] | None:
       ...

``params`` is the ``pulse_sequence`` mapping of the measurement YAML. The
function must write ``sequence_0.yaml`` … ``sequence_<N-1>.yaml`` to the
sequence folder (``~/.qupyt/sequences``), where ``N`` is
``pulse_sequence_steps``. A returned mapping is merged into the measurement
parameters (nested mappings are merged key by key), e.g. to set values that
depend on the sequence.

Before the script runs, QuPyt deletes all ``sequence_*.yaml`` files from
earlier runs. A sequence file the script does not write therefore makes the
measurement fail instead of silently using an old file.

The examples in :doc:`example_pulse_sequences/example_pulse_sequences` show
complete scripts.

Writing sequences with YamlSequence
-----------------------------------

.. code-block:: python

   from qupyt.pulse_sequences.yaml_sequence import YamlSequence

   sequence = YamlSequence(duration=100)           # total_duration in µs
   sequence.add_pulse("LASER", 2, 50)               # channel, start (µs), duration (µs)
   sequence.add_pulse("MW", 60, 0.1, amplitude=0.5, frequency=100e6, phase=0)
   sequence.sequencing_order = ["block_0"]
   sequence.sequencing_repeats = [1]
   sequence.write(0)                                # writes sequence_0.yaml

``add_pulse(channel, start, duration, amplitude=1.0, frequency=0.0, phase=0.0,
sequence_blocks=["block_0"])`` adds one pulse to every listed
:term:`sequence block`. ``frequency`` (Hz), ``amplitude`` (fraction of full
scale) and ``phase`` (rad) are only used by analog AWG channels.

.. uml::
   :caption: Classes for writing sequence files (``qupyt.pulse_sequences.yaml_sequence``)

   @startuml
   class YamlSequence {
     pulse_sequence : dict
     sequencing_order : list[str]
     sequencing_repeats : list[int]
     __init__(duration)
     add_pulse(pulse_channel, start, duration,\n  amplitude, frequency, phase, sequence_blocks)
     write(sequence_number)
   }
   class ComplexSequence {
     channel : str
     tau : float
     pi_half_pulse_dur : float
     pi_pulse_dur : float
     phases : list[float]
     gen_phases(seq_type, n, readout_phase)
     write_sequence(start)
   }
   class ArbitrarySequenceWriter {
     channel : str
     N : int
     tau : float
     prepare_sequence(...)
     write_sequence(sequence_instance, start)
   }
   ComplexSequence --> YamlSequence : adds pulses to
   ArbitrarySequenceWriter ..> YamlSequence : adds pulses to
   @enduml

``ComplexSequence`` writes dynamical decoupling sequences: ``gen_phases``
creates the pulse phases (``XY4``, ``XY8``, ``XY16`` as defined by Gullion et
al., J. Magn. Reson. 89, 479 (1990), or ``UD<n>``), and ``write_sequence``
adds a π/2 pulse, the π pulses spaced by ``tau`` and a closing π/2 pulse.
``ArbitrarySequenceWriter`` writes ``XY8``, ``CPMG``, ``DROID60`` and ``LG4``
sequences.

The sequence file
-----------------

A sequence file as written by ``YamlSequence``:

.. code-block:: yaml

   total_duration: 200.0          # µs, or 'ignore'
   sequencing_order: [wait_loop, block_0]
   sequencing_repeats: [1, 60]
   wait_loop:
     LASER:
       pulse1: {start: 22.0, duration: 8.0, amplitude: 1.0, frequency: 0.0, phase: 0.0}
     MW:
       pulse1: {start: 1.0, duration: 20.0, amplitude: 1.0, frequency: 0.0, phase: 0.0}
   block_0:
     ...

.. list-table::
   :header-rows: 1
   :widths: 25 75

   * - Key
     - Meaning
   * - ``total_duration``
     - Length of one :term:`sequence block` in µs. ``'ignore'`` ends each
       block at its last pulse edge (PulseBlaster, PulseStreamer and Mock
       only).
   * - ``sequencing_order``
     - Blocks in the order they are played.
   * - ``sequencing_repeats``
     - How often each block in ``sequencing_order`` is repeated.
   * - ``<block>.<channel>.pulse<k>``
     - One pulse: ``start`` and ``duration`` in µs, ``amplitude``,
       ``frequency`` (Hz), ``phase`` (rad).
   * - ``awg_sequence_mode``
     - Optional, TekAWG only: ``flat`` (default) or ``repeated_child``, see
       below. Other synchronisers reject ``repeated_child`` (the Mock
       synchroniser only checks it).
   * - ``awg_repeated_child``
     - Settings for ``repeated_child``: ``prefix_steps``, ``child_steps``
       and optional ``repetitions``.

Times are in µs and relative to the start of the block.

How the synchronisers translate the sequence
--------------------------------------------

.. _channel-mapping:

.. list-table::
   :header-rows: 1
   :widths: 18 30 52

   * - Synchroniser
     - ``channel_mapping`` value
     - Translation
   * - ``PulseBlaster``
     - Bit number of the TTL output.
     - Every pulse edge starts a new segment; each segment gets the bit mask
       of the channels that are on. Overlapping pulses on one channel are
       merged. The blocks are concatenated as often as
       ``sequencing_repeats`` says and the program loops forever (a program
       with a single segment currently plays only once).
   * - ``SwabInstPS`` (PulseStreamer)
     - Digital output number.
     - Each channel becomes a list of (duration, level) pairs in ns. Pulse
       start and end are rounded to whole ns (halves round up); a warning is
       logged when rounding happens. Only digital pulses: ``frequency`` and
       ``phase`` must be 0 and ``amplitude`` 1.
   * - ``TekAWG``
     - Integer: row of the waveform array (``0`` analog output of source 1,
       ``1``–``4`` its markers, ``5`` analog output of source 2,
       ``6``–``9`` its markers). Letter ``A``–``D`` (optionally with the
       source, e.g. ``A2``): sequencer flag.
     - Every block becomes a waveform sampled at ``sampling_rate``. Analog
       pulses are ``amplitude · cos(2π · frequency · t + phase)``;
       overlapping analog pulses add up (a warning is logged for overlaps and
       for values above full scale). Times that are not a whole number of
       samples are rounded with a warning.
   * - ``MockSynchroniser``
     - Any.
     - Reads and checks the file; nothing is played.

TekAWG sequence modes
~~~~~~~~~~~~~~~~~~~~~

``flat``
   Every block repetition is one step of the AWG sequencer. The number of
   steps is limited by ``awg_max_sequence_steps`` (default 16 384).

``repeated_child``
   For long measurements with a repeating part (tested on the AWG70001B):
   ``prefix_steps`` steps are played once, the next ``child_steps`` steps
   form a child sequence that is repeated ``repetitions`` times (inferred if
   not given), and the rest is played once. QuPyt checks that every
   repetition is identical, including repeat counts and flags.

The AWG compiles the sequence file to ``sequence.npz`` in the sequence folder
and skips the compilation when the sequence file and the AWG settings are
unchanged since the last run (stored in ``sequence_<n>.aux``).

.. warning::

   The skip only compares the sequence file with its own last version. If
   ``sequence.npz`` was compiled from another sequence file in between, the
   AWG can upload that other sequence. Delete ``sequence_*.aux`` to force a
   compilation.
