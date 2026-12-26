"""
Tests for spacetar.quantum.
"""

import math

import pytest

import spacetar
from spacetar import SpacetarError, quantum
from spacetar.app.run import main
from spacetar.database import library

pytest.importorskip("rdkit")


def molecule(formula):
    """
    The molecule with a formula, whatever its status.
    """

    return spacetar.molecules(formula=formula, status="any")[0]


def rebuild(rows):
    """
    Turn a Z-matrix back into Cartesian coordinates.
    """

    points = []
    for _, refs, values in rows:
        match len(refs):
            case 0:
                points.append((0.0, 0.0, 0.0))
                continue
            case 1:
                points.append((0.0, 0.0, values[0]))
                continue
        a, b = points[refs[0] - 1], points[refs[1] - 1]
        r, theta = values[0], math.radians(values[1])
        # Without a third atom, any direction will do.
        c = points[refs[2] - 1] if len(refs) == 3 else (1.0, 0.0, 0.0)
        phi = math.radians(values[2]) if len(refs) == 3 else 0.0
        ab = [y - x for x, y in zip(a, b, strict=True)]
        bc = [y - x for x, y in zip(b, c, strict=True)]
        z = [x / math.hypot(*ab) for x in ab]
        along = quantum.dot(bc, z)
        x = [p - along * q for p, q in zip(bc, z, strict=True)]
        x = [p / math.hypot(*x) for p in x]
        y = quantum.cross(z, x)
        points.append(
            tuple(
                a[i]
                + r * math.cos(theta) * z[i]
                + r * math.sin(theta) * (math.cos(phi) * x[i] - math.sin(phi) * y[i])
                for i in range(3)
            )
        )
    return points


@pytest.mark.parametrize(
    "formula", ["H2O", "HC3N", "CH3CH2OH", "c-C3H2", "C6H6", "CO", "HC9N", "HOOH", "HD"]
)
def test_zmatrix(formula):
    """
    A Z-matrix describes the same molecule, not its mirror image, even if it is straight.
    """

    atoms = quantum.geometry(molecule(formula))
    rows = quantum.internal(atoms)
    points = rebuild(rows)
    real = [p for p, row in zip(points, rows, strict=True) if row.atom.symbol != "X"]
    for i, a in enumerate(atoms):
        for j, b in enumerate(atoms):
            assert math.dist(real[i], real[j]) == pytest.approx(
                math.dist(a.xyz, b.xyz), abs=1e-4
            )
    for a, b, c, d in zip(*(range(n, len(atoms)) for n in range(4)), strict=False):
        ours = quantum.dihedral(*(real[i] for i in (a, b, c, d)))
        theirs = quantum.dihedral(*(atoms[i].xyz for i in (a, b, c, d)))
        assert math.sin(math.radians(ours)) == pytest.approx(
            math.sin(math.radians(theirs)), abs=1e-3
        ) or not (5 < quantum.angle(*(atoms[i].xyz for i in (a, b, c))) < 175)


def test_bond():
    """
    A diatomic gets the bond length that its rotational constant implies.
    """

    for formula in ("CO", "[13C]O"):
        one, two = quantum.geometry(molecule(formula))
        assert math.dist(one.xyz, two.xyz) == pytest.approx(1.13, abs=0.005)


def test_programs():
    """
    Every program gets the charge, the multiplicity and the isotopes, in its own way.
    """

    ion = molecule("H13CO+")
    text = ion.input("gaussian")
    assert "#P B3LYP/cc-pVTZ Opt Freq" in text
    assert "\n1 1\nC(Iso=13)" in text and text.endswith("\n\n")
    text = ion.input("orca", method="HF", task="energy")
    assert (
        "! HF cc-pVTZ\n" in text and "* xyz 1 1\n" in text and "M = 13.003355" in text
    )
    assert "* int 1 1\n" in ion.input("orca", internals=True)
    text = ion.input("psi4", task="opt")
    assert "C@13.003355" in text and "optimize('B3LYP')\n" in text
    text = ion.input("gamess")
    assert text.count("$CONTRL") == 1 and "ICHARG=1 MULT=1" in text
    assert "AMASS(1)=13.003355" in text and "HSSEND" in text
    text = molecule("O2").input("gamess", task="freq", method="mp2")
    assert (
        "SCFTYP=UHF MPLVL=2" in text and "RUNTYP=HESSIAN" in text and "MULT=3" in text
    )
    assert "D(" not in molecule("HDO").input("gaussian")
    for program in quantum.PROGRAMS:
        text = molecule("HC5N").input(program, internals=True)
        assert text.isascii()
        assert max(map(len, text.splitlines())) <= 80


@pytest.mark.parametrize(
    ("formula", "program", "options", "match"),
    [
        ("H3+", "orca", {}, "NO SMILES"),
        ("H2O", "excel", {}, "NO PROGRAM"),
        ("H2O", "orca", {"task": "win"}, "NO TASK"),
        ("H2O", "orca", {"multiplicity": 2}, "CAN'T BE 2"),
        ("CaTiO3", "orca", {}, "NOT KNOWN"),
        ("H2O", "gamess", {"basis": "def2-SVP"}, "NO GAMESS NAME"),
        ("HDO", "gamess", {"internals": True}, "REORDER"),
    ],
)
def test_refused(formula, program, options, match):
    """
    What can't be done is refused, and says why.
    """

    with pytest.raises(SpacetarError, match=match):
        molecule(formula).input(program, **options)


def test_multiplicity():
    """
    Multiplicities fit the number of electrons, and say where they are from.
    """

    for m in library().molecules:
        assert (m.multiplicity is None) == (m.multiplicityfrom is None), m
        if m.multiplicity:
            assert (m.multiplicity - 1) % 2 == m.nelectrons % 2, m
        if m.parent:
            assert m.multiplicity == m.parent.multiplicity, m


def test_command(capsys, tmp_path):
    """
    The command prints a file, or saves it, but never over another.
    """

    def run(*args):
        """
        Run it, and give what it printed.
        """

        with pytest.raises(SystemExit) as err:
            main(["input", *args])
        out = capsys.readouterr()
        return err.value.code, out.out + out.err

    code, out = run("water", "--program", "psi4")
    assert code == 0 and "molecule {\n0 1\nO" in out
    path = tmp_path / "water.xyz"
    assert run("H2O", "--output", str(path))[0] == 0
    assert path.read_text(encoding="utf-8").startswith("3\nwater")
    code, out = run("H2O", "--output", str(path))
    assert code == 1 and "COULD NOT WRITE" in out
    assert "SHOULD BE ONE MOLECULE" in run("unobtainium")[1]


def test_shapes():
    """
    Salts don't overlap, and what is known to be bent isn't straight.
    """

    for name in ("KCN", "NH4Cl", "LiH", "HCS", "TiO2"):
        atoms = quantum.geometry(molecule(name))
        for i, a in enumerate(atoms):
            assert all(math.dist(a.xyz, b.xyz) > 0.9 for b in atoms[:i]), name
        assert len(atoms) == 2 or not quantum.straight([a.xyz for a in atoms]), name
