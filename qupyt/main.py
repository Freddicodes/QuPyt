"""
Main programm. Measurement loop is started from here.
"""

import logging
import os
import platform
import threading
import time
import traceback
from datetime import date
from pathlib import Path
from queue import Queue
from time import sleep
from typing import Any

import yaml
from watchdog.events import (
    FileClosedEvent,
    FileModifiedEvent,
    FileSystemEvent,
    PatternMatchingEventHandler,
)
from watchdog.observers import Observer

from qupyt.config import Settings, get_settings, load_settings, make_userdirs
from qupyt.hardware.device_handler import DeviceHandler, DynamicDeviceHandler
from qupyt.hardware.sensor.base import Sensor
from qupyt.hardware.synchroniser.base import Synchroniser
from qupyt.measurement_logic.run_measurement import run_measurement
from qupyt.pulse_sequences.pulse_sequence_handler import (
    update_params_dict,
    write_user_ps,
)
from qupyt.utils.log_format import PaddedFormatter

logger = logging.getLogger(__name__)

qupyt_logo_text = """                                                                                                        
                                                                                                         
     QQQQQQQQQ                       PPPPPPPPPPPPPPPPP                                     tttt          
   QQ:::::::::QQ                     P::::::::::::::::P                                 ttt:::t          
 QQ:::::::::::::QQ                   P::::::PPPPPP:::::P                                t:::::t          
Q:::::::QQQ:::::::Q                  PP:::::P     P:::::P                               t:::::t          
Q::::::O   Q::::::Quuuuuu    uuuuuu    P::::P     P:::::Pyyyyyyy           yyyyyyyttttttt:::::ttttttt    
Q:::::O     Q:::::Qu::::u    u::::u    P::::P     P:::::P y:::::y         y:::::y t:::::::::::::::::t    
Q:::::O     Q:::::Qu::::u    u::::u    P::::PPPPPP:::::P   y:::::y       y:::::y  t:::::::::::::::::t    
Q:::::O     Q:::::Qu::::u    u::::u    P:::::::::::::PP     y:::::y     y:::::y   tttttt:::::::tttttt    
Q:::::O     Q:::::Qu::::u    u::::u    P::::PPPPPPPPP        y:::::y   y:::::y          t:::::t          
Q:::::O     Q:::::Qu::::u    u::::u    P::::P                 y:::::y y:::::y           t:::::t          
Q:::::O  QQQQ:::::Qu::::u    u::::u    P::::P                  y:::::y:::::y            t:::::t          
Q::::::O Q::::::::Qu:::::uuuu:::::u    P::::P                   y:::::::::y             t:::::t    tttttt
Q:::::::QQ::::::::Qu:::::::::::::::uuPP::::::PP                  y:::::::y              t::::::tttt:::::t
 QQ::::::::::::::Q  u:::::::::::::::uP::::::::P                   y:::::y               tt::::::::::::::t
   QQ:::::::::::Q    uu::::::::uu:::uP::::::::P                  y:::::y                  tt:::::::::::tt
     QQQQQQQQ::::QQ    uuuuuuuu  uuuuPPPPPPPPPP                 y:::::y                     ttttttttttt  
             Q:::::Q                                           y:::::y                                   
              QQQQQQ                                          y:::::y                                    
                                                             y:::::y                                     
                                                            y:::::y                                      
                                                           yyyyyyy                                       
                                                                                                         
"""


