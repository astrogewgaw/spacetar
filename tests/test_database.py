"""Tests for spacetar.database, and for the data itself."""

import json
import shutil

import pytest
from sqlmodel import Session, select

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

    molecules = json.loads((copy / "molecules.json").read_text())
    molecules[0]["detections"][0]["telescopes"] = ["Hubble 2"]
    (copy / "molecules.json").write_text(json.dumps(molecules))
    with pytest.raises(DataError, match="Hubble 2"):
        build(copy / "bad.db", copy)


def test_misspelt(copy):
    """
    So is a field that doesn't exist, and a value that isn't one of the choices.
    """

    good = json.loads((copy / "molecules.json").read_text())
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
