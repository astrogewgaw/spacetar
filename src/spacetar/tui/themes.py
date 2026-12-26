"""
The colours the TUI comes in.

A theme is made of four colours, as in koshka. Pick one with `--theme`, or with
`SPACETAR_THEME`, or in the config file, which can also have themes of your own:

    theme = "mine"

    [themes.mine]
    ink = "#0B0D1A"
    accent = "#6C4BC9"
    text = "#E6E4F5"
    muted = "#33365A"
"""

import os
import re
import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from textual.theme import Theme

from spacetar.errors import SpacetarError


@dataclass(frozen=True)
class Palette:
    """
    The four colours of a theme.
    """

    ink: str  # The background, and the text on the status bar.
    accent: str  # The title, the active tab and the selected row.
    text: str  # Everything you read.
    muted: str  # Inactive tabs and quiet borders.

    @property
    def dark(self) -> bool:
        """
        Is the background darker than the text?
        """

        return brightness(self.ink) < brightness(self.text)

    def theme(self, name: str) -> Theme:
        """
        The palette as Textual wants it.
        """

        return Theme(
            name=name,
            primary=self.accent,
            secondary=self.muted,
            accent=self.accent,
            foreground=self.text,
            background=self.ink,
            surface=self.ink,
            panel=self.muted,
            dark=self.dark,
            variables={
                "block-cursor-foreground": self.text,
                "block-cursor-background": self.accent,
                "border": self.text,
                "input-cursor-background": self.text,
                "input-cursor-foreground": self.ink,
                "footer-key-foreground": self.text,
            },
        )


# The first is the default. Those from koshka have names of well-known palettes.
THEMES = {
    "spacetar": Palette("#0B0D1A", "#6C4BC9", "#E6E4F5", "#33365A"),
    "spacetar-light": Palette("#F7F6FD", "#BFAEF2", "#221D3F", "#D6D3EA"),
    "gruvbox": Palette("#282828", "#CC241D", "#EBDBB2", "#504945"),
    "gruvbox-light": Palette("#FBF1C7", "#FABD2F", "#3C3836", "#D5C4A1"),
    "nord": Palette("#2E3440", "#5E81AC", "#ECEFF4", "#434C5E"),
    "nord-light": Palette("#ECEFF4", "#88C0D0", "#2E3440", "#D8DEE9"),
    "catppuccin": Palette("#1E1E2E", "#8839EF", "#CDD6F4", "#45475A"),
    "catppuccin-light": Palette("#EFF1F5", "#CBA6F7", "#4C4F69", "#CCD0DA"),
    "dracula": Palette("#282A36", "#644AC9", "#F8F8F2", "#44475A"),
    "tokyo-night": Palette("#1A1B26", "#3D59A1", "#C0CAF5", "#3B4261"),
    "tokyo-night-light": Palette("#E1E2E7", "#B7C1E3", "#343B58", "#C4C8DA"),
    "solarized": Palette("#002B36", "#DC322F", "#EEE8D5", "#073642"),
    "solarized-light": Palette("#FDF6E3", "#B58900", "#073642", "#EEE8D5"),
    "rose-pine": Palette("#191724", "#31748F", "#E0DEF4", "#26233A"),
    "rose-pine-light": Palette("#FAF4ED", "#EBBCBA", "#575279", "#DFDAD9"),
    "kanagawa": Palette("#1F1F28", "#2D4F67", "#DCD7BA", "#363646"),
    "kanagawa-light": Palette("#F2ECBC", "#B5CBD2", "#545464", "#E4D794"),
}


def brightness(colour: str) -> float:
    """
    How bright a "#RRGGBB" colour looks, from 0 to 255.
    """

    red, green, blue = (int(colour[i : i + 2], 16) for i in (1, 3, 5))
    return 0.299 * red + 0.587 * green + 0.114 * blue


def configpath() -> Path:
    """
    Where the config file lives.
    """

    home = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(home) / "spacetar" / "spacetar.toml"


def recipe(name: str, colours: object) -> Palette:
    """
    A palette from the config file.
    """

    wanted = [f.name for f in fields(Palette)]
    if not isinstance(colours, dict) or set(colours) != set(wanted):
        raise SpacetarError(f"THEME {name!r} NEEDS {', '.join(wanted)}. ABORT.")
    for key, colour in colours.items():
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(colour)):
            raise SpacetarError(
                f"{key} IN THEME {name!r} IS {colour!r}, NOT #RRGGBB. ABORT."
            )
    return Palette(**colours)


def wardrobe(want: str | None = None) -> tuple[dict[str, Palette], str]:
    """
    Every theme there is, and the name of the one to use: `want`, or else the one in
    `SPACETAR_THEME`, or else the config file's, or else the default.
    """

    themes, path, config = dict(THEMES), configpath(), {}
    if path.exists():
        try:
            config = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as err:
            raise SpacetarError(f"COULD NOT READ {path}: {err}. ABORT.") from err
    odd = set(config) - {"theme", "themes"}
    if odd:
        raise SpacetarError(f"{path} HAS UNKNOWN KEYS: {', '.join(odd)}. ABORT.")
    mine = config.get("themes", {})
    if not isinstance(mine, dict):
        raise SpacetarError(f"themes IN {path} MUST BE A TABLE. ABORT.")
    themes |= {name: recipe(name, colours) for name, colours in mine.items()}
    name = want or os.environ.get("SPACETAR_THEME") or config.get("theme")
    name = name or next(iter(THEMES))
    if name not in themes:
        raise SpacetarError(
            f"NO THEME CALLED {name!r}: TRY {', '.join(themes)}. ABORT."
        )
    return themes, name


__all__ = ["THEMES", "Palette", "configpath", "wardrobe"]
