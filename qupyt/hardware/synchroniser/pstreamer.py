import logging
import math
from typing import Any

import numpy as np
import yaml

from qupyt.config import get_settings
from qupyt.exceptions import PulseSequenceError
from qupyt.utils.imports import install_hint

from .base import Synchroniser, _validate_synchroniser_sequence_mode

logger = logging.getLogger(__name__)


class PStreamer(Synchroniser, synchroniser_types=("SwabInstPS",)):
    def __init__(
        self, configuration: dict[str, Any], channel_mapping: dict[str, Any]
    ) -> None:
        with install_hint("pulsestreamer"):
            import pulsestreamer

        self._pulsestreamer = pulsestreamer
        super().__init__(configuration, channel_mapping)
        self.channel_mapping = channel_mapping
        self.sequence = None
        if configuration is not None:
            self._update_from_configuration(configuration)
        self.initial_configuration_dict = configuration
        if getattr(self, "address", None) in (None, "None"):
            self._find_pulse_streamers()

    def __repr__(self) -> str:
        return f"PStreamer(configuration: {self.initial_configuration_dict}, channel_mapping: {self.channel_mapping})"

    def __str__(self) -> str:
        return f"Synchronizer of type PStreamer(configuration: {self.initial_configuration_dict}, channel_mapping: {self.channel_mapping})"

    def _find_pulse_streamers(self) -> None:
        devices = self._pulsestreamer.findPulseStreamers()
        if devices:
            logger.info(f"Detected PulseStreamers: {devices}")
            self.address = devices[0][0]
        else:
            logger.info("PulseStreamer autodetect", extra={"right": "failed"})

    def open(self) -> None:
        """
        Opens the connection with the given device of IP = ip_address.
        If an IP is not introduced -- search a device in the network.
        If an IP is introduced -- checks if correct and tries to connect.
        """
        try:
            self.pulser = self._pulsestreamer.PulseStreamer(self.address)
        except AssertionError as err:
            logger.error(f"No pulse streamer with the IP address {self.address}")
            raise ConnectionError(
                f"Could not connect to the PulseStreamer at {self.address}."
            ) from err
        logger.info(f"Connected PulseStreamer at {self.address}", extra={"right": "done"})

    def close(self) -> None:
        """
        There is no function for closing the connection of the device. We have
        tested that running thousands of connections does not slow down the
        execution, we assume we can call pass on the close function.
        """

    def stop(self) -> None:
        """
        Function that stofull_pulse_list the playing sequence and sets all
        the channels to a ZERO state (0V).
        """
        # define the final state of the Pulsestreamer
        _ = self._pulsestreamer.OutputState.ZERO()
        # force the final state.
        self.pulser.forceFinal()
        # print a text if the program has successfully ended
        if not self.pulser.isStreaming():
            logger.info("Stopped PulseStreamer sequence", extra={"right": "done"})
        else:
            logger.warning("Could not stop the PulseStreamer sequence")

    def write_digital_sequence(self, channel_key: str) -> list[tuple[int, int]]:
        """
        Recieves a dictionary of pulses and returns sequence for the
        PulseStreamer of the given channel: LASER, MW or READ.

        Args:
            channel_key: channel_key of the pulse to be written (LASER, MW or READ)
        """
        self.channel_key = channel_key
        self.digital_sequence = []  # sequence of the channel
        pointer_ns = 0  # pointer in time
        # Check if the asked channel_key exists in the file
        if self.channel_key not in list(self.pulse_list.keys()):
            logger.error("KeyError: No element named " + str(self.channel_key) + ".")
            raise KeyError

        for pulse_index in range(len(self.pulse_list[self.channel_key])):
            # Start and length of the pulse turned into
            # float in case it has str format.
            start_ns = (
                float(
                    self.pulse_list.get(self.channel_key)
                    .get("pulse" + str(pulse_index + 1))
                    .get("start")
                )
                * 1e3
            )
            length_ns = (
                float(
                    self.pulse_list.get(self.channel_key)
                    .get("pulse" + str(pulse_index + 1))
                    .get("duration")
                )
                * 1e3
            )

            # round the start and end to 1ns sampling unit, then compare
            end_ns = start_ns + length_ns
            rounded_start_ns = math.floor(start_ns + 0.5)
            rounded_end_ns = math.floor(end_ns + 0.5)

            if rounded_start_ns != start_ns or rounded_end_ns != end_ns:
                logger.warning(
                    "Warning: Sampling unit is 1ns. Time values are being rounded."
                )
            start_ns = rounded_start_ns
            length_ns = rounded_end_ns - rounded_start_ns

            # Check if pulses are well defined
            if pointer_ns > start_ns:
                logger.error(
                    "Error: "
                    + self.channel_key
                    + " sequence definition makes no sense, pulses are overlaping!"
                )
                raise PulseSequenceError

            # Check for unsupported analog signals
            frequency = (
                self.pulse_list.get(self.channel_key)
                .get("pulse" + str(pulse_index + 1))
                .get("frequency")
            )
            if frequency != 0:
                logger.warning(
                    "Warning: Frequency different than 0. This programm does not support analog signals. Set frequency to 0."
                )
                raise PulseSequenceError

            amplitude = (
                self.pulse_list.get(self.channel_key)
                .get("pulse" + str(pulse_index + 1))
                .get("amplitude")
            )
            if amplitude != 1 or amplitude is None:
                logger.warning(
                    "Warning: Amplitude of the pulse different than 1 (can only be 0 or 1). This programm does not support analog signals. Set amplitude to 1."
                )
                raise PulseSequenceError

            phase = (
                self.pulse_list.get(self.channel_key)
                .get("pulse" + str(pulse_index + 1))
                .get("phase")
            )
            if phase != 0:
                logger.warning(
                    "Warning: Phase of the pulse different than 0. This programm does not support analog signals. Set amplitude to 1."
                )
                raise PulseSequenceError

            self.digital_sequence.append((start_ns - pointer_ns, 0))
            self.digital_sequence.append((length_ns, 1))
            pointer_ns = start_ns + length_ns

        # Check if sequence is longer than the defined total time.
        if pointer_ns > self.total_duration and self.total_duration_unparsed != "ignore":
            logger.error(
                f"Error: {self.channel_key} duration exceeds the defined total time."
            )
            raise PulseSequenceError

        # And the final low tomake the sequence last its length
        if self.total_duration_unparsed != "ignore":
            self.digital_sequence.append((self.total_duration - pointer_ns, 0))
        return self.digital_sequence

    def plot_sequence(self) -> None:
        """
        From the given file plots the defined sequences
        """
        # check if the sequence has been loaded.
        if self.pulser.isStreaming() is True:
            self.sequence.plot()
        else:
            logger.warning("plot_sequence(): no sequence is streaming on the PulseStreamer")

    def load_sequence(self, ps_yaml_file: str = "sequence_0.yaml") -> None:
        """
        Calls the WriteDigSig() function and loads the corresponding sequences
        to the respective channels.
        """
        try:
            # Selected folder:
            self.yaml_file = get_settings().sequence_dir / ps_yaml_file
            with open(self.yaml_file, "r", encoding="utf-8") as file:
                full_pulse_list = yaml.load(file, Loader=yaml.FullLoader)
            # PulseStreamer consumes the expanded pulse program directly; it
            # does not implement Tek AWG parent/child sequencer compression.
            _validate_synchroniser_sequence_mode(
                full_pulse_list, "PulseStreamer", ("flat",)
            )
            sequence_order = full_pulse_list["sequencing_order"]
            sequencing_repeats = full_pulse_list["sequencing_repeats"]

            total_duration_unparsed = full_pulse_list["total_duration"]
            self.total_duration_unparsed = total_duration_unparsed
            if total_duration_unparsed == "ignore":
                self.total_duration = np.inf
            if total_duration_unparsed != "ignore":
                total_duration = float(total_duration_unparsed) * 1e3  # convert to ns
                rounded_total = math.floor(total_duration + 0.5)
                if rounded_total != total_duration:
                    logger.warning(
                        "The total duration is not a multiple of the sampling time "
                        f"and is rounded to {rounded_total} ns"
                    )
                self.total_duration = rounded_total

            # Generate Sequence objects for all pulseseqeunce blocks.
            # These will be sequenced together later.
            sequences_to_write = {}
            for block in set(sequence_order):
                sequences_to_write[block] = self._pulsestreamer.Sequence()
                self.pulse_list = full_pulse_list[block]
                self.check_types(self.pulse_list)
                for channel in self.pulse_list:
                    sequences_to_write[block].setDigital(
                        self.channel_mapping[channel], self.write_digital_sequence(channel)
                    )
            self.sequence = self._pulsestreamer.Sequence()
            for block, repetitions in zip(sequence_order, sequencing_repeats):
                self.sequence += repetitions * sequences_to_write[block]

        except AttributeError:
            logger.exception("pulseseqeunce upload failed")

    def check_types(self, pulse_list: dict[str, dict[str, dict[str, Any]]]) -> None:
        for channel in pulse_list:
            for pulse, pulse_params in pulse_list[channel].items():
                for parameter, parameter_value in pulse_params.items():
                    pulse_list[channel][pulse][parameter] = float(parameter_value)

    def run(self) -> None:
        """
        Function that triggers the device:
        send trigger + play sequence one time.
        For now pass, write it later.
        """
        if self.sequence is None:
            error = RuntimeError(
                "No pulse sequence loaded; the PulseStreamer needs synchroniser.upload: true"
            )
            logger.error(error)
            raise error

        # never runs the seq
        n_runs = 1

        # reset the device - all outputs 0V
        self.pulser.reset()
        self.pulser.constant(self._pulsestreamer.OutputState.ZERO())  # all outputs 0V
        final = self._pulsestreamer.OutputState.ZERO()

        # Start the sequence after the upload and disable
        # the retrigger-function
        start = self._pulsestreamer.TriggerStart.IMMEDIATE
        rearm = self._pulsestreamer.TriggerRearm.MANUAL
        self.pulser.setTrigger(start=start, rearm=rearm)

        # upload the sequence and arm the device
        self.pulser.stream(self.sequence, n_runs, final)
        while self.pulser.isStreaming():
            pass
        # check if the sequence has been started correctly.
        logger.info("Sent run signal to PulseStreamer", extra={"right": "done"})

    def trigger(self) -> None:
        """
        Function that sets the Pulser  to do one loop of the previously-
        defined sequence. It does not ask for a Trigger. It sets the final
        state to the ZERO state. Resets the channels before re-streaming.
        """
        self.pulser.rearm()
        self.pulser.startNow()
        logger.info("Sent play signal to PulseStreamer", extra={"right": "done"})