def _configure_logging(settings: Settings) -> None:
    logfile = settings.log_dir / f"log_{date.today()}.log"
    # The file gets everything.
    file_handler = logging.FileHandler(logfile, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    # The console gets warnings and above; with --verbose, everything at log_level.
    console_handler = logging.StreamHandler()
    if settings.log_to_console:
        console_handler.setLevel(settings.log_level)
    else:
        console_handler.setLevel(logging.WARNING)
    formatter = PaddedFormatter(
        "%(levelname)-8s %(asctime)s %(name)s: %(message)s",
        datefmt="%Y/%m/%d %I:%M:%S %p",
    )
    for handler in (file_handler, console_handler):
        handler.setFormatter(formatter)
    logging.basicConfig(
        handlers=[file_handler, console_handler],
        level=logging.DEBUG,
        force=True,
    )


queue: Queue[str]
event_thread: threading.Event
stop: threading.Event


def _write_status(status: str) -> None:
    """
    Write the QuPyt status to ``status.txt`` in the home directory.

    The status is written to ``status.txt.tmp`` first and then moved onto
    ``status.txt`` with :func:`os.replace`, so a client polling the file
    always reads a complete status, never an empty or partly written one.
    On Windows the replace fails while a reader has the file open, so it is
    retried up to 10 times, 0.1 s apart.

    Args:
        status: Status to write, ``"busy"`` or ``"ready"``.
    """
    status_file = get_settings().home_dir / "status.txt"
    tmp_file = status_file.with_name("status.txt.tmp")
    tmp_file.write_text(status, encoding="utf-8")

    # If the file is currently read the replace can fail. Thus a retry is attempted.
    for attempt in range(10):
        try:
            os.replace(tmp_file, status_file)
            return
        except PermissionError:
            if attempt == 9:
                logger.warning(f"Could not update {status_file}. Keeping old status")
            sleep(0.1)


def _set_busy() -> None:
    """
    Mark QuPyt as busy: a measurement is being prepared or running.

    Raises:
        PermissionError: If ``status.txt`` cannot be replaced, see
            :func:`_write_status`.
    """
    _write_status("busy")


def _set_ready() -> None:
    """
    Mark QuPyt as ready: no measurement is running and new instruction
    files are accepted.

    Raises:
        PermissionError: If ``status.txt`` cannot be replaced, see
            :func:`_write_status`.
    """
    _write_status("ready")


def _read_instruction_file(path: Path) -> dict | None:
    """
    Read an instruction YAML file. Retry once in case it is still being
    written; return None (and leave the file in place) if it is still
    missing, invalid or not a mapping.
    """
    for attempt in range(2):
        if attempt:
            time.sleep(0.5)
        try:
            with open(path, "r", encoding="utf-8") as file:
                params = yaml.safe_load(file)
        except (FileNotFoundError, yaml.YAMLError) as excpt:
            problem = repr(excpt)
            continue
        if isinstance(params, dict):
            return params
        problem = f"content is {type(params).__name__}, not a mapping"
    logger.error(f"Could not read instruction file {path} ({problem}), skipping it.")
    return None


def _ensure_same_values_for_loop_and_data(params: dict[str, Any]) -> None:
    """
    Check that the measurement loops and the data array use the same step counts.

    ``run_measurement`` loops over the top-level ``dynamic_steps`` and
    ``pulse_sequence_steps``, while ``Data`` sizes its array from
    ``data.dynamic_steps`` and ``data.ps_steps``. If they differ, the run
    either fails mid-measurement with an ``IndexError`` or saves the extra
    steps as zeros. Call this after the pulse sequence parameters are merged
    and before any hardware is opened.

    Args:
        params: Instruction file parameters.

    Raises:
        KeyError: If ``dynamic_steps`` or ``data.dynamic_steps`` is missing.
        ValueError: If a loop and data step count differ.
    """
    data_config = params["data"]

    # Required on both sides: main.py and Data have no default
    loop_value = int(params["dynamic_steps"])
    data_value = int(data_config["dynamic_steps"])
    if loop_value != data_value:
        raise ValueError(
            f"dynamic_steps ({loop_value}) does not match data.dynamic_steps ({
                data_value
            })"
        )

    # Optional on both sides: run_measurement and Data default to 1
    loop_value = int(params.get("pulse_sequence_steps", 1))
    data_value = int(data_config.get("ps_steps", 1))
    if loop_value != data_value:
        raise ValueError(
            f"pulse_sequence_steps ({loop_value}) does not match data.ps_steps ({
                data_value
            })"
        )


