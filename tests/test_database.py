"""
Tests for spacetar.database, and for the data itself.
"""

import json
import shutil
from collections import Counter

import pytest
from sqlmodel import Session, select

from spacetar.chimie import composition, isotopes, pretty
from spacetar.database import DATA, DATABASE, FILES, build, engine, library, read
from spacetar.display import full
from spacetar.errors import DataError
from spacetar.models import Detection, Environment, Molecule, Status


def everything(db):
    """
    Everything in a library, as plain data to compare.
    """

    return [[full(x) for x in records] for records in db[:4]]


@pytest.fixture
def copy(tmp_path):
    """
    A copy of the JSON files, to tamper with.
    """

    for name in FILES:
        shutil.copy(DATA / f"{name}.json", tmp_path)
    return tmp_path


def test_current(tmp_path):
    """
    The database that ships is what the JSON files give. If not, run `just db`.
    """

    build(tmp_path / "fresh.db")
    assert everything(read(tmp_path / "fresh.db")) == everything(read(DATABASE))


def test_unique():
    """
    No two molecules share a label, or both a name and a formula.
    """

    molecules = library().molecules
    assert len({m.label for m in molecules}) == len(molecules)
    assert len({(m.name, m.formula) for m in molecules}) == len(molecules)


def test_detected():
    """
    Every molecule has a detection, and every detection a molecule.
    """

    for molecule in library().molecules:
        assert molecule.detections
        assert all(d.molecule is molecule for d in molecule.detections)


def test_properties():
    """
    Everything that is worked out from a formula can be, for every molecule.
    """

    for m in library().molecules:
        assert m.mass > 0 and m.natoms > 0 and m.nelectrons >= 0
        assert m.neutral + m.cation + m.anion == 1
        assert m.kinds
        assert m.kappa is None or -1.0001 <= m.kappa <= 1.0001, m


def test_used():
    """
    There are no sources, telescopes or papers that nothing refers to.
    """

    db = library()
    assert not [s for s in db.sources if not s.detections]
    assert not [t for t in db.telescopes if not t.detections]
    assert not [r for r in db.references if not (r.detections or r.labmolecules)]


def test_unknown(copy):
    """
    A link to something that doesn't exist is refused.
    """

    molecules = json.loads((copy / "molecules.json").read_text(encoding="utf-8"))
    molecules[0]["detections"][0]["telescopes"] = ["Hubble 2"]
    (copy / "molecules.json").write_text(json.dumps(molecules))
    with pytest.raises(DataError, match="Hubble 2"):
        build(copy / "bad.db", copy)


def test_misspelt(copy):
    """
    So is a field that doesn't exist, and a value that isn't one of the choices.
    """

    good = json.loads((copy / "molecules.json").read_text(encoding="utf-8"))
    (copy / "molecules.json").write_text(json.dumps([good[0] | {"nmae": "x"}]))
    with pytest.raises(DataError, match="nmae"):
        build(copy / "bad.db", copy)
    good[0]["detections"][0]["environment"] = "narnia"
    (copy / "molecules.json").write_text(json.dumps(good))
    with pytest.raises(ValueError, match="narnia"):
        build(copy / "bad.db", copy)


def test_sql():
    """
    The database can be queried with SQLModel too, but not written to.
    """

    with Session(engine()) as session:
        query = (
            select(Molecule)
            .join(Detection)
            .where(Detection.environment == Environment.EXO)
            .where(Detection.status == Status.CONFIRMED)
            .distinct()
        )
        assert "water" in {m.name for m in session.exec(query)}
        session.add(Molecule(label="x", name="x", formula="X"))
        with pytest.raises(Exception, match="readonly"):
            session.commit()


def test_smiles():
    """
    Every SMILES can be read, and has the atoms, the charge and the parity of electrons
    that its molecule's formula does.
    """

    chem = pytest.importorskip("rdkit.Chem")
    drawn = [m for m in library().molecules if m.smiles]
    assert len(drawn) > 350
    for m in drawn:
        mol = chem.MolFromSmiles(m.smiles)
        assert mol is not None, m.label
        atoms = Counter()
        for atom in chem.AddHs(mol).GetAtoms():
            heavy = atom.GetSymbol() == "H" and atom.GetIsotope() == 2
            atoms["D" if heavy else atom.GetSymbol()] += 1
        assert dict(atoms) == dict(composition(m.formula)), m.label
        assert chem.GetFormalCharge(mol) == m.charge, m.label
        unpaired = sum(a.GetNumRadicalElectrons() for a in mol.GetAtoms())
        metals = {"Ti", "V", "Cr", "Fe"}  # RDKit doesn't count electrons for these.
        if not metals & set(atoms):
            assert unpaired % 2 == m.radical, m.label


def test_spectra():
    """
    Links to catalogues are unique, and go where they should.
    """

    entries = [s for m in library().molecules for s in m.spectra]
    assert {s.catalog for s in entries} == {"CDMS", "JPL", "HITRAN"}
    assert len({(s.catalog, s.tag) for s in entries}) == len(entries)
    assert all(s.url.startswith("https://") for s in entries)
    methanol = next(m for m in library().molecules if m.formula == "CH3OH")
    assert ("CDMS", "032504") in {(s.catalog, s.tag) for s in methanol.spectra}


def test_isotopologues():
    """
    Isotopologues have a parent with the same elements, and a formula that survives being
    made pretty.
    """

    found = [m for m in library().molecules if m.parent]
    assert found
    for m in found:
        assert m in m.parent.isotopologues
        assert m.parent.parent is None
        assert m.natoms == m.parent.natoms and m.nelectrons == m.parent.nelectrons
        assert isotopes(pretty(m.formula)) == isotopes(m.formula)
        assert isotopes(m.formula) != isotopes(m.parent.formula)


@pytest.mark.parametrize("parent", ["H2O", "[13C]O"])
def test_adopted(copy, parent):
    """
    A molecule can't be an isotopologue of something else, or of an isotopologue.
    """

    molecules = json.loads((copy / "molecules.json").read_text(encoding="utf-8"))
    next(m for m in molecules if m["label"] == "C[18O]")["parent"] = parent
    (copy / "molecules.json").write_text(json.dumps(molecules))
    with pytest.raises(DataError, match="NOT AN ISOTOPOLOGUE"):
        build(copy / "bad.db", copy)


def test_constants():
    """
    Rotational constants are in order, and no two molecules share all of theirs.
    """

    known = [m for m in library().molecules if m.A and m.B and m.C]
    assert all(m.A >= m.B >= m.C for m in known)
    assert len({(m.A, m.B, m.C) for m in known}) == len(known)
    # Three atoms are always in a plane, so 1/C = 1/A + 1/B, but for vibrations.
    for m in known:
        if m.natoms == 3:
            assert pytest.approx(1 / (1 / m.A + 1 / m.B), rel=0.1) == m.C, m


def test_duplicates():
    """
    A paper is only there once, however it is cited.
    """

    for fields in (["doi"], ["bibcode"], ["year", "volume", "page"]):
        keys = [[getattr(r, f) for f in fields] for r in library().references]
        found = Counter(str(key).lower() for key in keys if all(key))
        assert [key for key, times in found.items() if times > 1] == []


def test_repeatable(tmp_path):
    """
    The same data gives the same file, so that git only sees real changes.
    """

    build(tmp_path / "one.db")
    build(tmp_path / "two.db")
    assert (tmp_path / "one.db").read_bytes() == (tmp_path / "two.db").read_bytes()
