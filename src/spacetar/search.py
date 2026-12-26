"""
Searching the database.

The whole database is small enough to keep in memory, so searches go through the loaded
objects rather than through SQL. For queries of your own, use `spacetar.database.engine`
and the tables in `spacetar.models` with SQLModel.
"""

from collections.abc import Callable, Iterable, Sequence
from functools import lru_cache
from typing import Any, Generic, TypeVar, overload

from spacetar import chimie
from spacetar.database import library
from spacetar.errors import ParseError, SpacetarError
from spacetar.models import (
    Detection,
    Environment,
    Molecule,
    Reference,
    Source,
    Status,
    Telescope,
)

T = TypeVar("T")
Range = float | Sequence[float] | None


class Results(list[T], Generic[T]):
    """
    What a search found: a list, with ways to narrow it down further.
    """

    def __repr__(self) -> str:
        return f"<Results: {len(self)} found>"

    @overload
    def __getitem__(self, key: int) -> T: ...  # type: ignore[overload-overlap]
    @overload
    def __getitem__(self, key: slice) -> "Results[T]": ...
    def __getitem__(self, key):
        found = super().__getitem__(key)
        return Results(found) if isinstance(key, slice) else found

    def search(self, column: str, term: Any) -> "Results[T]":
        """
        Only those whose column is exactly this.
        """

        return Results(x for x in self if getattr(x, column) == term)

    def known(self, column: str) -> "Results[T]":
        """
        Only those whose column has a value at all.
        """

        return Results(x for x in self if getattr(x, column) is not None)

    def most(self, column: str) -> "Results[T]":
        """
        Those with the largest value in a column.
        """

        known = self.known(column)
        best = max((getattr(x, column) for x in known), default=None)
        return known.search(column, best)

    def least(self, column: str) -> "Results[T]":
        """
        Those with the smallest value in a column.
        """

        known = self.known(column)
        best = min((getattr(x, column) for x in known), default=None)
        return known.search(column, best)

    def between(self, column: str, limits: Range) -> "Results[T]":
        """
        Those with a column between two limits, both included. One number means exactly
        that number, and None means no limits.
        """

        if limits is None:
            return self
        ends = [limits] if isinstance(limits, (int, float)) else list(limits)
        if not ends:
            return self
        if len(ends) > 2:
            raise SpacetarError(f"A RANGE HAS TWO ENDS, NOT {len(ends)}. ABORT.")
        low, high = min(ends), max(ends)
        return Results(
            x for x in self.known(column) if low <= getattr(x, column) <= high
        )

    def orderby(self, column: str, reverse: bool = False) -> "Results[T]":
        """
        Sorted by a column. Those without a value come last.
        """

        known = sorted(
            self.known(column), key=lambda x: getattr(x, column), reverse=reverse
        )
        return Results([*known, *(x for x in self if getattr(x, column) is None)])


def matcher(term: str | None, like: bool) -> Callable[[Iterable[str | None]], bool]:
    """
    A function that says if any of some strings match a term: all of it, or, with
    `like`, any part of it. Case, subscripts and superscripts don't matter.
    """

    if term is None:
        return lambda _: True
    want = chimie.plain(term).casefold().strip()

    def matches(texts: Iterable[str | None]) -> bool:
        have = (chimie.plain(text).casefold() for text in texts if text)
        return any(want in text if like else want == text for text in have)

    return matches


def choose(kind: type[Environment] | type[Status], value: str | None) -> str | None:
    """
    Check that a value is one of the choices there are. "any" means None.
    """

    if value is None or value == "any":
        return None
    try:
        return kind(value.casefold())
    except ValueError:
        choices = ", ".join([*kind, "any"])
        raise SpacetarError(
            f"NO {kind.__name__.upper()} CALLED {value!r}: TRY {choices}. ABORT."
        ) from None


def sameatoms(one: str, other: str) -> bool:
    """
    Do two formulas have the same atoms and charge, however they are written? Isotopes
    are told apart.
    """

    try:
        return chimie.isotopes(one) == chimie.isotopes(other) and chimie.charge(
            one
        ) == chimie.charge(other)
    except ParseError:
        return False