def parse_input() -> None:
    static_devices = DeviceHandler({})
    dynamic_devices = DynamicDeviceHandler({}, number_dynamic_steps=1)
    while not stop.is_set():
        if queue.empty():
            static_devices.update_devices({})
            dynamic_devices.update_devices({})
            _set_ready()
            event_thread.wait(timeout=0.5)
            event_thread.clear()
            continue
        running_file = None
        success_status = "failed"
        try:
            _set_busy()

            # This is the only consumer, so the queue is not empty here
            instruction_file = queue.get()
            instruction_path = Path(instruction_file)
            if not instruction_path.exists():
                # Already processed (duplicate event) or removed; skip
                continue

            logger.info("Started new measurement", extra={"right": "start"})

            params = _read_instruction_file(instruction_path)
            if params is None:
                continue

            # Use timestamped _running filename to avoid collisions
            timestamp = int(time.time() * 1000)  # milliseconds
            running_file = f"{instruction_file}_running_{timestamp}"
            os.replace(instruction_file, running_file)

            # Update parameters
            parameter_update = write_user_ps(
                Path(params["ps_path"]), params["pulse_sequence"]
            )
            update_params_dict(params, parameter_update)

            # Loop and data array must use the same step counts
            _ensure_same_values_for_loop_and_data(params)

            # Create measurement objects
            synchroniser = Synchroniser.create(
                params["synchroniser"]["type"],
                params["synchroniser"]["config"],
                params["synchroniser"]["channel_mapping"],
            )
            sensor = Sensor.create(params["sensor"]["type"], params["sensor"]["config"])

            # Update devices
            static_devices.update_devices(params["static_devices"])
            dynamic_devices.number_dynamic_steps = int(params["dynamic_steps"])
            dynamic_devices.update_devices(params["dynamic_devices"])

            # Run the measurement
            success_status = run_measurement(
                static_devices, dynamic_devices, sensor, synchroniser, params
            )

        except Exception:
            logger.exception("Exception in main measurement loop")
            traceback.print_exc()

        finally:
            # Rename the instruction file by outcome, also if anything raised
            if running_file is not None and os.path.exists(running_file):
                if success_status == "success":
                    os.remove(running_file)
                else:
                    os.replace(running_file, f"{instruction_file}_failed_{timestamp}")


class WaitingRoomEventHandler(PatternMatchingEventHandler):
    """
    A custom event handler for monitoring changes in specific files.

    This handler extends PatternMatchingEventHandler to react to file modifications
    and closures. It uses different methods based on the operating system:
    - On Windows, it handles file modifications.
    - On other systems, it handles file closures.

    Attributes:
        patterns (list): list of file patterns to include in monitoring.
        ignore_patterns (list): list of file patterns to exclude from monitoring.
        ignore_directories (bool): Whether to ignore changes in directories.
        case_sensitive (bool): Whether file pattern matching is case sensitive.
    """

    def __init__(
        self,
        patterns: list[str] | None = None,
        ignore_patterns: list[str] | None = None,
        ignore_directories: bool = False,
        case_sensitive: bool = False,
    ) -> None:
        """
        Initialize the event handler with the specified parameters.

        Args:
            patterns (list, optional): list of file patterns to include in monitoring.
            ignore_patterns (list, optional): list of file patterns to exclude from monitoring.
            ignore_directories (bool, optional): Whether to ignore changes in directories. Defaults to False.
            case_sensitive (bool, optional): Whether file pattern matching is case sensitive. Defaults to False.
        """
        super().__init__(
            patterns=patterns,
            ignore_patterns=ignore_patterns,
            ignore_directories=ignore_directories,
            case_sensitive=case_sensitive,
        )
        if platform.system() == "Windows":
            self.on_modified = self._on_modified
        elif platform.system() == "Linux":
            self.on_closed = self._on_closed
        else:  # macOS or other
            self.on_created = self._on_created
            self.on_modified = self._on_modified
        # A rename into the waiting room emits only a moved event.
        self.on_moved = self._on_moved

    def _on_closed(self, event: FileClosedEvent) -> None:
        """
        Handle the event when a monitored file is closed.

        This method is called when a file matching the specified patterns is closed.
        It puts the file path in a queue and triggers the event thread.

        Args:
            event (FileClosedEvent): The event object containing information about the closed file.
        """
        queue.put(event.src_path)
        event_thread.set()

    def _on_modified(self, event: FileModifiedEvent) -> None:
        """
        Handle the event when a monitored file is modified.

        This method is called when a file matching the specified patterns is modified.
        It puts the file path in a queue, waits briefly, and triggers the event thread.

        Args:
            event (FileModifiedEvent): The event object containing information about the modified file.
        """
        queue.put(event.src_path)
        sleep(0.1)
        event_thread.set()

    def _on_created(self, event: FileSystemEvent) -> None:
        """
        Handle the event when a monitored file is created.

        This method is called when a file matching the specified patterns is created.
        It puts the file path in a queue, waits briefly, and triggers the event thread.

        Args:
            event: The event object containing information about the modified file.
        """
        queue.put(event.src_path)
        sleep(0.1)
        event_thread.set()

    def _on_moved(self, event: FileSystemEvent) -> None:
        """
        Handle the event when a monitored file is moved.

        This method is called when a file matching the specified patterns is moved.
        It puts the destination path in a queue if it is a YAML file (e.g. an atomic
        write renaming ``job.tmp`` to ``job.yaml``), waits briefly, and triggers the
        event thread. Moves away from a YAML name (e.g. to ``*_running_*``) are ignored.

        Args:
            event: The event object containing information about the moved file.
        """
        if Path(event.dest_path).suffix != ".yaml":
            return
        queue.put(event.dest_path)
        sleep(0.1)
        event_thread.set()


