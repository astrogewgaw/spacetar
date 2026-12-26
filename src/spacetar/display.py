"""
Showing what a search found, with rich. The CLI prints these, and the TUI shows them on
its detail screens.
"""

import json
from collections.abc import Iterable, Sequence
from typing import Any

from rich.console import Group, RenderableType
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from spacetar.chimie import pretty
from spacetar.models import (
    Detection,
    Environment,
    Molecule,
    Reference,
    Source,
    Status,
    Telescope,
)

Record = Molecule | Source | Telescope | Reference
NOTHING = "—"


def text(value: Any, digits: int | None = None) -> str:
    """
    A value as text, with a dash for nothing.
    """

    if value is None or value == "" or value == []:
        return NOTHING
    if isinstance(value, float):
        return f"{value:.{digits}f}" if digits is not None else f"{value:g}"
    return str(value)


def names(things: Iterable) -> str:
    """
    The names of some things, with commas between them.
    """

    return ", ".join(thing.name for thing in things) or NOTHING


def link(url: str | None, label: str | None = None) -> Text:
    """
    Something to click on, in terminals that can.
    """

    if url is None:
        return Text(label or NOTHING)
    return Text(label or url, style=f"link {url}")


def grid(rows: Iterable[tuple[str, RenderableType]]) -> Table:
    """
    Two columns: what something is, and its value.
    """

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold", no_wrap=True)
    table.add_column(overflow="fold")
    for name, value in rows:
        table.add_row(name, escape(value) if isinstance(value, str) else value)
    return table


def paper(reference: Reference) -> Text:
    """
    One line about a paper: its title, if it is known, and its citation.
    """

    line = Text()
    if reference.title:
        line.append(reference.title, style="italic")
        line.append(" · ")
    line.append_text(link(reference.url, reference.citation))
    return line


def papers(references: Sequence[Reference]) -> RenderableType:
    """
    Some papers, one to a line.
    """

    return Group(*(paper(r) for r in references)) if references else NOTHING


def report(detection: Detection, molecule: Molecule) -> Table:
    """
    Everything about one detection of a molecule, or of one of its isotopologues.
    """

    rows: list[tuple[str, RenderableType]] = []
    if detection.molecule is not None and detection.molecule is not molecule:
        rows.append(("Isotopologue", pretty(detection.molecule.formula)))
    if detection.status != Status.CONFIRMED:
        rows.append(("Status", str(detection.status)))
    for title, value in (
        ("Year", text(detection.year)),
        ("Sources", names(detection.sources)),
        ("Telescopes", names(detection.telescopes)),
        ("Wavelengths", names(detection.wavelengths)),
        ("Notes", text(detection.notes)),
    ):
        if value != NOTHING:
            rows.append((title, value))
    if detection.references:
        rows.append(("Papers", papers(detection.references)))
    return grid(rows or [("Year", "unknown")])


def numbers(molecule: Molecule) -> list[tuple[str, RenderableType]]:
    """
    The rotational constants and the dipole moments of a molecule, if they are known.
    """

    rows: list[tuple[str, RenderableType]] = []
    constants = [(k, getattr(molecule, k)) for k in "ABC"]
    if any(v is not None for _, v in constants):
        value = ", ".join(f"{k} = {v:,.10g}" for k, v in constants if v is not None)
        rows.append(("Rotational constants", f"{value} MHz"))
        rows.append(("Asymmetry (κ)", text(molecule.kappa, 3)))
    dipoles = [(k, getattr(molecule, f"mu{k}")) for k in "abc"]
    if any(v is not None for _, v in dipoles):
        value = ", ".join(f"μ{k} = {v:g}" for k, v in dipoles if v is not None)
        rows.append(("Dipole moments", f"{value} D"))
    return rows


def spectra(molecule: Molecule) -> Group:
    """
    Links to a molecule's entries in the catalogues.
    """

    return Group(
        *(
            link(s.url, f"{s.catalog} {s.tag}" + (f" ({s.name})" if s.name else ""))
            for s in molecule.spectra
        )
    )


