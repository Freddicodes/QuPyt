Measurement Flow
================

This page follows one measurement from the YAML file in the
:term:`waiting room` to the saved data. The code is in ``qupyt/main.py``
(``main``, ``parse_input``) and ``qupyt/measurement_logic/run_measurement.py``
(``run_measurement``).

Threads
-------

QuPyt runs three threads:

* the **main thread** starts everything and waits for :kbd:`Ctrl+C`,
* the **file watcher** (watchdog ``Observer``) puts the path of every new
  ``.yaml`` file in the waiting room into a queue,
* the **worker** (``parse_input``) takes one path at a time from the queue and
  runs the measurement.

Because there is only one worker, measurements never run in parallel; files
are run in the order they arrive.

.. uml::
   :caption: Start-up and shutdown (main thread)

   @startuml
   start
   :load settings;
   :create ~/.qupyt folders;
   :configure logging;
   :start file watcher on waiting room;
   :rename leftover *_running_* files to *_failed_*;
   :queue *.yaml files already in the waiting room (oldest first);
   :start worker thread;
   repeat
     :sleep 0.5 s;
   repeat while (Ctrl+C?) is (no)
   ->yes;
   :set stop flag;
   :stop file watcher;
   :wait for worker to finish;
   stop
   @enduml

Which file events are used depends on the operating system: closed files on
Linux, modified files on Windows, created and modified files on macOS. On all
systems a file renamed into the waiting room (moved event) is used.

One measurement (worker)
------------------------

.. uml::
   :caption: Worker loop (``parse_input``)

   @startuml
   start
   repeat
     if (queue empty?) then (yes)
       :close all devices;
       :status.txt = ready;
       :wait up to 0.5 s for a new file;
     else (no)
       :status.txt = busy;
       :take next path from queue;
       if (file still exists?) then (yes)
         :read YAML (one retry after 0.5 s);
         if (valid mapping?) then (yes)
           :rename to <name>_running_<ms>;
           :delete old sequence_*.yaml;
           :run pulse sequence script\n(generate_sequence);
           :merge returned values into the parameters;
           :check step counts\n(loop vs. data);
           :create synchroniser and sensor;
           :open new / update reused devices;
           :run_measurement;
           :delete file (success) or\nrename to <name>_failed_<ms>;
         else (no)
           :log error, leave file in place;
         endif
       endif
     endif
   repeat while (stop flag set?) is (no)
   stop
   @enduml

Any exception in these steps is logged and the measurement counts as failed;
the worker then continues with the next file.

run_measurement
---------------

.. uml::
   :caption: Calls during ``run_measurement``

   @startuml
   participant "run_measurement" as RM
   participant Data
   participant "static devices" as SD
   participant Synchroniser as SY
   participant Sensor as SE
   participant "dynamic devices" as DD

   RM -> Data : create, set dimensions from sensor,\ncreate array
   RM -> RM : check averages vs. save_in_chunks
   RM -> SD : set_all_params()
   RM -> SY : open()
   loop pulse sequence step p = 0 .. pulse_sequence_steps-1
     RM -> SY : stop()
     alt upload is true
       RM -> SY : load_sequence(sequence_<p>.yaml)
     end
     RM -> SY : run()
     opt p == 0
       RM -> SE : open()
     end
     loop dynamic step d = 0 .. dynamic_steps-1
       RM -> DD : next_dynamic_step()
       note right : set the values of step d
       loop average a = 0 .. averages-1
         RM -> SE : acquire_data(synchroniser)
         SE -> SY : trigger()
         SE --> RM : measurements
         RM -> Data : update_data(data, p, d, a)
       end
     end
   end
   RM -> SE : close()
   RM -> SY : close()
   RM -> Data : save .npy
   RM -> RM : write .yaml (parameters + status)
   @enduml

``acquire_data`` triggers the synchroniser itself, so a sensor can arm its
acquisition before the pulse sequence starts. (The HeliCam currently triggers
first and then starts acquiring.) Before every acquisition QuPyt waits
``sleep`` seconds; ``update_data`` then adds the measurements to the data
array (see :doc:`data_handling`).

The sensor and synchroniser are closed and the files are written in all
cases, also after an error. ``measurement_status`` in the output YAML is
``success`` or ``failed``.

Instruction file states
-----------------------

.. uml::
   :caption: Name of the instruction file in the waiting room

   @startuml
   [*] --> Pending : <name>.yaml placed in waiting room
   Pending --> Pending : unreadable or not a mapping\n(error logged, file kept)
   Pending --> Running : worker picks it up\n<name>.yaml_running_<ms>
   Running --> [*] : success\n(file deleted)
   Running --> Failed : error\n<name>.yaml_failed_<ms>
   Running --> Failed : QuPyt stopped during the run\n(renamed at next start)
   Failed --> [*]
   @enduml

A file that stays as ``Pending`` is not retried automatically; save it again
or rename it to queue it again.

status.txt
----------

``~/.qupyt/status.txt`` lets other programs see whether QuPyt is free:

.. uml::
   :caption: Content of ``status.txt``

   @startuml
   [*] --> ready : worker idle
   ready --> busy : file taken from the queue
   busy --> ready : queue empty again
   @enduml

The file is replaced atomically (written to ``status.txt.tmp``, then moved),
so a reader never sees an empty or partly written status.
