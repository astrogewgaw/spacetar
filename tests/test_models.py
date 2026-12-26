"""
Tests for spacetar.models: what records can do, besides holding data.
"""

import sys

import pytest

import spacetar
from spacetar import SpacetarError
from spacetar.database import library


def test_coordinates():
    """
    Every position is one that Astropy understands, and those without one have none.
    """

    pytest.importorskip("astropy")
    for source in library().sources:
        assert (source.coordinates is None) == (source.ra is None), source
    [found] = spacetar.sources("TMC-1")
    assert found.coordinates.ra.deg == pytest.approx(70.44, abs=0.01)
    assert found.coordinates.dec.deg == pytest.approx(25.69, abs=0.01)


def test_noastropy(monkeypatch):
    """
    Without Astropy, the error says what to install.
    """

    monkeypatch.setitem(sys.modules, "astropy.coordinates", None)
    with pytest.raises(SpacetarError, match=r"spacetar\[astro\]"):
        _ = spacetar.sources("TMC-1")[0].coordinates
