"""
Reading Astrochymist's tables of molecules, which are kept by D. E. Woon at
https://www.astrochymist.org.

This began as the `astrochymist` script in https://github.com/astrogewgaw/cherdak. The
tables are written by hand, and tags are often closed early, late or not at all. So the
pages are cut at the tags that open rows and cells, and only the pieces are parsed.
"""

import re
from dataclasses import dataclass, field

from bs4 import BeautifulSoup

from spacetar import chimie

# How papers are cited: "L. E. Snyder and D. Buhl, ApJ 163:L47-L52 (1971)".
CITATION = re.compile(
    r"^(?P<head>.*?)[\s:]*\b(?P<volume>\d+)\s*(?:\([\d-]+\))?\s*[:;,]\s*"
    r"(?P<page>[A-Za-z]*\d+\w*)[^()]*\((?P<year>\d{4})\)"
)

INITIALS = re.compile(r"^(?:[^\W\d_a-z]\w?h?\s?\.[\s-]*|[A-Z]\s(?=[A-Z]\w))+")

JOURNALS = (
    r"ApJL?(?: Lett| Supp?l?)?|ApJS|A&A(?: Rev)?|A&AS|AJ|MNRASL?|Nature(?: \w+){0,2}|"
    r"Science(?: Adv\w*)?|PASJ|PASP|Icarus|Astron Nachr|ESC|ACS \w+(?: \w+){0,3}|PNAS|"
    r"J Phys Chem A|JCP|PRL|[A-Z]\w+(?: [A-Z&]\w*){1,5}"
)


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


def surname(author: str) -> str:
    """
    "J. M. van der Hulst" gives "van der Hulst".
    """

    words = INITIALS.sub("", author).split()
    return " ".join(words) or author


def lastfirst(author: str) -> str:
    """
    "L. E. Snyder" gives "Snyder, L. E.", as BibTeX likes it.
    """

    last = surname(author)
    first = author[: len(author) - len(last)].strip() if author.endswith(last) else ""
    return f"{last}, {first}" if first else last


def cite(record: dict) -> str:
    """
    Write a citation in the census's style.
    """

    names = [a.split(",")[0] for a in record.get("authors", [])]
    match names:
        case []:
            who = "Unknown"
        case [one]:
            who = one
        case [one, two]:
            who = f"{one} & {two}"
        case [one, *_]:
            who = f"{one} et al."
    where = f"{record.get('journal', '')} {record.get('volume', '')}".strip()
    return f"{who} {record['year']} {where}, {record.get('page', '?')}"


def citation(text: str) -> dict | None:
    """
    Take a citation apart, authors and all.
    """

    # Teams aren't people.
    text = re.sub(r",?\s*(?:&|\band)\s+the \w+ team", "", text)
    match = CITATION.match(text)
    if match is None:
        return None
    parts = [
        p.strip() for p in re.split(r"\s*,\s*(?:and\s+)?|\s+and\s+", match["head"])
    ]
    parts = [p for p in parts if p]
    people = [i for i, part in enumerate(parts) if INITIALS.match(part)]
    if not people:
        return None
    # Everyone up to the last name with initials is an author. The journal comes after,
    # but the comma before it may be missing.
    names, rest = parts[: people[-1] + 1], parts[people[-1] + 1 :]
    if not rest:
        split = re.match(r"^(.*?\w\w.*?)\.?\s+(" + JOURNALS + r")$", names[-1])
        if split is None:
            return None
        names[-1], journal = split.groups()
    else:
        journal = re.sub(r"^(?:\d+ co-authors|.*\bteam)\.?\s*", "", " ".join(rest))
    authors = [
        lastfirst(name.rstrip("."))
        for name in names
        if not re.fullmatch(r"Jr\.?|I{2,3}|\d+ co-authors", name)
    ]
    return {
        "authors": authors,
        "year": int(match["year"]),
        "journal": journal.strip(" .") or None,
        "volume": match["volume"],
        "page": match["page"],
    }


def papers(cell: str) -> tuple[list[dict], list[str]]:
    """
    The papers in a cell, and the text of any that could not be read.
    """

    found, unread = [], []
    for title, after in re.findall(r"(?is)<b>(.*?)</b>(.*?)(?=<b>|$)", cell):
        paper = citation(text(after))
        if paper is None:
            unread.append(text(title + " | " + after))
        else:
            found.append(paper)
    return found, unread


def places(cell: str) -> list[str]:
    """
    The sources in a cell.
    """

    sources = []
    # Each block is a list of sources, a short line, and what was seen in them.
    for part in re.split(r"(?i)(?=<font)", cell):
        # The long lines (80%) set blocks apart; the short ones come after the sources.
        for block in re.split(r"(?i)<hr width=\"?(?:80|100)%?\"?[^>]*>(?=.*<hr)", part):
            head, *lines = re.split(r"(?i)<hr[^>]*>", block, maxsplit=1)
            if lines:
                sources += splitsources(text(head))
    return list(dict.fromkeys(sources))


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
        rows.append(
            Row(
                year=int(year[1]),
                formula=what,
                name=name,
                status=status,
                papers=cited,
                sources=places(cells[3]),
                unread=unread,
            )
        )
    return rows
