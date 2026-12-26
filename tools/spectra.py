"""
Reading the lists of entries in spectroscopic catalogues: CDMS, JPL and HITRAN.
"""

import re

from astrochymist import text


def cdms(page: str) -> list[str]:
    """
    The entries in CDMS.
    """

    found = re.findall(r"(?i)<td>(\d{6})<td>(.*?)<td", page)
    return [f"{tag}: {text(cell)}" for tag, cell in found]


def jpl(page: str) -> list[str]:
    """
    The entries in the JPL catalogue.
    """

    found = [(line[:6].strip(), line[7:20].strip()) for line in page.splitlines()]
    return [f"{tag.zfill(6)}: {name}" for tag, name in found if tag.isdigit()]


def hitran(page: str) -> list[str]:
    """
    The molecules in HITRAN.
    """

    pattern = r"(?is)<td>(\d+)</td>\s*<td>.*?</td>\s*<td>(.*?)</td>"
    return [f"{tag}: {text(name)}" for tag, name in re.findall(pattern, page)]
