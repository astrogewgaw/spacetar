"""
The app itself.
"""

from typing import ClassVar

from textual.app import App
from textual.binding import Binding, BindingType

from spacetar.tui.screens import MainScreen
from spacetar.tui.themes import wardrobe


class Spacetar(App):
    """
    Space molecules in your terminal!
    """

    TITLE = "spacetar"
    CSS_PATH = "spacetar.tcss"
    ENABLE_COMMAND_PALETTE = False
    HORIZONTAL_BREAKPOINTS: ClassVar = [(0, "-narrow"), (100, "-wide")]
    VERTICAL_BREAKPOINTS: ClassVar = [(0, "-short"), (30, "-tall")]
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("ctrl+t", "nexttheme", "Next theme", priority=True),
    ]

    def __init__(self, theme: str | None = None) -> None:
        # Before anything else, since it complains about themes that don't exist.
        self.palettes, chosen = wardrobe(theme)
        super().__init__()
        for name, palette in self.palettes.items():
            self.register_theme(palette.theme(name))
        self.theme = chosen

    def on_mount(self) -> None:
        """
        Open the main screen.
        """

        self.push_screen(MainScreen())

    def action_nexttheme(self) -> None:
        """
        Put the next theme on.
        """

        names = list(self.palettes)
        self.theme = names[(names.index(self.theme) + 1) % len(names)]
        if isinstance(self.screen, MainScreen):
            self.screen.say(f"Theme: {self.theme}")


__all__ = ["Spacetar"]
