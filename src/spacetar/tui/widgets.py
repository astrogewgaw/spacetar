"""
The parts of the main screen.
"""

from collections.abc import Sequence

from rich.markup import escape
from rich.text import Text
from textual.widgets import DataTable, Static

from spacetar.chimie import pretty
from spacetar.display import COLUMNS, Record
from spacetar.models import Environment, Molecule, Reference, Source, Telescope

# The tabs, and what is in each. Everything is on the first.
TABS: dict[str, type | None] = {
    "Everything": None,
    "Molecules": Molecule,
    "Sources": Source,
    "Telescopes": Telescope,
    "References": Reference,
}

LEGENDS = {
    "Everything": "Molecules, the sources they are in, the telescopes that saw them, "
    "and the papers about them.",
    "Molecules": "Year: first detected, outside the Solar System if possible\n"
    "Mass: in a.m.u.\nFound in: " + ", ".join(e.title for e in Environment),
    "Sources": "RA, Dec: position in the sky\nMolecules: how many were found there",
    "Telescopes": "Closed: when it was decommissioned\n"
    "Molecules: how many it helped to detect",
    "References": "Molecules: the ones the paper is about",
}


def title(record: Record) -> str:
    """
    What to call a record.
    """

    match record:
        case Molecule():
            return f"{pretty(record.formula)} · {record.name}"
        case Reference():
            return record.citation
        case _:
            return record.name


def about(record: Record) -> str:
    """
    A few words about a record.
    """

    match record:
        case Molecule():
            return ", ".join(e.title for e in record.environments)
        case Source():
            return record.kind or record.environment.title
        case Telescope():
            return record.kind or ""
        case _:
            return record.title or ""


EVERYTHING = {
    "Name": title,
    "What": lambda r: type(r).__name__,
    "About": about,
}


def clip(value: str, width: int = 48) -> Text:
    """
    A cell, cut short if it is too long.
    """

    text = Text(value)
    text.truncate(width, overflow="ellipsis")
    return text


class Records(DataTable):
    """
    A table of records. Its first column stays put, and its cursor picks a whole row.
    """

    def __init__(self, tab: str) -> None:
        super().__init__(cursor_type="row", fixed_columns=1, id=tab.lower())
        self.tab = tab
        self.records: Sequence[Record] = []

    def on_mount(self) -> None:
        """
        Set the columns up.
        """

        kind = TABS[self.tab]
        self.cells = EVERYTHING if kind is None else COLUMNS[kind]
        self.add_columns(*self.cells)

    def fill(self, records: Sequence[Record]) -> None:
        """
        Show other records.
        """

        if records is self.records:
            return
        self.records = records
        self.clear()
        self.add_rows([clip(cell(r)) for cell in self.cells.values()] for r in records)
        self.count()

    def count(self) -> None:
        """
        Say which row the cursor is on, and how many there are.
        """

        total = len(self.records)
        row = self.cursor_row + 1 if total else 0
        self.border_subtitle = f"{row} of {total}" if total else "Nothing found"

    @property
    def picked(self) -> Record | None:
        """
        The record under the cursor.
        """

        if 0 <= self.cursor_row < len(self.records):
            return self.records[self.cursor_row]
        return None


class StatusBar(Static):
    """
    What is going on: the mood, where the data is from, and the last message.
    """

    def show(self, searching: bool, origin: str, message: str) -> None:
        """
        Say something new.
        """

        mood = "🔎 Searching" if searching else "🔭 Browsing"
        parts = [f"[b]{mood}[/b]", escape(origin), escape(message)]
        self.update(" · ".join(part for part in parts if part))


__all__ = ["LEGENDS", "TABS", "Records", "StatusBar", "title"]
