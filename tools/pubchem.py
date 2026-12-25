"""
Looking molecules up in PubChem, for their SMILES.
"""

import json
import re
from urllib.parse import quote

from fetch import fetch

from spacetar import chimie
from spacetar.errors import ParseError

URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound"
WANTED = "MolecularFormula,Charge,SMILES,Title"


def lookup(kind: str, value: str) -> list[dict]:
    """
    The compounds with some name, or with some "cid".
    """

    where = f"{URL}/{kind}/{quote(value, safe='')}/property/{WANTED}/JSON"
    file = re.sub(r"\W", lambda m: f"_{ord(m[0]):x}", value)
    page = fetch(where, f"pubchem/{kind}/{file}.json", missing=True)
    return json.loads(page)["PropertyTable"]["Properties"] if page else []


def fits(formula: str, compound: dict) -> bool:
    """
    Does a compound have the atoms and the charge of a formula?
    """

    bare = re.sub(r"[+-]\d*$", "", compound["MolecularFormula"])
    try:
        same = chimie.composition(bare) == chimie.composition(formula)
    except ParseError:
        return False
    return same and compound["Charge"] == chimie.charge(formula)


def find(molecule: dict) -> dict | None:
    """
    The compound for a molecule, if there is one that fits. Astrochymist's links go
    first, and then the name.
    """

    found = []
    if molecule.get("pubchem"):
        found += lookup("cid", str(molecule["pubchem"]))
    if molecule["name"] != molecule["formula"]:
        found += lookup("name", molecule["name"])
    return next((c for c in found if fits(molecule["formula"], c)), None)
