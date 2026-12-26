"""
Tests for the scripts that look for new data, on small, made-up pages.
"""

import json

import astrochymist
import check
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
        ("<I>FeS</I>", "tentative"),
        ("<I>l</I>-C<SUB>3</SUB>H", "confirmed"),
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

    chymist = citations.fromchymist("L. E. Snyder and D. Buhl. ApJ 163:L47-L52 (1971).")
    assert chymist is not None
    expected = (1971, "163", "l47")
    assert citations.key(chymist) == expected
    assert citations.frombibcode("1971ApJ...163L..47S") == expected
    assert citations.cite(chymist) == "Snyder & Buhl 1971 ApJ 163, L47"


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


@pytest.fixture
def upstream(monkeypatch, tmp_path):
    """
    A single upstream page, which can be changed, and nothing seen yet.
    """

    pages = {"url": page("OH")}
    monkeypatch.setattr(check, "SEEN", tmp_path / "seen.json")
    monkeypatch.setattr(check, "UPSTREAM", {"ISM": ("url", check.chymist)})
    monkeypatch.setattr(check, "fetch", pages.__getitem__)
    return pages


def test_check(upstream, capsys):
    """
    Only what is new is shown, until it is marked as seen.
    """

    for _ in range(2):  # Looking isn't enough to be marked as seen.
        assert check.main() == 0
        assert (
            "+ OH (no name), 1971, confirmed, Orion: Snyder" in capsys.readouterr().out
        )
    check.main(remember=True)
    capsys.readouterr()
    check.main()
    assert "no changes" in capsys.readouterr().out
    upstream["url"] = page("<I>OH</I>")
    check.main()
    out = capsys.readouterr().out
    assert "- OH (no name), 1971, confirmed" in out
    assert "+ OH (no name), 1971, tentative" in out


def test_broken(upstream, capsys):
    """
    A page that can't be read isn't one where everything is gone.
    """

    check.main(remember=True)
    before = check.SEEN.read_text(encoding="utf-8")
    upstream["url"] = "<html>Down for maintenance</html>"
    assert check.main(remember=True) == 1
    assert "could not be read" in capsys.readouterr().out
    assert check.SEEN.read_text(encoding="utf-8") == before


def test_astromol():
    """
    Molecules and detections in astromol become lines.
    """

    molecule = {"label": "mol:CrH", "name": "chromium hydride"}
    molecule |= {"rotcon": {"A": None, "B": 183825, "C": None}, "dipole": None}
    [line] = check.astromol.molecules(json.dumps([molecule]))
    assert line == "CrH (chromium hydride): B = 183825"
    detection = {"molecule": "mol:CrH", "type": "exo", "year": 2023}
    detection |= {"sources": ["WASP31b"], "refs": {"observation": ["Flagg:2023:L19"]}}
    [line] = check.astromol.detections(json.dumps([detection]))
    assert line == "CrH, exo, 2023, secure, WASP31b: Flagg:2023:L19"
