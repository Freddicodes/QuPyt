# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

import os
import sys

sys.path.insert(0, os.path.abspath(".."))

project = "QuPyt"
copyright = "2023, Karl Briegel"
author = "Karl Briegel"
release = "0.1.0"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.inheritance_diagram",
    # Google-style docstrings (see style.md).
    "sphinx.ext.napoleon",
    # UML diagrams (``.. uml::``); needs the ``plantuml`` command, see development.rst.
    "sphinxcontrib.plantuml",
]
autodoc_member_order = "bysource"

# Render the UML diagrams as SVG images.
plantuml_output_format = "svg_img"

templates_path = ["_templates"]
exclude_patterns = []
html_extra_path = ["example_configs/"]


# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

# html_theme = 'alabaster'
html_theme = "sphinx_rtd_theme"
# html_theme = 'furo'
