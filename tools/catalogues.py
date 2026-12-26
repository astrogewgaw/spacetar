"""
Reading everything else: Brett McGuire's astromol, the living version of his census of
molecules in space (https://github.com/bmcguir2/astromol), and the lists of entries in
the spectroscopic catalogues, which are CDMS, JPL and HITRAN.
"""

import json
import re

from astrochymist import text


def molecules(source: str) -> list[str]:
    """
    What astromol says about each molecule itself, a line each.
    """

    lines = []
    for m in json.loads(source):
        numbers = {**(m["rotcon"] or {}), **(m["dipole"] or {})}
        known = [f"{k} = {numbers[k]}" for k in "ABCabc" if numbers.get(k) is not None]
        about = f"{m['label'].removeprefix('mol:')} ({m['name']})"
        lines.append(": ".join([about, *([", ".join(known)] if known else [])]))
    return lines


def detections(source: str) -> list[str]:
    """
    What astromol says about each detection, a line each.
    """

    lines = []
    for d in json.loads(source):
        what = d["molecule"].removeprefix("mol:")
        status = d.get("status") or "secure"
        where = ", ".join(d["sources"]) or "no source"
        papers = ", ".join(p for found in d["refs"].values() for p in found)
        lines.append(f"{what}, {d['type']}, {d['year']}, {status}, {where}: {papers}")
    return lines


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
