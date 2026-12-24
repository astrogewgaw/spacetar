"""
Space molecules in your terminal!

>>> import spacetar
>>> spacetar.molecules(name="ethanol")[0].formula
'CH3CH2OH'
"""

try:
    from spacetar._version import version as __version__
except ImportError:
    __version__ = "unknown"

from spacetar.errors import SpacetarError
from spacetar.models import (
    Author,
    Detection,
    Environment,
    Molecule,
    Reference,
    Source,
    Spectrum,
    Status,
    Telescope,
    Wavelength,
)
from spacetar.search import Results, molecules, references, sources, telescopes

__all__ = [
    "Author",
    "Detection",
    "Environment",
    "Molecule",
    "Reference",
    "Results",
    "Source",
    "SpacetarError",
    "Spectrum",
    "Status",
    "Telescope",
    "Wavelength",
    "__version__",
    "molecules",
    "references",
    "sources",
    "telescopes",
]
