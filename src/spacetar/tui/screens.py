"""
The screens: the tables, and one record in full.
"""

import asyncio
from pathlib import Path
from typing import ClassVar

from textual import on, work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import (
    ContentSwitcher,
    DataTable,
    Input,
    OptionList,
    Static,
    Tab,
    Tabs,
)
from textual.widgets.option_list import Option

from spacetar.database import library
from spacetar.display import Record, dump, summarize
from spacetar.models import Molecule
from spacetar.search import find
from spacetar.tui.widgets import LEGENDS, TABS, Records, StatusBar, title

KEYS = "Tab next tab · ^F search · Enter open · ? more keys · q quit"
MOREKEYS = (
    "Tab, Shift+Tab  switch tabs       ↑ ↓ PgUp PgDn  move around\n"
    "Ctrl+F          search            Enter          open, or go to the results\n"
    "Esc             clear the search  Ctrl+S         save what was found\n"
    "Ctrl+T          next theme        ? fewer keys   q quit"
)


class MainScreen(Screen):
    """
    Every table, one to a tab, with a search that goes through them all.
    """

    # Tab has to come first here, since Textual would move the focus with it.
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("tab", "wander(1)", "Next tab", priority=True),
        Binding("shift+tab", "wander(-1)", "Previous tab", priority=True),
        Binding("ctrl+f", "search", "Search", priority=True),
        Binding("slash", "search", "Search"),
        Binding("escape", "clear", "Clear"),
        Binding("ctrl+s", "save", "Save", priority=True),
        Binding("question_mark", "help", "Keys"),
        Binding("q", "app.quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.found = find("")
        self.message = ""

    def compose(self) -> ComposeResult:
        """
        Title, tabs, search box, table, help, legend and status bar.
        """

        yield Static("🧪 spacetar ⚗️", id="title")
        yield Tabs(*(Tab(name, id=name.lower()) for name in TABS))
        yield Input(placeholder="A name, a formula, a place, an author…", id="finder")
        with ContentSwitcher(initial="everything", id="tables"):
            for name in TABS:
                yield Records(name)
        with Horizontal(id="boxes"):
            yield Static(KEYS, id="keys", markup=False)
            yield Static(LEGENDS["Everything"], id="legend", markup=False)
        yield StatusBar(id="status")

    def on_mount(self) -> None:
        """
        Fill the tables in, and start on the first.
        """

        self.query_one("#finder").border_title = "Search"
        self.query_one("#keys").border_title = "Keys"
        self.query_one("#legend").border_title = "Legend"
        self.query_one(Tabs).can_focus = False
        self.refill()
        self.table.focus()

    @property
    def tab(self) -> str:
        """
        The name of the active tab.
        """

        active = self.query_one(Tabs).active
        return next((name for name in TABS if name.lower() == active), "Everything")

    @property
    def table(self) -> Records:
        """
        The table on the active tab.
        """

        return self.query_one(f"#tables > #{self.tab.lower()}", Records)

    def refill(self) -> None:
        """
        Show what was found: the counts on every tab, and the records on this one. The
        other tables wait until their tabs are opened.
        """

        term = self.query_one("#finder", Input).value.strip()
        for name, records in self.found.items():
            tab = self.query_one(f"Tabs #{name.lower()}", Tab)
            tab.label = f"{name} ({len(records)})" if term else name
            tab.set_class(not records, "empty")
        self.table.fill(self.found[self.tab])
        self.status()

    def status(self) -> None:
        """
        Bring the status bar up to date.
        """

        origin = f"data from {library().meta['updated']}"
        searching = self.focused is not None and self.focused.id == "finder"
        self.query_one(StatusBar).show(searching, origin, self.message)

    def say(self, message: str) -> None:
        """
        Put a message on the status bar.
        """

        self.message = message
        self.status()

    @on(Tabs.TabActivated)
    def arrive(self) -> None:
        """
        Another tab was opened.
        """

        self.query_one("#tables", ContentSwitcher).current = self.tab.lower()
        self.query_one("#legend", Static).update(LEGENDS[self.tab])
        self.table.fill(self.found[self.tab])
        if self.focused is None or self.focused.id != "finder":
            self.table.focus()

    @on(Input.Changed, "#finder")
    def typed(self, event: Input.Changed) -> None:
        """
        The search changed.
        """

        self.look(event.value)

    @work(exclusive=True)
    async def look(self, term: str) -> None:
        """
        Search, once the typing pauses. A newer search takes over from this one.
        """

        await asyncio.sleep(0.08)
        self.found = find(term)
        self.refill()

    @on(Input.Submitted, "#finder")
    def pounce(self, event: Input.Submitted) -> None:
        """
        Go to the results.
        """

        self.workers.cancel_group(self, "default")
        self.found = find(event.value)
        self.refill()
        self.table.focus()

    @on(DataTable.RowHighlighted)
    def moved(self, event: DataTable.RowHighlighted) -> None:
        """
        The cursor is on another row.
        """

        if isinstance(event.data_table, Records):
            event.data_table.count()

    @on(DataTable.RowSelected)
    def opened(self, event: DataTable.RowSelected) -> None:
        """
        Open the record under the cursor.
        """

        if isinstance(event.data_table, Records) and event.data_table.picked:
            self.app.push_screen(RecordScreen(event.data_table.picked))

    def on_descendant_focus(self) -> None:
        """
        The mood depends on what has the focus.
        """

        self.status()

    def action_wander(self, step: int) -> None:
        """
        Go to another tab, wrapping around at either end.
        """

        names = list(TABS)
        there = names[(names.index(self.tab) + step) % len(names)]
        self.query_one(Tabs).active = there.lower()

    def action_search(self) -> None:
        """
        Go to the search box.
        """

        self.query_one("#finder").focus()

    def action_clear(self) -> None:
        """
        Clear the search, and go back to the table.
        """

        self.query_one("#finder", Input).value = ""
        self.table.focus()

    def action_save(self) -> None:
        """
        Save the full records of what was found on this tab, without overwriting.
        """

        path, n = Path("spacetar.json"), 1
        while path.exists():
            path, n = Path(f"spacetar-{n}.json"), n + 1
        records = list(self.found[self.tab])
        try:
            path.write_text(dump(records) + "\n", encoding="utf-8")
        except OSError as err:
            self.say(f"Couldn't save: {err}")
        else:
            self.say(f"Saved {len(records)} records to {path}")

    def action_help(self) -> None:
        """
        Show every key, or only a few.
        """

        more = self.toggle_class("morekeys").has_class("morekeys")
        self.query_one("#keys", Static).update(MOREKEYS if more else KEYS)


def linked(record: Record) -> list[Record]:
    """
    The records that one is linked to, without repeats.
    """

    match record:
        case Molecule():
            found = [
                *([record.parent] if record.parent else []),
                *record.isotopologues,
                *record.sources,
                *record.telescopes,
                *(r for d in record.within(status=None) for r in d.references),
                *record.labrefs,
            ]
        case _:
            found = list(record.molecules)
    return list({(type(r), r.id): r for r in found}.values())


class RecordScreen(Screen):
    """
    Everything about one record, and a list of those it is linked to.
    """

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape,backspace", "app.pop_screen", "Back"),
        Binding("q", "app.quit", "Quit"),
    ]

    def __init__(self, record: Record) -> None:
        super().__init__()
        self.record = record
        self.links = linked(record)

    def compose(self) -> ComposeResult:
        """
        The record on one side, and its links on the other.
        """

        with Horizontal(id="record"):
            with VerticalScroll(id="summary"):
                yield Static(summarize(self.record))
            icons = {"Molecule": "🧪", "Source": "🌌", "Telescope": "🔭"}
            options = [
                Option(f"{icons.get(type(r).__name__, '📜')} {title(r)}")
                for r in self.links
            ]
            yield OptionList(*options, id="links", markup=False)
        yield Static(
            "Enter open a link · Tab scroll, or pick · Esc back · q quit", id="status"
        )

    def on_mount(self) -> None:
        """
        Start on the links, if there are any.
        """

        links = self.query_one("#links", OptionList)
        links.border_title = f"Links: {len(self.links)}"
        links.display = bool(self.links)
        (links if self.links else self.query_one("#summary")).focus()

    @on(OptionList.OptionSelected)
    def follow(self, event: OptionList.OptionSelected) -> None:
        """
        Open the record a link goes to.
        """

        self.app.push_screen(RecordScreen(self.links[event.option_index]))


__all__ = ["MainScreen", "RecordScreen"]