def summarizemolecule(molecule: Molecule) -> Panel:
    """
    Everything about a molecule.
    """

    rows: list[tuple[str, RenderableType]] = [
        ("Formula", pretty(molecule.formula)),
        ("Mass", f"{molecule.mass:.3f} a.m.u."),
        ("Kind", ", ".join(molecule.kinds)),
        ("First detected in", text(molecule.year)),
    ]
    if molecule.parent:
        about = f"{pretty(molecule.parent.formula)} ({molecule.parent.name})"
        rows.append(("Isotopologue of", about))
    if molecule.isotopologues:
        kin = ", ".join(pretty(m.formula) for m in molecule.isotopologues)
        rows.append(("Isotopologues", kin))
    rows += numbers(molecule)
    if molecule.smiles:
        rows.append(("SMILES", molecule.smiles))
    if molecule.multiplicity:
        rows.append(("Multiplicity", text(molecule.multiplicity)))
    if molecule.pubchem:
        url = f"https://pubchem.ncbi.nlm.nih.gov/compound/{molecule.pubchem}"
        rows.append(("PubChem", link(url, str(molecule.pubchem))))
    if molecule.spectra:
        rows.append(("Spectra", spectra(molecule)))
    if molecule.labrefs:
        rows.append(("Laboratory work", papers(molecule.labrefs)))
    if molecule.notes:
        rows.append(("Notes", molecule.notes))

    parts: list[RenderableType] = [grid(rows)]
    for environment in Environment:
        found = molecule.within(environment, None)
        if found:
            parts.append(
                Panel(
                    Group(*(report(d, molecule) for d in found)),
                    title=environment.title,
                    title_align="left",
                )
            )
    return Panel(
        Group(*parts),
        padding=(1, 2),
        title=f"🧪 {escape(molecule.name)}",
        title_align="left",
    )


def finds(molecules: Sequence[Molecule]) -> Panel:
    """
    The molecules that were detected somewhere, or by something.
    """

    table = Table.grid(padding=(0, 2))
    for molecule in molecules:
        table.add_row(
            text(molecule.year), pretty(molecule.formula), escape(molecule.name)
        )
    return Panel(table, title=f"Molecules: {len(molecules)}", title_align="left")


def summarizesource(source: Source) -> Panel:
    """
    Everything about a source.
    """

    rows = [
        ("Kind", text(source.kind)),
        ("Environment", source.environment.title),
        ("Right ascension", text(source.ra)),
        ("Declination", text(source.dec)),
        ("SIMBAD", link(source.simbad)),
    ]
    return Panel(
        Group(grid(rows), finds(source.molecules)),
        padding=(1, 2),
        title=f"🌌 {escape(source.name)}",
        title_align="left",
    )


def summarizetelescope(telescope: Telescope) -> Panel:
    """
    Everything about a telescope.
    """

    size = telescope.diameter
    rows = [
        ("Also called", telescope.nick),
        ("Kind", text(telescope.kind)),
        ("Wavelengths", names(telescope.wavelengths)),
        ("Latitude", text(telescope.latitude, 4)),
        ("Longitude", text(telescope.longitude, 4)),
        ("Diameter", NOTHING if size is None else f"{size:g} m"),
        ("Built in", text(telescope.built)),
        ("Decommissioned in", text(telescope.decommissioned)),
        ("Website", link(telescope.url)),
        ("Notes", text(telescope.notes)),
    ]
    return Panel(
        Group(grid(rows), finds(telescope.molecules)),
        padding=(1, 2),
        title=f"🔭 {escape(telescope.name)}",
        title_align="left",
    )


def summarizereference(reference: Reference) -> Panel:
    """
    Everything about a paper.
    """

    rows = [
        ("Title", text(reference.title)),
        ("Authors", "; ".join(a.name for a in reference.authors) or NOTHING),
        ("Citation", reference.citation),
        ("Year", text(reference.year)),
        ("Bibcode", text(reference.bibcode)),
        ("DOI", text(reference.doi)),
        ("Link", link(reference.url)),
    ]
    return Panel(
        Group(grid(rows), finds(reference.molecules)),
        padding=(1, 2),
        title=f"📜 {escape(reference.citation)}",
        title_align="left",
    )


