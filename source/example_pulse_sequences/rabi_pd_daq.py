from typing import Any

import numpy as np

from qupyt.pulse_sequences.yaml_sequence import YamlSequence


def linspace_discrete_by_intervals(
    length_us: float, n_intervals: int, sampling_rate: float, tol_samples: float = 1e-9
) -> list[float]:
    """
    Split the range from 0 to ``length_us`` into equal steps on the sampling grid.

    The start point 0 is excluded; the end point is included. Every step is a
    whole number of samples.

    Args:
        length_us: End of the range in microseconds.
        n_intervals: Number of equal steps. Also the number of returned values.
        sampling_rate: Sampling rate of the synchroniser in samples per second.
        tol_samples: Allowed deviation of one step from a whole number of
            samples, in samples.

    Returns:
        The step ends in microseconds, from one step up to ``length_us``.

    Raises:
        ValueError: If one step is shorter than one sample, or if one step is
            not a whole number of samples. In the second case the message
            names the nearest valid ``n_intervals``.
    """
    Ts_us = (1.0 / sampling_rate) * 1e6  # sample period in microseconds
    n_points = n_intervals + 1  # Number of points implied by "number of spacings"
    dt_us = length_us / n_intervals  # Intended spacing between points
    step_exact = dt_us / Ts_us
    step_rounded = int(round(step_exact))  # Samples per spacing

    if step_rounded < 1:
        raise ValueError(
            f"Requested spacing {dt_us * 1000:.3f} ns is < 1 sample ({Ts_us * 1000:.3f} ns)."
        )

    # If not aligned, suggest nearest valid n_intervals
    if abs(step_exact - step_rounded) > tol_samples:
        nearest_n_intervals = round(length_us / (step_rounded * Ts_us))
        nearest_spacing_us = step_rounded * Ts_us
        max_interval = step_rounded * Ts_us * nearest_n_intervals
        raise ValueError(
            f"Spacing {dt_us:.9f} µs is not on the sampling grid "
            f"({step_exact:.9f} samples/step, nearest integer {step_rounded}).\n"
            f"Nearest valid n_intervals: {nearest_n_intervals} "
            f"(spacing {nearest_spacing_us:.9f} µs)."
            f"Maximum interval: {max_interval:.9f} µs."
        )

    idx = np.arange(n_points, dtype=np.int64) * step_rounded
    t_us = idx * Ts_us

    return t_us[1:].tolist()


def generate_sequence(params: dict[str, Any]) -> dict[str, Any]:
    """
    Write the Rabi pulse sequence; entry point called by QuPyt.

    QuPyt loads this module from ``ps_path`` and calls this function with the
    ``pulse_sequence`` section of the measurement configuration.

    Args:
        params: Pulse sequence parameters. Required keys: ``max_mw_duration``,
            ``number_measurements``, ``laser_duration``, ``AWG_frequency``,
            ``sampling_rate``. Optional keys with defaults: ``MW_amplitude``
            (1.0), ``AOM_frequency`` (250e6), ``readout_offset`` (1.0),
            ``laser_mw_offset`` (0.5), ``mw_laser_offset`` (0.5). See
            :func:`gen_rabi` for units.

    Returns:
        An empty dict: this sequence changes no other measurement parameters.

    Raises:
        ValueError: If the parameters are invalid. See :func:`gen_rabi`.
    """
    return gen_rabi(
        float(params.get("max_mw_duration")),
        int(params.get("number_measurements")),
        float(params.get("laser_duration")),
        float(params.get("AWG_frequency")),
        float(params.get("sampling_rate")),
        float(params.get("MW_amplitude", 1.0)),
        float(params.get("AOM_frequency", 250e6)),
        float(params.get("readout_offset", 1.0)),
        float(params.get("laser_mw_offset", 0.5)),
        float(params.get("mw_laser_offset", 0.5)),
    )


