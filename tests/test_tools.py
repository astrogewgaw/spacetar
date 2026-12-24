"""
Tests for the scripts that gather the data, on small, made-up pages.
"""

import astrochymist
import citations
import pytest

PAPER = (
    '<A HREF="https://scixplorer.org/abs/1971ApJ...163L..47S"><B>Some title</B></A>'
    "<BR>L. E. Snyder and D. Buhl. ApJ 163:L47-L52 (1971)."
)


def page(species: str, year: str = "1971", where: str = "Orion<HR WIDTH=50%>1 line"):
    """
    A table with a single row, with the unclosed tags of the real thing.
    """

    return (
        "<TABLE><TR><TH>YEAR<TH>SPECIES<TH>CITATION<TH>SOURCE(S)/LINES</TR>"
        f"<TR><TH><FONT SIZE=4>{year}</FONT><TH><FONT SIZE=4>{species}"
        f"<TD><FONT SIZE=2>{PAPER}</FONT><TD><FONT SIZE=2 COLOR=cyan>{where}</FONT>"
        "</TR></TABLE>"
    )


def test_row():
    """
    A plain row gives its year, formula, name, source and paper.
    """

    [row] = astrochymist.read(page("H<SUB>2</SUB>O<BR><FONT SIZE=-1>water</FONT>"))
    assert (row.year, row.formula, row.name) == (1971, "H2O", "water")
    assert row.status == "confirmed"
    assert row.sources == ["Orion"]
    assert row.papers[0]["bibcode"] == "1971ApJ...163L..47S"
    assert row.papers[0]["authors"] == ["Snyder, L. E.", "Buhl, D."]


@pytest.mark.parametrize(
    ("species", "status"),
    [
        ("<I>C<SUB>10</SUB>H</I>", "tentative"),
        ("<FONT COLOR=ORANGE>LiH</FONT>", "disputed"),
        (
            "PH<SUB>3</SUB><BR><FONT SIZE=-1>phosphine<BR><FONT COLOR=RED>"
            "<B>non-detection</B></FONT></FONT>",
            "undetected",
        ),
    ],
)
def test_status(species, status):
    """
    Italics, orange text and labels all say how sure a detection is.
    """

    [row] = astrochymist.read(page(species))
    assert row.status == status


def test_undetected():
    """
    A row whose lines were not detected isn't a detection.
    """

    where = "Various Sources<HR WIDTH=50%>NO stretch<BR>(not detected)"
    [row] = astrochymist.read(page("NO", where=where))
    assert row.status == "undetected"


def test_withdrawn():
    """
    A molecule moved to the page of non-detections is a withdrawn one.
    """

    [row] = astrochymist.read(
        "<TR><TH>2003</TD><TH>NH<SUB>2</SUB>CH<SUB>2</SUB>COOH"
        '<TH COLSPAN=2>Moved to <A HREF="./astrochymist_nondetections.html">here</A>'
    )
    assert (row.formula, row.status) == ("NH2CH2COOH", "withdrawn")


def test_stacked():
    """
    A charge written right above a number of atoms is read as both.
    """

    stacked = 'N<SPAN CLASS="supsub">+<BR/>2</SPAN><BR><FONT SIZE=-1>an ion</FONT>'
    [row] = astrochymist.read(page(stacked))
    assert (row.formula, row.name) == ("N2+", "an ion")


def test_keys():
    """
    However a paper is cited, it has the same key.
    """

    census = citations.fromcensus("Snyder & Buhl 1971 ApJ 163, L47")
    chymist = citations.fromchymist("L. E. Snyder and D. Buhl. ApJ 163:L47-L52 (1971).")
    assert census is not None
    assert chymist is not None
    expected = (1971, "163", "l47")
    assert citations.key(census) == expected
    assert citations.key(chymist) == expected
    assert citations.frombibcode("1971ApJ...163L..47S") == expected


def test_teams():
    """
    A team is not an author.
    """

    paper = citations.fromchymist(
        "M. Rubin, L. Testi, and the ROSINA team. MNRAS 492:1180 (2020)."
    )
    assert paper is not None
    assert paper["authors"] == ["Rubin, M.", "Testi, L."]
    assert paper["journal"] == "MNRAS"
