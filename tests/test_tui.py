"""
Tests for the TUI.
"""

import json

import pytest
from textual.widgets import Input, Static, Tab, Tabs

from spacetar.app.run import main
from spacetar.database import library
from spacetar.errors import SpacetarError
from spacetar.search import find
from spacetar.tui.app import Spacetar
from spacetar.tui.screens import MainScreen, RecordScreen
from spacetar.tui.themes import THEMES, brightness, wardrobe
from spacetar.tui.widgets import TABS, StatusBar


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    """
    Keep the user's own config, and their files, out of this.
    """

    monkeypatch.delenv("SPACETAR_THEME", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.chdir(tmp_path)


async def search(pilot, term: str) -> None:
    """
    Type something into the search box, and wait for the results.
    """

    await pilot.press("ctrl+f", *term)
    await pilot.pause(0.1)
    await pilot.app.workers.wait_for_complete()
    await pilot.pause()


async def test_tabs():
    """
    Tab goes through every table and back to the first, and Shift+Tab goes the other way.
    """

    async with Spacetar().run_test(size=(140, 40)) as pilot:
        screen = pilot.app.screen
        assert isinstance(screen, MainScreen)
        counts = {}
        for name in TABS:
            await pilot.pause()
            assert screen.tab == name
            assert screen.focused is screen.table
            counts[name] = screen.table.row_count
            await pilot.press("tab")
        await pilot.pause()
        assert screen.tab == "Molecules"
        await pilot.press("shift+tab")
        await pilot.pause()
        assert screen.tab == "References"
    lib = library()
    assert counts["Molecules"] == len([m for m in lib.molecules if not m.parent])
    assert counts["Sources"] == len(lib.sources)
    assert counts["Telescopes"] == len(lib.telescopes)
    assert counts["References"] == len(lib.references)


async def test_search():
    """
    Searching narrows every tab down and counts what is left, and Esc undoes it.
    """

    async with Spacetar().run_test(size=(140, 40)) as pilot:
        screen = pilot.app.screen
        assert isinstance(screen, MainScreen)
        await search(pilot, "ethanol")
        found = find("ethanol")
        assert screen.table.row_count == len(found["Molecules"])
        label = screen.query_one("Tabs #molecules", Tab).label_text
        assert label == f"Molecules ({len(found['Molecules'])})"
        assert screen.query_one("Tabs #sources").has_class("empty")
        await pilot.press("enter")
        assert screen.focused is screen.table
        await pilot.press("escape")
        await pilot.app.workers.wait_for_complete()
        await pilot.pause(0.1)
        assert screen.query_one(Input).value == ""
        assert screen.table.row_count == len(find("")["Molecules"])


async def test_typing():
    """
    Keys that do something elsewhere are only letters in the search box.
    """

    async with Spacetar().run_test() as pilot:
        await search(pilot, "q?/")
        assert pilot.app.is_running
        assert pilot.app.screen.query_one(Input).value == "q?/"
        assert pilot.app.screen.query_one("#tables Records").row_count == 0
        # There is nothing to open, so nothing happens.
        await pilot.press("enter", "enter")
        assert isinstance(pilot.app.screen, MainScreen)


async def test_record():
    """
    Enter opens a record, a link opens another, and Esc goes back, one at a time.
    """

    async with Spacetar().run_test(size=(140, 40)) as pilot:
        main = pilot.app.screen
        await search(pilot, "ethanol")
        await pilot.press("enter", "enter")
        await pilot.pause()
        first = pilot.app.screen
        assert isinstance(first, RecordScreen)
        assert first.record.name == "ethanol"
        await pilot.press("enter")
        await pilot.pause()
        second = pilot.app.screen
        assert isinstance(second, RecordScreen)
        assert second.record is first.links[0]
        await pilot.press("escape")
        assert pilot.app.screen is first
        await pilot.press("escape")
        assert pilot.app.screen is main


async def test_every_record():
    """
    Every kind of record can be opened.
    """

    lib = library()
    async with Spacetar().run_test() as pilot:
        for records in (lib.molecules, lib.sources, lib.telescopes, lib.references):
            await pilot.app.push_screen(RecordScreen(records[0]))
            await pilot.pause()
            assert pilot.app.is_running


async def test_save(tmp_path):
    """
    Ctrl+S saves the records on this tab, and never overwrites a file.
    """

    async with Spacetar().run_test() as pilot:
        await search(pilot, "ethanol")
        await pilot.press("enter", "ctrl+s", "ctrl+s")
        await pilot.pause()
        status = str(pilot.app.screen.query_one(StatusBar).render())
    saved = json.loads((tmp_path / "spacetar.json").read_text(encoding="utf-8"))
    assert saved[0]["name"] == "ethanol"
    assert len(saved) == len(find("ethanol")["Molecules"])
    assert (tmp_path / "spacetar-1.json").exists()
    assert "spacetar-1.json" in status


async def test_themes():
    """
    Ctrl+T goes to the next theme, and says which it is.
    """

    async with Spacetar("nord").run_test() as pilot:
        assert pilot.app.theme == "nord"
        await pilot.press("ctrl+t")
        await pilot.pause()
        assert pilot.app.theme == "nord-light"
        assert "nord-light" in str(pilot.app.screen.query_one(StatusBar).render())


async def test_help():
    """
    ? shows every key, and hides them again.
    """

    async with Spacetar().run_test() as pilot:
        keys = pilot.app.screen.query_one("#keys", Static)
        await pilot.press("question_mark")
        assert "Ctrl+S" in str(keys.render())
        await pilot.press("question_mark")
        assert "Ctrl+S" not in str(keys.render())


async def test_small():
    """
    It all fits in a small terminal, but for the legend.
    """

    async with Spacetar().run_test(size=(80, 24)) as pilot:
        await pilot.pause()
        screen = pilot.app.screen
        assert not screen.query_one("#legend").display
        assert screen.query_one("#status").region.bottom == 24
        assert screen.query_one("#molecules").region.height >= 8
        assert screen.query_one(Tabs).region.width <= 80


def test_find():
    """
    Exact names come first, and formulas can be written in any way.
    """

    assert find("ethanol")["Molecules"][0].name == "ethanol"
    for formula in ("C2H5OH", "CH₃CH₂OH"):
        assert "ethanol" in [m.name for m in find(formula)["Molecules"]]
    assert find("CO")["Molecules"][0].name == "carbon monoxide"
    assert find("snyder 1969")["References"]


def test_palettes():
    """
    Light themes are light, and the others are dark.
    """

    for name, palette in THEMES.items():
        assert palette.dark != name.endswith("-light")
        assert abs(brightness(palette.ink) - brightness(palette.text)) > 80


def test_wardrobe(monkeypatch, tmp_path):
    """
    The option wins over the environment, which wins over the config file.
    """

    assert wardrobe()[1] == "spacetar"
    path = tmp_path / "spacetar" / "spacetar.toml"
    path.parent.mkdir()
    path.write_text(
        'theme = "mine"\n[themes.mine]\nink = "#000000"\naccent = "#111111"\n'
        'text = "#FFFFFF"\nmuted = "#222222"\n',
        encoding="utf-8",
    )
    themes, name = wardrobe()
    assert name == "mine"
    assert themes["mine"].dark
    monkeypatch.setenv("SPACETAR_THEME", "nord")
    assert wardrobe()[1] == "nord"
    assert wardrobe("gruvbox")[1] == "gruvbox"


@pytest.mark.parametrize(
    "config",
    [
        "theme = ",
        'colour = "red"',
        'theme = "missing"',
        "themes = 3",
        '[themes.mine]\nink = "#000000"',
        '[themes.mine]\nink = "black"\naccent = "#111111"\n'
        'text = "#FFFFFF"\nmuted = "#222222"',
    ],
)
def test_badconfig(tmp_path, config):
    """
    Mistakes in the config file are pointed out.
    """

    path = tmp_path / "spacetar" / "spacetar.toml"
    path.parent.mkdir()
    path.write_text(config, encoding="utf-8")
    with pytest.raises(SpacetarError, match="ABORT"):
        wardrobe()


def test_command(capsys):
    """
    `spacetar themes` lists them all.
    """

    with pytest.raises(SystemExit) as done:
        main(["themes"])
    assert not done.value.code
    out = capsys.readouterr().out
    assert all(name in out for name in THEMES)
    assert "spacetar (in use)" in out
