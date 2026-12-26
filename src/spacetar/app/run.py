"""
The entry point: `spacetar`.
"""

import sys

from cyclopts import App

from spacetar.errors import SpacetarError


def version() -> str:
    """
    The version, without importing more than needed.
    """

    from importlib.metadata import version

    return version("spacetar")


app = App(name="spacetar", help="Space molecules in your terminal!", version=version)
app["--help"].group = "Admin"
app["--version"].group = "Admin"

app.command("spacetar.app.commands.molecules:molecules", help="Search for molecules.")
app.command(
    "spacetar.app.commands.sources:sources",
    help="Search for sources, the places molecules are found in.",
)
app.command(
    "spacetar.app.commands.telescopes:telescopes", help="Search for telescopes."
)
app.command("spacetar.app.commands.references:references", help="Search for papers.")
app.command(
    "spacetar.app.commands.input:input",
    help="Write an input file for a quantum chemistry program.",
)
app.command("spacetar.app.commands.themes:themes", help="List the themes there are.")


@app.default
def default(*, theme: str | None = None) -> None:
    """
    Open the terminal interface.

    Parameters
    ----------
    theme
        The theme to use. `spacetar themes` lists them.
    """

    from spacetar.tui.app import Spacetar

    Spacetar(theme).run()


def main(tokens: list[str] | None = None) -> None:
    """
    Run the app, and complain politely when something goes wrong.
    """

    try:
        app(tokens)
    except SpacetarError as err:
        print(err, file=sys.stderr)
        sys.exit(1)


__all__ = ["app", "main"]

if __name__ == "__main__":
    main()