def authored(reference: Reference, matches: Callable) -> bool:
    """
    Did someone who matches write this paper? Without a list of authors, go by the
    citation, which names the first.
    """

    if not reference.authors:
        return matches([reference.citation, reference.citation.split(" ")[0]])
    names = [a.name for a in reference.authors]
    return matches([*names, *(name.split(",")[0] for name in names)])


def molecules(
    name: str | None = None,
    formula: str | None = None,
    *,
    like: bool = False,
    year: Range = None,
    environment: str | None = None,
    status: str | None = "confirmed",
    source: str | None = None,
    telescope: str | None = None,
    wavelength: str | None = None,
    author: str | None = None,
    natoms: Range = None,
    mass: Range = None,
    neutral: bool | None = None,
    cation: bool | None = None,
    anion: bool | None = None,
    radical: bool | None = None,
    cyclic: bool | None = None,
    fullerene: bool | None = None,
    pah: bool | None = None,
    isotopologues: bool = False,
) -> Results[Molecule]:
    """
    Search for molecules. Only what you ask for is checked.

    `environment`, `status`, `source`, `telescope`, `wavelength` and `author` are about
    detections: a molecule is found if one of its detections fits all of them. Only
    confirmed detections count, unless `status` is "tentative", "disputed" or "any".
    With `like`, text can match partially.

    Isotopologues are part of the molecule they belong to, and are only found by
    themselves with `isotopologues`, or if you ask for one by its exact name or formula.
    """

    where, sure = choose(Environment, environment), choose(Status, status)
    isname, isformula = matcher(name, like), matcher(formula, like)
    pool = [m for m in library().molecules if isname([m.name])]
    if formula is not None:
        written = [m for m in pool if isformula([m.formula, m.label])]
        # C2H5OH and CH3CH2OH are the same thing, so failing that, count atoms.
        pool = written or [m for m in pool if sameatoms(m.formula, formula)]
    issource, isauthor = matcher(source, like), matcher(author, like)
    istelescope, isband = matcher(telescope, like), matcher(wavelength, False)

    def fits(d: Detection) -> bool:
        """
        Does a detection fit everything that was asked about detections?
        """

        return (
            (source is None or issource(s.name for s in d.sources))
            and (
                telescope is None
                or istelescope(n for t in d.telescopes for n in (t.name, t.nick))
            )
            and (wavelength is None or isband(w.name for w in d.wavelengths))
            and (author is None or any(authored(r, isauthor) for r in d.references))
        )

    if not isotopologues and (like or (name is None and formula is None)):
        pool = [m for m in pool if m.parent is None]
    found = Results(m for m in pool if any(fits(d) for d in m.within(where, sure)))
    for column, value in {
        "neutral": neutral,
        "cation": cation,
        "anion": anion,
        "radical": radical,
        "cyclic": cyclic,
        "fullerene": fullerene,
        "pah": pah,
    }.items():
        if value is not None:
            found = found.search(column, value)
    for column, limits in {"year": year, "natoms": natoms, "mass": mass}.items():
        found = found.between(column, limits)
    return found.orderby("year")


def sources(
    name: str | None = None,
    *,
    like: bool = False,
    kind: str | None = None,
    environment: str | None = None,
    detects: Range = None,
) -> Results[Source]:
    """
    Search for sources, the places molecules are found in. Those with the most
    molecules come first.
    """

    where = choose(Environment, environment)
    isname, iskind = matcher(name, like), matcher(kind, like)
    found = Results(
        s
        for s in library().sources
        if isname([s.name])
        and iskind([s.kind])
        and (where is None or s.environment == where)
    )
    return found.between("detects", detects).orderby("detects", reverse=True)


