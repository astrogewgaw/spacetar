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

app.command("spacetar.app.commands.molecules:molecules")
app.command("spacetar.app.commands.sources:sources")
app.command("spacetar.app.commands.telescopes:telescopes")
app.command("spacetar.app.commands.references:references")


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