def gen_rabi(
    max_mw_duration: float,
    number_measurements: int,
    laser_duration: float,
    AWG_frequency: float,
    sampling_rate: float,
    MW_amplitude: float,
    AOM_frequency: float,
    readout_offset: float,
    laser_mw_offset: float,
    mw_laser_offset: float,
) -> dict:
    """
    Write the Rabi pulse sequence to ``sequence_0.yaml`` in the sequence directory.

    Play order: ``wait_loop``, ``start_block``, ``wait_loop``, then one
    measurement block per MW duration. Every block has two halves of equal
    length. Each half has an initialization laser and a readout laser; each
    half of a measurement block also has a READ trigger. Only the first half
    of a measurement block has the MW pulse. ``start_block`` also has the
    START trigger.

    Args:
        max_mw_duration: Longest MW pulse in microseconds.
        number_measurements: Number of readings the sensor records. Must be
            even: 2 readings per MW duration.
        laser_duration: Length of each laser pulse in microseconds.
        AWG_frequency: Frequency of the MW pulse in Hz.
        sampling_rate: Sampling rate of the synchroniser in samples per second.
        MW_amplitude: Amplitude of the MW pulse. Full scale is 1.0.
        AOM_frequency: Frequency of the laser pulse signal in Hz.
        readout_offset: Time from the start of the readout laser to the READ
            trigger in microseconds.
        laser_mw_offset: Gap from the end of the initialization laser to the
            MW pulse in microseconds.
        mw_laser_offset: Gap from the end of the MW pulse to the readout laser
            in microseconds.

    Returns:
        An empty dict: this sequence changes no other measurement parameters.

    Raises:
        ValueError: If ``number_measurements`` is odd or below 2, or if the
            MW durations do not fit the sampling grid.
    """

    # Every measurement block records 2 readings, one per half.
    if number_measurements < 2 or number_measurements % 2:
        raise ValueError(
            "number_measurements must be an even number of at least 2 "
            f"(2 readings per MW duration), got {number_measurements}."
        )

    # Readout and extra timing
    buffer_time = 0.5  # between lasers + laser_mw_offset and mw_laser_offset
    read_trigger_duration = 1

    time_half = (
        buffer_time
        + max_mw_duration
        + 2 * laser_duration
        + laser_mw_offset
        + mw_laser_offset
    )
    total_time = 2 * time_half

    mw_duration_count: int = number_measurements // 2
    mw_durations = linspace_discrete_by_intervals(
        max_mw_duration, mw_duration_count, sampling_rate
    )

    rabi = YamlSequence(duration=total_time)

    rabi.add_pulse(
        "START",
        0.1,  # Starting time of the pulse.
        read_trigger_duration,  # Pulse duration.
        # This pulse appears only in start_block.
        sequence_blocks=["start_block"],
    )

    def add_laser_pulses(mw_duration: float, sequence_blocks: list[str]) -> None:
        """
        Add the initialization and readout laser of both halves to the given blocks.

        Args:
            mw_duration: MW pulse length in microseconds. Sets the start of the
                readout laser.
            sequence_blocks: Names of the blocks that get the laser pulses.
        """
        for j in range(2):
            rabi.add_pulse(  # initialization laser
                "LASER",
                j * time_half + buffer_time,
                laser_duration,
                frequency=AOM_frequency,
                amplitude=0.2,
                sequence_blocks=sequence_blocks,
            )
            rabi.add_pulse(  # readout laser
                "LASER",
                j * time_half
                + buffer_time
                + laser_duration
                + laser_mw_offset
                + mw_duration
                + mw_laser_offset,
                laser_duration,
                frequency=AOM_frequency,
                amplitude=0.2,
                sequence_blocks=sequence_blocks,
            )

    # Warm-up blocks get the laser pulses once, with the timing of the first measurement block.
    warm_up_blocks: list[str] = ["wait_loop", "start_block"]
    add_laser_pulses(mw_durations[0], warm_up_blocks)

    for i, pulse in enumerate(mw_durations):
        measurement_block: str = f"block_{i}"
        rabi.add_pulse(
            "MW",
            buffer_time + laser_duration + laser_mw_offset,
            pulse,
            amplitude=MW_amplitude,
            frequency=AWG_frequency,
            sequence_blocks=[measurement_block],
        )
        add_laser_pulses(pulse, [measurement_block])
        for j in range(2):
            rabi.add_pulse(
                "READ",
                j * time_half
                + buffer_time
                + laser_duration
                + laser_mw_offset
                + pulse
                + mw_laser_offset
                + readout_offset,
                read_trigger_duration,
                sequence_blocks=[measurement_block],
            )

    rabi.sequencing_order = ["wait_loop", "start_block", "wait_loop"] + [
        f"block_{p}" for p in range(len(mw_durations))
    ]  # add the first block at the end to ensure it is executed first
    rabi.sequencing_repeats = [1, 1, 1] + (
        [1] * (len(mw_durations))
    )  # execute each block once
    rabi.write()
    return {}
