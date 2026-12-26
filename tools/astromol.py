"""
Reading Brett McGuire's astromol, the living version of his census of molecules in space:
https://github.com/bmcguir2/astromol.
"""

import json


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