# The columns of each kind of table: a title, and what goes under it.
COLUMNS: dict[type, dict[str, Any]] = {
    Molecule: {
        "Formula": lambda m: pretty(m.formula),
        "Name": lambda m: m.name,
        "Year": lambda m: text(m.year),
        "Mass": lambda m: f"{m.mass:.2f}",
        "Kind": lambda m: ", ".join(m.kinds),
        "Found in": lambda m: ", ".join(e.title for e in m.environments) or NOTHING,
        "Sources": lambda m: names(m.sources),
        "Telescopes": lambda m: ", ".join(t.nick for t in m.telescopes) or NOTHING,
        "Bands": lambda m: names(m.wavelengths),
    },
    Source: {
        "Name": lambda s: s.name,
        "Kind": lambda s: text(s.kind),
        "Environment": lambda s: s.environment.title,
        "RA": lambda s: text(s.ra),
        "Dec": lambda s: text(s.dec),
        "Molecules": lambda s: str(s.detects),
    },
    Telescope: {
        "Name": lambda t: t.nick,
        "Full name": lambda t: t.name,
        "Kind": lambda t: text(t.kind),
        "Bands": lambda t: names(t.wavelengths),
        "Diameter (m)": lambda t: text(t.diameter),
        "Built": lambda t: text(t.built),
        "Closed": lambda t: text(t.decommissioned),
        "Molecules": lambda t: str(t.detects),
    },
    Reference: {
        "Citation": lambda r: r.citation,
        "Year": lambda r: text(r.year),
        "Title": lambda r: text(r.title),
        "Molecules": lambda r: ", ".join(pretty(m.formula) for m in r.molecules),
    },
}


def tabulate(records: Sequence[Record], total: int) -> Table:
    """
    A table of records, all of one kind, out of a total.
    """

    kind = type(records[0])
    table = Table(
        expand=True,
        show_lines=True,
        title=f"{len(records)} of {total} {kind.__name__.lower()}s",
        title_style="bold",
    )
    columns = COLUMNS[kind]
    for name in columns:
        table.add_column(name, overflow="fold")
    for record in records:
        table.add_row(*(escape(cell(record)) for cell in columns.values()))
    return table


def summarize(record: Record) -> Panel:
    """
    Everything about one record, whatever it is.
    """

    match record:
        case Molecule():
            return summarizemolecule(record)
        case Source():
            return summarizesource(record)
        case Telescope():
            return summarizetelescope(record)
        case _:
            return summarizereference(record)


def full(record: Record) -> dict[str, Any]:
    """
    A record as plain data, for JSON: its columns, and the names of what it links to.
    """

    skip = {"id", "moleculeid", "parentid", "origin"}

    def plain(thing: Any) -> dict[str, Any]:
        """
        The columns that have something in them.
        """

        return {
            k: v
            for k, v in thing.model_dump(mode="json", exclude=skip).items()
            if v is not None
        }

    data = plain(record)
    match record:
        case Molecule():
            data |= {"year": record.year, "mass": round(record.mass, 4)}
            if record.parent:
                data["parent"] = record.parent.label
            if record.isotopologues:
                data["isotopologues"] = [m.label for m in record.isotopologues]
            data["detections"] = [
                plain(d)
                | {
                    "sources": [s.name for s in d.sources],
                    "telescopes": [t.name for t in d.telescopes],
                    "wavelengths": [w.name for w in d.wavelengths],
                    "references": [r.citation for r in d.references],
                }
                for d in record.detections
            ]
            data["labrefs"] = [r.citation for r in record.labrefs]
            data["spectra"] = [plain(s) for s in record.spectra]
        case Reference():
            data["authors"] = [a.name for a in record.authors]
            data["molecules"] = [m.label for m in record.molecules]
        case Telescope():
            data["wavelengths"] = [w.name for w in record.wavelengths]
            data["molecules"] = [m.label for m in record.molecules]
        case Source():
            data["molecules"] = [m.label for m in record.molecules]
    return data


def dump(records: Any) -> str:
    """
    Records as JSON.
    """

    return json.dumps(records, indent=2, ensure_ascii=False, default=full)


__all__ = ["COLUMNS", "dump", "full", "summarize", "tabulate"]
