"""
Tests for spacetar.search.
"""

import pytest

import spacetar
from spacetar import Results, SpacetarError
from spacetar.search import find


def names(found):
    """
    The names of what was found.
    """

    return [x.name for x in found]


def test_name():
    """
    Names match whole, whatever their case, or in part with `like`.
    """

    assert names(spacetar.molecules("Ethanol")) == ["ethanol"]
    assert spacetar.molecules("ethan") == []
    assert "ethanol" in names(spacetar.molecules("ethan", like=True))


def test_formula():
    """
    Formulas match with subscripts, by label, and failing that by their atoms.
    """

    assert names(spacetar.molecules(formula="H₂O")) == ["water"]
    assert [m.label for m in spacetar.molecules(formula="c-C3H")] == ["c-C3H"]
    assert "ethanol" in names(spacetar.molecules(formula="C2H5OH"))


def test_everything():
    """
    Without arguments, everything that is confirmed is found, oldest first.
    """

    found = spacetar.molecules()
    years = [m.year for m in found if m.year]
    assert years == sorted(years)
    assert all(m.confirmed for m in found)


def test_year():
    """
    Years match alone or as a range.
    """

    assert "carbon monophosphide" in names(spacetar.molecules(year=1990))
    found = spacetar.molecules(year=[2000, 1990])
    assert found and all(1990 <= m.year <= 2000 for m in found)
    assert "glycolaldehyde" in names(found)


def test_detections():
    """
    What is asked about detections must be true of a single one.
    """

    assert "carbon monoxide" in names(spacetar.molecules(source="Orion"))
    assert "carbon monoxide" in names(spacetar.molecules(source="M82"))
    exgal = spacetar.molecules(source="M82", environment="exgal")
    assert "carbon monoxide" in names(exgal)
    # M82 is a galaxy, so nothing is found there in ices.
    assert spacetar.molecules(source="M82", environment="ice") == []


def test_telescope():
    """
    Telescopes match by name or nickname.
    """

    full = spacetar.molecules(telescope="NRAO 36-ft Telescope")
    assert full and full == spacetar.molecules(telescope="NRAO 36-ft")


def test_wavelength():
    """
    Bands match whole, so that mm isn't sub-mm.
    """

    found = spacetar.molecules(wavelength="mm", like=True)
    assert found
    assert all("mm" in names(m.wavelengths) for m in found)


@pytest.mark.parametrize("environment", ["ice", "ppd", "exgal", "exo"])
def test_environment(environment):
    """
    Environments agree with the properties of the same name.
    """

    found = spacetar.molecules(environment=environment)
    assert found
    assert all(getattr(m, environment) for m in found)


def test_tentative():
    """
    Tentative detections only show up when asked for.
    """

    sure = spacetar.molecules(environment="exgal")
    tentative = spacetar.molecules(environment="exgal", status="tentative")
    assert "HC5N" in [m.label for m in tentative]
    assert "HC5N" not in [m.label for m in sure]


def test_kinds():
    """
    Molecules can be told apart by what kind they are.
    """

    assert spacetar.molecules(anion=True)[0].charge == -1
    assert "carbon monoxide" not in names(spacetar.molecules(neutral=False))
    assert "buckminsterfullerene" in names(spacetar.molecules(fullerene=True))
    found = spacetar.molecules(radical=True, cyclic=True)
    assert found and all(m.radical and m.cyclic for m in found)


def test_choices():
    """
    A mistyped choice is an error, not an empty result.
    """

    with pytest.raises(SpacetarError, match="exgal"):
        spacetar.molecules(environment="exgalactic")
    with pytest.raises(SpacetarError):
        spacetar.molecules(status="maybe")


def test_sources():
    """
    Sources come with the most molecules first.
    """

    counts = [s.detects for s in spacetar.sources()]
    assert counts == sorted(counts, reverse=True)
    sgr = spacetar.sources("sgr b2")[0]
    assert (sgr.ra, sgr.dec) == ("17:47:20.4", "-28:23:07")
    assert sgr.detects == len(sgr.molecules) >= 68
    assert all(s.environment == "exgal" for s in spacetar.sources(environment="exgal"))


def test_telescopes():
    """
    Telescopes can be searched by size, age and band.
    """

    assert "Green Bank Telescope" in names(spacetar.telescopes(diameter=100))
    assert "Green Bank Telescope" in names(spacetar.telescopes("GBT 100-m"))
    assert "Hubble Space Telescope" in names(
        spacetar.telescopes(built=[1990, 2014], wavelength="UV")
    )
    closed = spacetar.telescopes(decommissioned=[1970, 1990])
    assert closed and all(1970 <= t.decommissioned <= 1990 for t in closed)


def test_references():
    """
    Papers can be found by author and molecule, and molecules by author.
    """

    assert spacetar.references(author="McGuire", like=True)
    assert spacetar.references(molecule="ethanol")
    assert spacetar.molecules(author="McGuire", like=True)


def test_results():
    """
    Results can be narrowed down, and stay results.
    """

    found = spacetar.telescopes()
    assert found.most("detects")[0] is found[0]
    smallest = min(t.diameter for t in found if t.diameter)
    assert found.least("diameter")[0].diameter == smallest
    assert isinstance(found[:3], Results) and len(found[:3]) == 3
    assert found.orderby("decommissioned")[-1].decommissioned is None
    assert Results().most("year") == []
    with pytest.raises(SpacetarError):
        found.between("built", [1, 2, 3])


def test_isotopologues():
    """
    Isotopologues belong to their molecule, unless they are asked for.
    """

    assert not [m for m in spacetar.molecules() if m.parent]
    assert not [m for m in spacetar.molecules("carbon", like=True) if m.parent]
    assert [m for m in spacetar.molecules(isotopologues=True) if m.parent]
    assert [m.label for m in spacetar.molecules(formula="CO")] == ["CO"]
    for formula in ("13CO", "¹³CO", "[13C]O"):
        [found] = spacetar.molecules(formula=formula)
        assert found.parent.label == "CO"
        assert find(formula)["Molecules"][0] is found
    [methanol] = spacetar.molecules("methanol")
    assert any(d.molecule is not methanol for d in methanol.within("ppd", None))
    assert not [m for m in find("")["Molecules"] if m.parent]
