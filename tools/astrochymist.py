"""
Reading Astrochymist's tables of molecules, which are kept by D. E. Woon at
https://www.astrochymist.org.

This began as the `astrochymist` script in https://github.com/astrogewgaw/cherdak. The
tables are written by hand, and tags are often closed early, late or not at all. So the
pages are cut at the tags that open rows and cells, and only the pieces are parsed.
"""

import html
import re
from dataclasses import dataclass, field
from urllib.parse import unquote

import citations
from bs4 import BeautifulSoup

from spacetar import chimie

COLOURS = {"cyan": "radio", "pink": "IR", "yellow": "optical", "&00dd00;": "Mass spec."}


@dataclass
class Row:
    """
    A row of a table: one species, first detected in some year.
    """

    year: int
    formula: str
    name: str | None
    status: str
    papers: list[dict] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    bands: list[str] = field(default_factory=list)
    pubchem: int | None = None
    unread: list[str] = field(default_factory=list)


# Accents that are misspelt in the pages.
MISSPELT = {
    "&uacyte;": "ú",
    "&Aaacute;": "Á",
    "&AAcute;": "Á",
    "&uumllnken": "ünken",
}


def text(markup: str) -> str:
    """
    The text of a piece of HTML, on one line.
    """

    for wrong, right in MISSPELT.items():
        markup = markup.replace(wrong, right)
    # Not lxml, which doesn't read these the same way on every system.
    soup = BeautifulSoup(markup, "html.parser")
    return " ".join(soup.get_text().split()).replace("–", "-").strip()


def formula(markup: str) -> str:
    """
    A formula, from its HTML. Charges go last, as in N2+, however they were written.
    """

    charge = ""

    def raised(match: re.Match) -> str:
        """
        Keep mass numbers where they are, but put charges aside.
        """

        nonlocal charge
        inside = text(match[1]).replace("−", "-").replace("\u2011", "-")
        found = re.fullmatch(r"(\d*)([+-]+)(\d*)", inside)
        if found:
            size = found[1] or found[3] or (len(found[2]) if found[2][1:] else "")
            charge = f"{found[2][0]}{size}"
            return ""
        return inside.translate(chimie.SUPS)

    markup = re.sub(r"(?is)<sup>(.*?)</sup>", raised, markup)
    return re.sub(r"\s+", "", text(markup)) + charge


def species(cell: str) -> tuple[str, str | None, str]:
    """
    The formula, the name and the status in a cell.
    """

    # A superscript right above a subscript, with a line break between the two.
    cell = re.sub(
        r"(?is)<span class=\"?supsub\"?>(.*?)<br\s*/?>(.*?)</span>",
        r"<sup>\1</sup><sub>\2</sub>",
        cell,
    )
    first, *rest = re.split(r"(?i)<br\s*/?>", cell, maxsplit=1)
    # Now and then, the name comes in small print without a line break before it.
    pieces = re.split(r"(?i)(?=<font size=-1)", first, maxsplit=1)
    first, rest = pieces[0], "".join([*pieces[1:], *rest])
    small = re.search(r"(?is)<font size=\"?-1\"?[^>]*>(.*?)(?:</font>|<br|$)", rest)
    name = text(small[1]) if small else None
    if re.search(r"(?i)<b>\s*non-detection", rest):
        status = "undetected"
    elif re.search(r"(?i)color=\"?orange", first):
        status = "disputed"
    # A prefix, like the "l" of "l-C3H", is always in italics, and always in lowercase.
    elif re.search(r"(?is)<i>.*[A-Z]", re.sub(r"<[iI]>[a-z-]+</[iI]>", "", first)):
        status = "tentative"
    else:
        status = "confirmed"
    return formula(first), name or None, status


def papers(cell: str) -> tuple[list[dict], list[str]]:
    """
    The papers in a cell, and the text of any that could not be read.
    """

    found, unread = [], []
    pattern = re.compile(
        r"(?is)(?:<a\s+href=\"([^\"]*)\"[^>]*>\s*)?<b>(.*?)</b>"
        r"(.*?)(?=(?:<a\s+href=\"[^\"]*\"[^>]*>\s*)?<b>|$)"
    )
    for url, title, after in pattern.findall(cell):
        paper = citations.fromchymist(text(after))
        url = html.unescape(unquote(url or ""))
        bibcode = re.search(r"abs/([^/?#]{19})", url)
        doi = re.search(r"doi\.org/(10\..+)$", url)
        if paper is None:
            unread.append(text(title + " | " + after))
            continue
        paper["title"] = text(title)
        if bibcode:
            paper["bibcode"] = bibcode[1]
        if doi:
            paper["doi"] = doi[1]
        found.append(paper)
    return found, unread


