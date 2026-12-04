Welcome to QuPyt's documentation!
=================================

QuPyt is lab software for quantum sensing measurements. It is built around
three kinds of hardware:

#. A :term:`sensor` that records the values of interest (camera, photodiode
   read by a :term:`DAQ`, ...).
#. Zero or more :term:`devices <device>` that act on the sample, e.g. signal
   sources or power supplies. A :term:`static device` keeps its values for the
   whole measurement; a :term:`dynamic device` gets new values in every
   :term:`dynamic step`.
#. A :term:`synchroniser` that plays a pulse sequence and so times all pulses,
   readouts and triggers.

A measurement is described in a YAML file. QuPyt watches the
:term:`waiting room` folder; every YAML file placed there is run as one
measurement, and the data is saved as a NumPy file next to a YAML file with
all settings.

How to read this documentation:

* New users start with :doc:`getting_started` and then
  :doc:`measurement_specification`.
* :doc:`measurement_flow` explains what happens from the file in the waiting
  room to the saved data.
* :doc:`pulse_sequences` explains how to write the pulse sequence script.
* :doc:`architecture` and :doc:`hardware` are for adding new hardware.
* Abbreviations and QuPyt terms are explained in the :doc:`glossary`.

If you have questions or suggestions or would like to contribute,
head over to our `github <https://github.com/KarDB/QuPyt.git>`_.

.. toctree::
   :maxdepth: 2
   :caption: Using QuPyt

   getting_started
   measurement_specification
   measurement_flow
   pulse_sequences
   data_handling
   configuration
   hardware

.. toctree::
   :maxdepth: 2
   :caption: Developing QuPyt

   architecture
   development

.. toctree::
   :maxdepth: 1
   :caption: Reference

   glossary
   api_reference/api_reference
   example_configs/example_configs
   example_pulse_sequences/example_pulse_sequences


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
