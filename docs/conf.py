"""Sphinx configuration for django-brok."""

import sys

from importlib.metadata import version as get_version
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

project = "django-brok"
author = "Jhonatan Lopes"
copyright = f"%Y, {author}"  # noqa: A001
release = get_version("django-brok")
version = ".".join(release.split(".")[:2])

extensions = [
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.napoleon",
    "sphinx.ext.intersphinx",
]

source_suffix = {".md": "markdown"}
exclude_patterns = ["_build"]

myst_enable_extensions = ["colon_fence", "deflist"]
myst_heading_anchors = 3

autodoc_member_order = "bysource"
autodoc_typehints = "description"
napoleon_google_docstring = True
napoleon_numpy_docstring = False

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "django": (
        "https://docs.djangoproject.com/en/stable/",
        "https://docs.djangoproject.com/en/stable/_objects/",
    ),
    "factory_boy": ("https://factoryboy.readthedocs.io/en/stable/", None),
}

html_theme = "furo"
html_title = "django-brok"
