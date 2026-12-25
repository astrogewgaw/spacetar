"""
`spacetar themes`
"""


def themes() -> None:
    """
    List the themes there are, and say where to add more.
    """

    from rich.console import Console
    from rich.text import Text

    from spacetar.tui.themes import configpath, wardrobe

    console = Console()
    palettes, chosen = wardrobe()
    for name, palette in palettes.items():
        line = Text()
        for colour in (palette.ink, palette.accent, palette.text, palette.muted):
            line.append("  ", style=f"on {colour}")
        line.append(f"  {name}", style="bold" if name == chosen else "")
        line.append(" (in use)" if name == chosen else "")
        console.print(line)
    console.print(f"\nAdd your own in {configpath()}", soft_wrap=True, highlight=False)


__all__ = ["themes"]
