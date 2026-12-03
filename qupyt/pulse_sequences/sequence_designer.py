import hashlib
import logging
import pickle
import re
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from termcolor import colored

from qupyt.config import get_settings

logger = logging.getLogger(__name__)


def resolve_sequence_file(yaml_file: Path | str | None) -> Path:
    if yaml_file is None:
        yaml_file = "sequence_0.yaml"
    yaml_file = Path(yaml_file)
    if not yaml_file.is_absolute():
        yaml_file = get_settings().sequence_dir / yaml_file
    return yaml_file


def parse_awg_flag(selector: str, channels: list[int]) -> tuple[str, int | None]:
    """Parse a flag selector; its suffix is a physical AWG source channel."""
    if (
        not isinstance(selector, str)
        or re.fullmatch(r"[ABCD](?:[12])?", selector) is None
    ):
        raise ValueError(
            f"Invalid AWG flag selector {selector!r}; expected A, B, C, D "
            "or a flag followed by physical AWG channel 1 or 2 (for example A2)."
        )
    channel = int(selector[1]) if len(selector) == 2 else None
    if channel is not None and channel not in channels:
        raise ValueError(
            f"AWG flag selector {selector!r} requests inactive AWG channel "
            f"{channel}; active channels are {channels}."
        )
    return selector[0], channel


class PulseSequenceYaml:
    def __init__(
        self,
        #  Channel list as you think about them
        #  marker 1, marker 2 and so on
        channel_mapping: dict[str, Any],
        #  Source as the AWG thinks about them
        #  e.g. source1 might include analog 1, marker 1, ...
        #  There is one analog channel per source but mulitple makers etc.
        awg_sources: list[int],
        samprate: float,  # = 5e9,
        yaml_file: Path | str | None = None,
    ) -> None:
        self.yaml_file = resolve_sequence_file(yaml_file)
        self.awg_sources = awg_sources
        self.channel_mapping = channel_mapping
        self.samp_rate = float(samprate)  # samples per second

    def _sequence_didnt_change(self) -> bool:
        with open(self.yaml_file, "r", encoding="utf-8") as file:
            sequence_instructions = yaml.safe_load(file)
        # Configuration changes (including A -> A2) must regenerate flag metadata
        # even when the pulse YAML is unchanged.
        sequence_instructions = {
            "sequence": sequence_instructions,
            "channel_mapping": self.channel_mapping,
            "awg_sources": self.awg_sources,
            "sampling_rate": self.samp_rate,
        }
        try:
            with open(
                self.yaml_file.with_suffix(".aux"), "r", encoding="utf-8"
            ) as file:
                previous_sequence_instructions = yaml.safe_load(file)
            with open(
                self.yaml_file.with_suffix(".aux"), "w", encoding="utf-8"
            ) as file:
                yaml.dump(sequence_instructions, file)
            return previous_sequence_instructions == sequence_instructions
        except FileNotFoundError:
            with open(
                self.yaml_file.with_suffix(".aux"), "w", encoding="utf-8"
            ) as file:
                yaml.dump(sequence_instructions, file)
            return False

    def translate_yaml_to_numeric_instructions(self) -> None:
        for selector in self.channel_mapping.values():
            if isinstance(selector, str):
                parse_awg_flag(selector, self.awg_sources)
        if self._sequence_didnt_change():
            return
        with open(self.yaml_file, "r", encoding="utf-8") as file:
            sequence_instructions = yaml.safe_load(file)
        sequence_order = sequence_instructions["sequencing_order"]
        sequencing_repeats = sequence_instructions["sequencing_repeats"]
        duration = float(sequence_instructions["total_duration"])
        sorted_pulse_blocks = sorted(set(sequence_order))
        seq = PulseSequence(
            len(sorted_pulse_blocks),
            duration,
            self.awg_sources,
            samprate=self.samp_rate,
        )
        flag_channels: dict[str, Any] = {}
        for i, block in enumerate(sorted_pulse_blocks):
            flag_channels[block] = []
            for channel, pulses in sequence_instructions[block].items():
                mapped_channel = self.channel_mapping[channel]
                if isinstance(mapped_channel, str):
                    flag_channels[block].append(mapped_channel)
                    continue
                for pulse in pulses.values():
                    seq.add_pulse(
                        i,
                        float(pulse["start"]),
                        float(pulse["duration"]),
                        channel=mapped_channel,
                        inputtype="time",
                        amplitude=float(pulse["amplitude"]),
                        freq=(float(pulse["frequency"]), float(pulse["phase"])),
                    )
        seq.flag_channels = pickle.dumps(flag_channels)
        seq.sequencer = sequencing_repeats
        seq.sequencernames = sequence_order
        seq.make("sequence.npz")