def telescopes(
    name: str | None = None,
    *,
    like: bool = False,
    kind: str | None = None,
    wavelength: str | None = None,
    diameter: Range = None,
    built: Range = None,
    decommissioned: Range = None,
    detects: Range = None,
) -> Results[Telescope]:
    """
    Search for telescopes. Those that detected the most molecules come first.
    """

    isname, iskind = matcher(name, like), matcher(kind, like)
    isband = matcher(wavelength, False)
    found = Results(
        t
        for t in library().telescopes
        if isname([t.name, t.nick])
        and iskind([t.kind])
        and isband(w.name for w in t.wavelengths)
    )
    for column, limits in {
        "diameter": diameter,
        "built": built,
        "decommissioned": decommissioned,
        "detects": detects,
    }.items():
        found = found.between(column, limits)
    return found.orderby("detects", reverse=True)


def references(
    title: str | None = None,
    *,
    like: bool = False,
    author: str | None = None,
    year: Range = None,
    bibcode: str | None = None,
    molecule: str | None = None,
) -> Results[Reference]:
    """
    Search for papers, oldest first. `title` also matches the citation, and `molecule`
    is a name or a formula.
    """

    istitle, isauthor = matcher(title, like), matcher(author, like)
    isbibcode, ismolecule = matcher(bibcode, like), matcher(molecule, like)
    found = Results(
        r
        for r in library().references
        if istitle([r.title, r.citation])
        and (author is None or authored(r, isauthor))
        and isbibcode([r.bibcode])
        and (
            molecule is None
            or ismolecule(x for m in r.molecules for x in (m.name, m.formula, m.label))
        )
    )
    return found.between("year", year).orderby("year")


def words(record: Molecule | Source | Telescope | Reference) -> tuple[list, list]:
    """
    What a record can be found by: what it is called, and everything else.
    """

    match record:
        case Molecule():
            detections = record.within(status=None)
            papers = [r for d in detections for r in d.references]
            return [record.name, record.formula, record.label], [
                record.year,
                *record.kinds,
                *(e.title for e in record.environments),
                *(s.name for d in detections for s in d.sources),
                *(n for t in record.telescopes for n in (t.name, t.nick)),
                *(a.name for r in papers for a in r.authors),
            ]
        case Reference():
            return [record.citation, record.bibcode], [
                record.title,
                record.year,
                *(a.name for a in record.authors),
                *(n for m in record.molecules for n in (m.name, m.formula)),
            ]
        case Source():
            return [record.name], [record.kind, record.environment.title]
        case _:
            return [record.name, record.nick], [
                record.kind,
                record.built,
                *(w.name for w in record.wavelengths),
            ]


@lru_cache(maxsize=1)
def index() -> list[tuple[Any, set[str], str]]:
    """
    Every record, with what it is called, and all its words in one string.
    """

    lib = library()
    found = []
    for record in (*lib.molecules, *lib.sources, *lib.telescopes, *lib.references):
        called, rest = (
            [chimie.plain(str(x)).casefold() for x in some if x]
            for some in words(record)
        )
        found.append((record, set(called), "\n".join([*called, *rest])))
    return found


def find(term: str) -> dict[str, Results]:
    """
    Search through everything at once, as the TUI does. A record is found if every word
    is somewhere in it. Those that are called exactly that come first. Isotopologues are
    only found by their whole name or formula.
    """

    want = chimie.plain(term).casefold().strip()
    parts = want.split()
    first, rest = [], []
    for record, called, everything in index():
        if want and want in called:
            first.append(record)
        elif isinstance(record, Molecule) and record.parent:
            if len(parts) == 1 and sameatoms(record.formula, term.strip()):
                rest.append(record)
        elif all(part in everything for part in parts) or (
            # C2H5OH and CH3CH2OH are the same thing.
            isinstance(record, Molecule)
            and len(parts) == 1
            and sameatoms(record.formula, term.strip())
        ):
            rest.append(record)
    found = Results([*first, *rest])
    return {
        "Everything": found,
        "Molecules": Results(r for r in found if isinstance(r, Molecule)),
        "Sources": Results(r for r in found if isinstance(r, Source)),
        "Telescopes": Results(r for r in found if isinstance(r, Telescope)),
        "References": Results(r for r in found if isinstance(r, Reference)),
    }


__all__ = ["Results", "find", "molecules", "references", "sources", "telescopes"]