def _get_observer_event_hanlder() -> WaitingRoomEventHandler:
    patterns = ["**/*.yaml"]
    ignore_patterns = None
    ignore_directories = True
    case_sensitive = True
    return WaitingRoomEventHandler(
        patterns, ignore_patterns, ignore_directories, case_sensitive
    )


def _get_observer(event_handler: WaitingRoomEventHandler) -> Observer:
    path = get_settings().waiting_room_dir
    go_recursively = False
    my_observer = Observer()
    my_observer.schedule(event_handler, path, recursive=go_recursively)
    return my_observer


def _queue_leftover_files(waiting_room: Path) -> None:
    """
    Handle files left in the waiting room by a previous session: mark
    interrupted runs (``*_running_*``) as failed and queue pending YAML
    files, oldest first.
    """
    for running_file in waiting_room.glob("*_running_*"):
        failed_file = running_file.with_name(
            running_file.name.replace("_running_", "_failed_", 1)
        )
        os.replace(running_file, failed_file)
        logger.warning(f"Interrupted run {running_file.name} marked as failed.")
    for yaml_file in sorted(waiting_room.glob("*.yaml"), key=os.path.getmtime):
        queue.put(str(yaml_file))


def print_to_console_and_log(msg: str) -> None:
    """
    Print a message to the console (sys.stdout) and the log at level 'INFO'.
    """
    logger.info(msg)

    # only log to console extra if not done by logger
    for handler in logging.root.handlers:
        # print(handler, type(handler))
        if (
            isinstance(handler, logging.StreamHandler)
            and not isinstance(handler, logging.FileHandler)
            and handler.level > logging.INFO
        ):
            print(msg, flush=True)


def main() -> None:
    """
    Start the main measurement loop.
    """
    settings = load_settings()
    make_userdirs()
    _configure_logging(settings)
    print_to_console_and_log(f"Welcome to\n{qupyt_logo_text}")
    exit(2)
    print_to_console_and_log(
        f"Waiting for changes in: {str(settings.waiting_room_dir.absolute())}"
    )
    global event_thread
    event_thread = threading.Event()
    global stop
    stop = threading.Event()
    global queue
    queue = Queue()
    event_handler = _get_observer_event_hanlder()
    observer = _get_observer(event_handler)
    thread = threading.Thread(target=parse_input)
    observer.start()
    _queue_leftover_files(settings.waiting_room_dir)
    thread.start()
    try:
        while True:
            sleep(0.5)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        stop.set()
        observer.stop()
        observer.join()
        thread.join()


if __name__ == "__main__":
    main()