class PulseSequence:
    def __init__(
        self,
        numseqs: int,
        duration: float,
        awg_sources: list[int],
        samprate: float = 2.5e9,
    ) -> None:
        self.samp_rate = samprate  # samples per second
        points = samprate * duration * 1e-6
        self.num_points = int(round(points))
        self.time_us = np.arange(self.num_points) / samprate * 1e6
        self.numseqs = numseqs
        self.awg_sources = awg_sources

        if not np.isclose(points, self.num_points, rtol=0.0, atol=1e-9):
            print(
                colored(
                    "WARNING! the sequence duration is not an integer multiple of samples".ljust(
                        65, "."
                    )
                    + "! [WARNING]",
                    "red",
                )
            )
            logger.warning(
                "The sequence duration is not an integer multiple of samples".ljust(
                    65, "."
                )
                + "[WARNING]"
            )

        #  5 => 1 for analog, 4 for 8 bit marker.
        self.pulses = np.zeros((numseqs, 5 * len(self.awg_sources), self.num_points))
        self.occupied = np.zeros(self.pulses.shape, dtype=bool)
        self.sequencer = None
        self.sequencernames = None
        self.flag_channels: Any
        self.warning_counter = 0
        self.properties = {"Values": "None"}

    def time_to_index(self, time: float) -> int:
        points = self.samp_rate * time * 1e-6
        if not np.isclose(points, int(round(points))):
            print(
                colored(
                    "WARNING! the start or duration time is not an integer multiple of samples".ljust(
                        65, "."
                    )
                    + "! "
                    "[WARNING]",
                    "red",
                )
            )
            print(
                colored(
                    f"WARNING! {points} comp. to {int(round(points))}".ljust(
                        65, "."
                    )
                    + "! [WARNING]",
                    "red",
                )
            )
            logger.warning(
                "The start of duration is not an integer mulitple of samples".ljust(
                    65, "."
                )
                + "[WARNING]"
            )
            self.warning_counter += 1
        return int(round(points))

    def add_pulse(
        self,
        numseq: int | tuple[int, int] | list[int],
        start: float,
        duration: float,
        channel: int = 0,
        inputtype: str = "time",
        amplitude: float = 1.0,
        freq: tuple[float, float] | None = None,
    ) -> None:
        """return       analog channel pulse.
        numseq:          which sequence to add the pulse to.
        start & duration:time in microseconds or points.
        inputtype:       'time'   => input in microseconds
                         'points' => points
        channel can be 0 or 5 and will write to AWG source 1 or 2.
        """
        if inputtype == "time":
            start = self.time_to_index(start)
            duration = self.time_to_index(duration)
        else:
            logger.info("Interpreting input as number of sampling points!")

        if freq is not None:
            frequency, phase = freq
            frequency *= 10**-6
            fr = np.cos(
                2 * np.pi * frequency * self.time_us[int(start) : int(start + duration)]
                + phase
            )
        else:
            fr = 1

        if isinstance(numseq, (tuple, list)):
            seq_index = slice(numseq[0], numseq[1])
        else:
            seq_index = numseq

        samples = slice(int(start), int(start + duration))

        if self.occupied[seq_index, channel, samples].any():
            logger.warning(
                f"Overlapping pulses on AWG channel {channel} "
                f"(sequence {numseq}, samples {samples.start}-{samples.stop})"
            )
            self.warning_counter += 1
        self.occupied[seq_index, channel, samples] = True

        if channel % 5 == 0:
            # Analog channel
            self.pulses[seq_index, channel, samples] += amplitude * fr
            if np.abs(self.pulses[seq_index, channel, samples]).max(initial=0) > 1:
                logger.warning(
                    f"Analog channel {channel} exceeds full scale (|amplitude| > 1)"
                )
                self.warning_counter += 1
        else:
            self.pulses[seq_index, channel, samples] = amplitude * fr

    def make(self, name: str) -> None:
        logger.info(
            f"There where {self.warning_counter} warnings in PS generation".ljust(
                65, "."
            )
            + "[done]"
        )
        final = np.zeros((self.numseqs, 2 * len(self.awg_sources), self.num_points))
        for source_index, source in enumerate(self.awg_sources):
            final[:, 2 * source_index, :] = self.pulses[:, 5 * source_index, :]
            markers = self.pulses[:, 5 * source_index + 1 : 5 * source_index + 5, :] != 0
            final[:, 2 * source_index + 1, :] = (
                markers[:, 0] * 2**7
                + markers[:, 1] * 2**6
                + markers[:, 2] * 2**5
                + markers[:, 3] * 2**4
            )

        hash1 = hashlib.sha1(final.tobytes()).hexdigest()
        hash2 = hashlib.sha1(str(self.sequencer).encode("utf-8")).hexdigest()
        hash3 = hashlib.sha1(str(self.sequencernames).encode("utf-8")).hexdigest()
        hash4 = hash1 + hash2 + hash3
        finalhash = hashlib.sha1(hash4.encode("utf-8")).hexdigest()

        file_dir = get_settings().sequence_dir
        np.savez(
            file_dir / name,
            final,
            self.sequencer,
            self.sequencernames,
            finalhash,
            self.properties,
            self.flag_channels,
        )
        logger.info(f"Pulse sequence written to {name}".ljust(65, ".") + "[done]")


