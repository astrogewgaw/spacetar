"""
Finding molecules in spectroscopic catalogues: CDMS, JPL and HITRAN.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from astrochymist import formula as markup
from astrochymist import text
from fetch import CDMS, HITRAN, JPL, fetch

from spacetar import chimie
from spacetar.errors import ParseError

# Conformers of the same molecule: anti, gauche, and combinations for longer chains.
CONFORMERS = re.compile(r"^(?:(?:[ags]|[ag]{2}|[AG][ag]|[Gag']{3,5}|p|o)-)+(?=\S)")


# These have no page of their own in the JPL catalogue, only a line in its list.
UNDOCUMENTED = {"044009", "044012"}


@dataclass
class Entry:
    """
    An entry in a catalogue.
    """

    catalog: str
    tag: str
    formula: str
    name: str
    url: str


def cdms() -> Iterator[Entry]:
    """
    The entries in CDMS.
    """

    page = fetch(CDMS, "cdms.html")
    for tag, cell in re.findall(r"(?i)<td>(\d{6})<td>(.*?)<td", page):
        # Whatever comes after the comma is the state. Semicolons end entities as well.
        what = re.split(r",(?!\d)|;\s|(?<=.)<font", cell)[0]
        yield Entry(
            "CDMS",
            tag,
            CONFORMERS.sub("", markup(what)),
            text(cell),
            f"https://cdms.astro.uni-koeln.de/cgi-bin/cdmsinfo?file=e{tag}.cat",
        )


def jpl() -> Iterator[Entry]:
    """
    The entries in the JPL catalogue.
    """

    for line in fetch(JPL, "jpl.cat").splitlines():
        tag, name = line[:6].strip(), line[7:20].strip()
        if tag.isdigit():
            # Vibrational states come after the formula: CH3OH-v0, or C3H-v4.
            what = re.sub(r"[,-]?\s*v.*$|-atom$", "", name)
            tag = tag.zfill(6)
            url = f"https://spec.jpl.nasa.gov/ftp/pub/catalog/doc/d{tag}.pdf"
            yield Entry("JPL", tag, what, name, JPL if tag in UNDOCUMENTED else url)


def hitran() -> Iterator[Entry]:
    """
    The molecules in HITRAN.
    """

    pattern = r"(?is)<td>(\d+)</td>\s*<td>(.*?)</td>\s*<td>(.*?)</td>"
    for tag, cell, name in re.findall(pattern, fetch(HITRAN, "hitran.html")):
        url = f"https://hitran.org/lbl/2?{tag}=on"
        yield Entry("HITRAN", tag, markup(cell), text(name), url)


def atoms(formula: str) -> tuple | None:
    """
    The atoms and the charge of a molecule, or nothing if it can't be read, or if it is a
    rarer isotopologue.
    """

    if chimie.plain(formula) != formula or re.search(r"D|-\d\d?(?:-|$)", formula):
        return None
    try:
        return tuple(sorted(chimie.composition(formula).items())), chimie.charge(
            formula
        )
    except ParseError:
        return None


def spelling(formula: str) -> str:
    """
    A formula as it is written, but for the bonds, the brackets and any prefix.
    """

    _, stoich, charge = chimie.partition(formula)
    return re.sub(r"[()\[\]\s]", "", stoich + charge)


def prefix(formula: str) -> str:
    """
    What comes before a formula and tells isomers apart, such as "c-".
    """

    return chimie.partition(formula)[0]


def match(molecules: list[dict], chosen: dict[str, str | None]) -> tuple[dict, list]:
    """
    The entries for each molecule, by its label, and those that can't be placed. An entry
    belongs to a molecule if both are written in the same way, and no other molecule is.
    What is `chosen` by hand goes first: from a formula in a catalogue to a label.
    """

    placed, unplaced = {}, []
    same = {}
    for m in molecules:
        same.setdefault(atoms(m["formula"]), []).append(m)
    for entry in [*cdms(), *jpl(), *hitran()]:
        if entry.formula in chosen:
            label = chosen[entry.formula]
            if label:
                placed.setdefault(label, []).append(entry)
            continue
        key = atoms(entry.formula)
        if key is None or key not in same:
            continue
        written = [
            m
            for m in same[key]
            if spelling(entry.formula)
            in (spelling(m["label"].split(" ")[0]), spelling(m["formula"]))
        ]
        exact = [m for m in written if prefix(m["label"]) == prefix(entry.formula)]
        # Without a prefix on either side, there is only one way to read it.
        found = exact if len(exact) == 1 else []
        if len(found) == 1:
            placed.setdefault(found[0]["label"], []).append(entry)
        else:
            unplaced.append((entry, same[key]))
    return placed, unplaced
