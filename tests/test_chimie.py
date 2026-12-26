"""
Tests for spacetar.chimie.
"""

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


def test_isotopes():
    """
    Isotopes can be written in several ways, count as their element, and have masses of
    their own.
    """

    for formula in ("[13C]O", "¹³CO", "13CO"):
        assert chimie.isotopes(formula) == {"13C": 1, "O": 1}
        assert chimie.composition(formula) == {"C": 1, "O": 1}
        assert chimie.mass(formula) == pytest.approx(28.998, abs=1e-3)
        assert chimie.pretty(formula) == "¹³CO"
        assert chimie.plain(formula) == "13CO"
    assert chimie.isotopes("H₂¹⁸O⁺") == {"H": 2, "18O": 1}
    assert chimie.charge("H₂¹⁸O⁺") == 1
    assert chimie.pretty("H2[18O]+") == "H₂¹⁸O⁺"
    assert chimie.electrons("C[18O]") == chimie.electrons("CO")
    assert chimie.mass("HDO") == pytest.approx(19.017, abs=1e-3)
    with pytest.raises(ParseError, match="99C"):
        chimie.mass("[99C]O")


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