class PulseBlasterSequence:
    def __init__(
        self,
        channel_mapping: dict[str, Any],
        yaml_file: Path | str | None = None,
    ) -> None:
        self.yaml_sequence: dict[str, Any] = self._load_yaml_sequence(
            resolve_sequence_file(yaml_file)
        )
        self.event_times: list[float] = []
        self.event_durations: list[float] = []
        self.event_channel: list[str] = []
        self.events: list[str] = []
        self.channel_bits: list[int] = []
        self.segment_durations: list[float] = []
        self.channel_mapping = channel_mapping
        self.ps: dict[str, Any] = {}
        self.total_duration = self.yaml_sequence["total_duration"]

    def _load_yaml_sequence(self, path: Path) -> dict[str, Any]:
        with open(path, "r", encoding="utf-8") as file:
            yaml_sequence = yaml.safe_load(file)
        return yaml_sequence

    def parse_pulse_sequence_file(self) -> None:
        for block in self.yaml_sequence["sequencing_order"]:
            self._parse_block(self.yaml_sequence[block])

            if not self.event_times:
                # A block without pulses is a wait
                if self.total_duration == "ignore":
                    # if not total duration is specified, we cannot know how long to wait
                    raise ValueError(
                        f"Block {block!r} has no pulses; it needs a total_duration."
                    )
                self.ps[block] = {
                    "channel_bits": [0],
                    "durations": [self.total_duration],
                }
                continue

            self._sort_pulses()
            self._get_event_durations()
            self._compute_channel_bits()
            self.ps[block] = {
                "channel_bits": self.channel_bits,
                "durations": self.event_durations,
            }
            self._reset_attributes()

    def compile(self) -> tuple[list[int], list[float]]:
        """
        combines the individual sub seqeunces into one long sequence that
        can be uploaded to the pulse blaster card in one go.
        """
        channel_bits = []
        bits_duration = []
        sequencing_info = zip(
            self.yaml_sequence["sequencing_order"],
            self.yaml_sequence["sequencing_repeats"],
        )
        for sequence_block, block_repeats in sequencing_info:
            channel_bits += self.ps[sequence_block]["channel_bits"] * block_repeats
            bits_duration += self.ps[sequence_block]["durations"] * block_repeats

        return channel_bits, bits_duration

    def _reset_attributes(self) -> None:
        self.event_times = []
        self.event_durations = []
        self.event_channel = []
        self.events = []
        self.channel_bits = []
        self.segment_durations = []

    def _append_event(self, channel: str, pulse: dict[str, float]) -> None:
        self.event_times.append(pulse["start"])
        self.event_times.append(pulse["start"] + pulse["duration"])
        self.event_channel.append(channel)
        self.event_channel.append(channel)
        self.events.append("up")
        self.events.append("down")

    def _parse_channel(self, channel: str, channel_pulses: dict[str, Any]) -> None:
        for pulse in channel_pulses.values():
            self._append_event(channel, pulse)

    def _parse_block(self, ps_block: dict[str, Any]) -> None:
        for channel, channel_pulses in ps_block.items():
            self._parse_channel(channel, channel_pulses)

    def _sort_pulses(self) -> None:
        self.event_times, self.event_channel, self.events = zip(
            *sorted(zip(self.event_times, self.event_channel, self.events))
        )

    def _get_event_durations(self) -> None:
        self.event_durations = [
            earlier - later for earlier, later in zip(self.event_times[1:], self.event_times[:-1])
        ]
        if self.total_duration == "ignore":
            pass
        elif self.event_times[-1] > self.total_duration:
            self.event_durations.append(self.total_duration - self.event_times[-1])
        elif self.event_times[-1] != self.total_duration:
            self.event_durations.append(round(self.total_duration - self.event_times[-1], 6))

    def _event_to_sign(self, event: str) -> int:
        if event == "up":
            return 1
        if event == "down":
            return -1
        raise ValueError(f'No event {event}, options are "up" or "down"')

    def _compute_channel_bits(self) -> None:
        # Count open pulses per channel; a channel is on while its count > 0,
        # so overlapping pulses on one channel do not carry into other bits.
        on_count: dict[str, int] = {}
        for i, _ in enumerate(self.event_durations):
            channel = self.event_channel[i]
            on_count[channel] = on_count.get(channel, 0) + self._event_to_sign(self.events[i])
            self.channel_bits.append(
                sum(
                    2 ** self.channel_mapping[channel_name]
                    for channel_name, count in on_count.items()
                    if count > 0
                )
            )

        if self.event_times[0] != 0:
            self.channel_bits.insert(0, 0)
            self.event_durations.insert(0, self.event_times[0])
        self._pop_uncessary_entries()

    def _pop_uncessary_entries(self) -> None:
        indices_to_pop = [
            index
            for index, duration in enumerate(self.event_durations)
            if duration == 0
        ]
        for pop_index in reversed(indices_to_pop):
            self.event_durations.pop(pop_index)
            self.channel_bits.pop(pop_index)
