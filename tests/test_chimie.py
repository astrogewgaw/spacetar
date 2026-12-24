"""Tests for spacetar.chimie."""

import pytest

from spacetar import chimie
from spacetar.errors import ParseError


@pytest.mark.parametrize(
    ("formula", "atoms", "charge"),
    [
        ("H2O", {"H": 2, "O": 1}, 0),
        ("(CH3)2CO", {"C": 3, "H": 6, "O": 1}, 0),
        ("CH3CH2OH", {"C": 2, "H": 6, "O": 1}, 0),
        ("c-C3H2", {"C": 3, "H": 2}, 0),
        ("HCO+", {"H": 1, "C": 1, "O": 1}, 1),
        ("C6H-", {"C": 6, "H": 1}, -1),
        ("CO+2", {"C": 1, "O": 1}, 2),
        ("NH3D+", {"N": 1, "H": 3, "D": 1}, 1),
        ("AlCl", {"Al": 1, "Cl": 1}, 0),
        ("C₂H₅OH", {"C": 2, "H": 6, "O": 1}, 0),
    ],
)
def test_parse(formula, atoms, charge):
    """
    Formulas give the right atoms and charge.
    """

    assert chimie.composition(formula) == atoms
    assert chimie.charge(formula) == charge


@pytest.mark.parametrize("formula", ["", "hello", "CXx", "C++", "(CH3"])
def test_nonsense(formula):
    """
    Nonsense is refused, not half-parsed.
    """

    with pytest.raises(ParseError):
        chimie.composition(formula)


def test_mass():
    """
    Masses add up, and a cation is one electron lighter.
    """

    assert chimie.mass("H2O") == pytest.approx(18.015)
    assert chimie.mass("HCO") - chimie.mass("HCO+") == pytest.approx(5.489e-4)
    assert chimie.mass("HDO") - chimie.mass("H2O") == pytest.approx(1.006)


def test_electrons():
    """
    Electrons are counted, with the charge taken into account.
    """

    assert chimie.electrons("CN") == 13
    assert chimie.electrons("CN-") == 14


def test_pretty():
    """
    Formulas get subscripts and superscripts, and can be made plain again.
    """

    assert chimie.pretty("c-C3H2") == "c-C₃H₂"
    assert chimie.pretty("H3O+") == "H₃O⁺"
    assert chimie.pretty("13CO") == "¹³CO"
    assert chimie.pretty("not a formula") == "not a formula"
    assert chimie.plain("H₃O⁺") == "H3O+"
