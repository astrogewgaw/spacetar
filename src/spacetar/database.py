"""
Building the database, and reading it back.

The JSON files in `data` are the source of truth. `build` turns them into
`data/spacetar.db`, which is what ships with spacetar. Run `just db` after changing
them.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, NamedTuple

from sqlalchemy.engine import Engine
from sqlalchemy.orm import RelationshipProperty, class_mapper, selectinload
from sqlalchemy.pool import NullPool
from sqlmodel import Session, SQLModel, create_engine, select

from spacetar import models
from spacetar.errors import DataError
from spacetar.models import (
    Author,
    Authorship,
    Detection,
    Molecule,
    Reference,
    Source,
    Spectrum,
    Telescope,
    Wavelength,
)

DATA = Path(__file__).parent / "data"
DATABASE = DATA / "spacetar.db"
BANDS = ("sub-mm", "mm", "cm", "IR", "Vis", "UV", "Mass spec.")
FILES = ("molecules", "sources", "telescopes", "references")

# What a record may have besides plain columns.
LINKS = {
    "authors",
    "detections",
    "labrefs",
    "parent",
    "references",
    "sources",
    "spectra",
    "telescopes",
    "wavelengths",
}


class Library(NamedTuple):
    """
    Everything in the database, with every relationship loaded.
    """

    molecules: list[Molecule]
    sources: list[Source]
    telescopes: list[Telescope]
    references: list[Reference]
    meta: dict[str, Any]


def raw(name: str, where: Path = DATA) -> Any:
    """
    Read one of the JSON files behind the database.
    """

    return json.loads((where / f"{name}.json").read_text(encoding="utf-8"))


def engine(path: Path = DATABASE, readonly: bool = True) -> Engine:
    """
    An SQLAlchemy engine for a database file. It is opened read-only by default, since
    spacetar may be installed somewhere its users can't write to.
    """

    if readonly:
        url = f"sqlite:///file:{path.as_posix()}?mode=ro&immutable=1&uri=true"
    else:
        url = f"sqlite:///{path.as_posix()}"
    return create_engine(url, poolclass=NullPool)


def adopt(parent: Molecule, child: Molecule) -> None:
    """
    Make a molecule an isotopologue of another, if it can be one.
    """

    def atoms(molecule: Molecule) -> tuple[dict[str, int], int]:
        """
        The atoms and the charge, with deuterium counted as hydrogen.
        """

        found = molecule.composition
        if deuterium := found.pop("D", 0):
            found["H"] = found.get("H", 0) + deuterium
        return found, molecule.charge

    if parent.parent or child.isotopologues or atoms(parent) != atoms(child):
        raise DataError(
            f"{child.label} IS NOT AN ISOTOPOLOGUE OF {parent.label}. ABORT."
        )
    child.parent = parent


def row(table, base, record: dict, **links):
    """
    Validate a record, and turn it into a row of a table.
    """

    # Whatever isn't a column must be a link that is dealt with elsewhere.
    extra = set(record) - set(base.model_fields) - LINKS
    if extra:
        raise DataError(f"UNKNOWN FIELDS {sorted(extra)} IN {record}. ABORT.")
    fields = {k: v for k, v in record.items() if k in base.model_fields}
    return table(**base.model_validate(fields).model_dump(), **links)


def find(known: dict, names: list[str], what: str) -> list:
    """
    Look up what a record links to, by name.
    """

    try:
        return [known[name] for name in dict.fromkeys(names)]
    except KeyError as err:
        raise DataError(f"NO {what.upper()} CALLED {err}. ABORT.") from err


def addauthors(session: Session, records: list[dict], references: dict) -> None:
    """
    Add the authors of every paper, in order.
    """

    authors: dict[str, Author] = {}
    for r in records:
        for name in r.get("authors", []):
            authors.setdefault(name, Author(name=name))
    session.add_all(authors.values())
    session.flush()
    for r in records:
        for i, name in enumerate(dict.fromkeys(r.get("authors", []))):
            session.add(
                Authorship(
                    referenceid=references[r["citation"]].id,
                    authorid=authors[name].id,
                    position=i,
                )
            )


def addmolecules(session: Session, records: list[dict], known: dict[str, dict]) -> None:
    """
    Add every molecule, with its detections and spectra. `known` has what they link to,
    by kind and by name.
    """

    def linked(record: dict, *kinds: str) -> dict[str, list]:
        """
        What a record links to, of some kinds.
        """

        return {
            k: find(known[k], record.get(k, []), k.removesuffix("s")) for k in kinds
        }

    molecules: dict[str, Molecule] = {}
    for r in records:
        labrefs = find(known["references"], r.get("labrefs", []), "reference")
        molecule = row(Molecule, models.MoleculeBase, r, labrefs=labrefs)
        _ = molecule.composition  # Complains if the formula makes no sense.
        molecules[r["label"]] = molecule
        session.add(molecule)
        for s in r.get("spectra", []):
            molecule.spectra.append(row(Spectrum, models.SpectrumBase, s))
        for d in r["detections"]:
            links = linked(d, "sources", "telescopes", "wavelengths", "references")
            molecule.detections.append(row(Detection, models.DetectionBase, d, **links))
            # One by one, as links are otherwise written in a different order each time.
            session.flush()
        session.flush()
    for r in records:
        if "parent" in r:
            [parent] = find(molecules, [r["parent"]], "molecule")
            adopt(parent, molecules[r["label"]])


def build(path: Path = DATABASE, where: Path = DATA) -> None:
    """
    Build the database from the JSON files, checking everything on the way.
    """

    path.unlink(missing_ok=True)
    db = engine(path, readonly=False)
    SQLModel.metadata.create_all(db)
    with Session(db) as session:
        bands = {name: Wavelength(name=name) for name in BANDS}
        session.add_all(bands.values())
        session.flush()

        sources = {
            r["name"]: row(Source, models.SourceBase, r) for r in raw("sources", where)
        }
        telescopes = {
            r["name"]: row(Telescope, models.TelescopeBase, r)
            for r in raw("telescopes", where)
        }
        papers = raw("references", where)
        references = {
            r["citation"]: row(Reference, models.ReferenceBase, r) for r in papers
        }
        for rows in (sources, telescopes, references):
            session.add_all(rows.values())
            session.flush()
        for r in raw("telescopes", where):
            found = find(bands, r.get("wavelengths", []), "wavelength")
            telescopes[r["name"]].wavelengths = found
            session.flush()

        addauthors(session, papers, references)
        known = {
            "sources": sources,
            "telescopes": telescopes,
            "references": references,
            "wavelengths": bands,
        }
        addmolecules(session, raw("molecules", where), known)
        session.commit()
    db.dispose()


def read(path: Path = DATABASE) -> Library:
    """
    Read a whole database into memory.

    There is little enough data for that to be quick, and it leaves objects that can be
    used freely afterwards, without a session and from any thread.
    """

    def every(session: Session, table) -> list:
        """
        Every row of a table, with everything it links to.
        """

        links = [
            selectinload(getattr(table, p.key))
            for p in class_mapper(table).iterate_properties
            if isinstance(p, RelationshipProperty)
        ]
        return list(session.exec(select(table).options(*links).order_by(table.id)))

    db = engine(path)
    with Session(db, expire_on_commit=False) as session:
        tables = {
            table: every(session, table)
            for table in (
                Molecule,
                Detection,
                Source,
                Telescope,
                Reference,
                Author,
                Wavelength,
                Spectrum,
            )
        }
        session.expunge_all()
    db.dispose()
    meta = raw("meta") if (DATA / "meta.json").exists() else {}
    return Library(
        molecules=tables[Molecule],
        sources=tables[Source],
        telescopes=tables[Telescope],
        references=tables[Reference],
        meta=meta,
    )


@lru_cache(maxsize=1)
def library() -> Library:
    """
    The database that ships with spacetar. It is only read once.
    """

    return read()


__all__ = ["BANDS", "DATABASE", "Library", "build", "engine", "library", "read"]
