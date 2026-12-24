"""
Making sense of citations, however they are written.

The census writes "Snyder & Buhl 1971 ApJ 163, L47", Astrochymist writes "L. E. Snyder and
D. Buhl, ApJ 163:L47-L52 (1971)", and ADS has the bibcode 1971ApJ...163L..47S. All three
give the same key: the year, the volume and the first page.
"""

import re

Key = tuple[int, str, str]

CENSUS = re.compile(
    r"^(?P<authors>.+?),?\s+\(?(?P<year>1[89]\d\d|20\d\d)[a-z]?\)?,?\s+"
    r"(?P<journal>.+?),?\s+(?P<volume>\d+)[A-Z]?\s*[,:]\s*(?P<page>[A-Za-z]*\s?\d+\w*)"
)
CHYMIST = re.compile(
    r"^(?P<head>.*?)[\s:]*\b(?P<volume>\d+)\s*(?:\([\d-]+\))?\s*[:;,]\s*"
    r"(?P<page>[A-Za-z]*\d+\w*)[^()]*\((?P<year>\d{4})\)"
)
BIBCODE = re.compile(r"^(\d{4})([\w&.]{5})([\d.]{4})([\w.])([\d.]{4})([\w.])$")

INITIALS = re.compile(r"^(?:[^\W\d_a-z]\w?h?\s?\.[\s-]*|[A-Z]\s(?=[A-Z]\w))+")


def pagekey(page: str) -> str:
    """
    A page number, with any letter first and in lowercase: L47, 17p, A92.
    """

    letters = "".join(re.findall(r"[a-z]", page.lower()))[:1]
    digits = "".join(re.findall(r"\d", page)).lstrip("0")
    return letters + digits


def frombibcode(bibcode: str | None) -> Key | None:
    """
    The key of a bibcode, if it is one that has a volume and a page.
    """

    match = BIBCODE.match(bibcode or "")
    if match is None:
        return None
    year, _, volume, letter, page, _ = match.groups()
    volume, page = volume.strip("."), page.strip(".")
    if not volume or not page:
        return None
    # Page numbers with five digits spill over into the letter's place.
    return int(year), volume, pagekey(letter.strip(".") + page)


def fromcensus(citation: str) -> dict | None:
    """
    Take a citation in the census's style apart.
    """

    match = CENSUS.match(citation)
    if match is None:
        return None
    parts = match.groupdict()
    return {
        "year": int(parts["year"]),
        "journal": parts["journal"],
        "volume": parts["volume"],
        "page": parts["page"].replace(" ", ""),
    }


def key(record: dict) -> Key | None:
    """
    The key of a record with a year, a volume and a page.
    """

    if record.get("volume") and record.get("page") and record.get("year"):
        return record["year"], str(record["volume"]), pagekey(str(record["page"]))
    return None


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


def fromchymist(text: str) -> dict | None:
    """
    Take a citation in Astrochymist's style apart, authors and all.
    """

    # Teams aren't people, and one accent is written in a way browsers don't know.
    text = re.sub(r",?\s*(?:&|\band)\s+the \w+ team", "", text)
    text = text.replace("&AAcute;", "Á")
    match = CHYMIST.match(text)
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


JOURNALS = (
    r"ApJL?(?: Lett| Supp?l?)?|ApJS|A&A(?: Rev)?|A&AS|AJ|MNRASL?|Nature(?: \w+){0,2}|"
    r"Science(?: Adv\w*)?|PASJ|PASP|Icarus|Astron Nachr|ESC|ACS \w+(?: \w+){0,3}|PNAS|"
    r"J Phys Chem A|JCP|PRL|[A-Z]\w+(?: [A-Z&]\w*){1,5}"
)
