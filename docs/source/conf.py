"""
Sphinx configuration for spacetar's documentation.
"""

from datetime import date

project = "spacetar"
author = "Ujjwal Panda"
copyright = f"2021-{date.today().year}, Ujjwal Panda"
html_theme = "furo"
html_title = "spacetar"
html_baseurl = "https://astrogewgaw.github.io/spacetar/"

extensions = [
    "myst_parser",
    "sphinx_sitemap",
    "sphinx_copybutton",
    "sphinx.ext.autodoc",
    "sphinx.ext.githubpages",
    "sphinx.ext.viewcode",
    "sphinx.ext.napoleon",
    "sphinx_autodoc_typehints",
    "sphinx.ext.autosectionlabel",
]

myst_enable_extensions = ["colon_fence", "deflist"]
autosectionlabel_prefix_document = True
autodoc_member_order = "bysource"
autodoc_default_options = {"members": True, "show-inheritance": True}
sitemap_url_scheme = "{link}"
exclude_patterns = ["build"]

# These are about imports inside SQLAlchemy, not about anything here.
suppress_warnings = ["sphinx_autodoc_typehints.guarded_import"]
