Development
===========

Setup
-----

.. code-block:: console

   $ python -m pip install -e ".[dev,docs]"
   $ pre-commit install

``pre-commit install`` has to be run once per clone: git does not install
hooks by itself. Afterwards the hooks run on every ``git commit``:

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Hook
     - What it does
   * - ``black``
     - Formats the staged Python files (line length 88).
   * - ``ruff``
     - Sorts the imports of the staged files (rule ``I`` only, see
       ``[tool.ruff.lint]`` in ``pyproject.toml``).
   * - ``mypy``
     - Type checks ``qupyt``, ``tests`` and
       ``source/example_pulse_sequences`` with the strict settings in
       ``pyproject.toml``. Currently manual only:
       ``pre-commit run mypy --hook-stage manual``.

If a hook changes a file, the commit is stopped. Add the changed files
(``git add``) and commit again.

Tests
-----

.. code-block:: console

   $ python -m pytest tests

Code style
----------

The rules are in ``style.md`` in the repository root. In short:

* PEP 8; formatting and import order are done by the hooks.
* Speaking, lowercase names; no shorthands. Acronyms only if they are in the
  :doc:`glossary`. Values with a unit carry the unit in the name
  (``time_s``, ``frequency_hz``, ``power_dbm``); SI units, time may be in
  µs (``time_us``).
* Type hints on every function, including tests and example scripts. No
  ``from __future__ import annotations`` (Python 3.14).
* Google style docstrings.
* Every module logs through ``logger = logging.getLogger(__name__)``; no
  ``print()``. The level comes from the call, never from the text. Values
  for the right end of the line go into
  ``extra={"right": value}``; the formatter pads the line.
* Log every error where it is raised and again where it is handled; errors
  that are part of the normal flow at DEBUG.

Building the documentation
--------------------------

The diagrams are written in PlantUML and need the ``plantuml`` command
(and Java):

.. code-block:: console

   $ brew install plantuml              # macOS
   $ sudo apt install plantuml graphviz  # Debian / Ubuntu

Then:

.. code-block:: console

   $ make html          # output in build/html

On Read the Docs, ``plantuml`` and ``graphviz`` are installed through
``.readthedocs.yaml``.