def band(colour: str, lines: str) -> str | None:
    """
    A wavelength band, from the colour some lines are written in and, if they have them,
    their frequencies or wavelengths.
    """

    kind = COLOURS.get(colour.lower())
    if kind == "radio":
        found = re.search(r"([\d,.]*\d)[\d,. &;+/-]*\s*([MGT])Hz", lines)
        if not found:
            return None
        scale = {"M": 1e-3, "G": 1.0, "T": 1e3}[found[2]]
        frequency = float(found[1].replace(",", "").strip(".")) * scale
        return "cm" if frequency < 30 else "mm" if frequency < 300 else "sub-mm"
    if kind == "optical":
        found = re.search(r"(\d{3,5}(?:\.\d+)?)[\d,. &;-]*\s*(Å|nm)", lines)
        if not found:
            return None
        return (
            "UV" if float(found[1]) * (10 if found[2] == "nm" else 1) < 3000 else "Vis"
        )
    return kind


def places(cell: str) -> tuple[list[str], list[str]]:
    """
    The sources in a cell, and the wavelength bands.
    """

    sources, bands = [], []
    colour = "cyan"
    # Each block is a list of sources, a short line, and what was seen in them.
    for part in re.split(r"(?i)(?=<font)", cell):
        new = re.search(r"(?i)^<font[^>]*color=\"?([^\s>\"]+)", part)
        colour = new[1] if new else colour
        # The long lines (80%) set blocks apart; the short ones come after the sources.
        for block in re.split(r"(?i)<hr width=\"?(?:80|100)%?\"?[^>]*>(?=.*<hr)", part):
            head, *lines = re.split(r"(?i)<hr[^>]*>", block, maxsplit=1)
            if not lines:
                continue
            sources += splitsources(text(head))
            seen = band(colour, text(lines[0]))
            if seen:
                bands.append(seen)
    return list(dict.fromkeys(sources)), list(dict.fromkeys(bands))


def splitsources(line: str) -> list[str]:
    """
    The names in a list of sources, without vague ones like "4 other sources".
    """

    vague = re.compile(
        r"(?i)\b(sources?|others?|various|several|etc|many|clouds?|stars?|regions?|"
        r"objects?|comets|cores?|transitions?|bands?|lines?|surveys?)\b|\?\?|^\W*$"
    )
    parts = re.split(r"\s*[,;]\s*(?:and\s+)?|\s+and\s+|\s+&\s+", line)
    return [p.strip(" .") for p in parts if p and not vague.search(p) and len(p) < 40]


def read(page: str) -> list[Row]:
    """
    Every species in one of Astrochymist's tables.
    """

    page = re.sub(r"(?s)<!--.*?-->", "", page)
    rows = []
    for chunk in re.split(r"(?i)<tr\b[^>]*>", page)[1:]:
        cells = re.split(r"(?i)<t[hd]\b[^>]*>", re.split(r"(?i)</?table", chunk)[0])[1:]
        year = re.match(r"\D*?((?:18|19|20)\d\d)\b", text(cells[0])) if cells else None
        if len(cells) == 3 and year and "astrochymist_nondetections" in cells[2]:
            what, name, _ = species(cells[1])
            rows.append(Row(int(year[1]), what, name, "withdrawn"))
            continue
        if len(cells) != 4 or year is None:
            continue
        what, name, status = species(cells[1])
        cited, unread = papers(cells[2])
        remarks = " ".join(unread).casefold()
        if (
            re.search(r"(?:disputed|questioned):", remarks)
            and "confirmed:" not in remarks
        ):
            status = "disputed"
        if "(not detected)" in cells[3]:
            status = "undetected"
        sources, bands = places(cells[3])
        pubchem = re.search(r"pubchem[^\"]*/compound/(\d+)", cells[1])
        rows.append(
            Row(
                year=int(year[1]),
                formula=what,
                name=name,
                status=status,
                papers=cited,
                sources=sources,
                bands=bands,
                pubchem=int(pubchem[1]) if pubchem else None,
                unread=unread,
            )
        )
    return rows
