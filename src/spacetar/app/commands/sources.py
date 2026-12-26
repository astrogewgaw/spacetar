"""
`spacetar sources`
"""

from typing import Literal

from spacetar.app.commands.molecules import Pair


def sources(
    name: str | None = None,
    *,
    like: bool = False,
    kind: str | None = None,
    environment: Literal["ism", "exgal", "exo", "comet"] | None = None,
    detects: Pair = None,
    json: bool = False,
    pager: bool = True,
) -> None:
    """
    Search for the places molecules are found in, most molecules first.

    Parameters
    ----------
    name
        The source's name, such as "Sgr B2".
    like
        Match any part of names, not just all of them.
    kind
        What kind of source it is, such as "Dark Cloud".
    environment
        Whether it is in the ISM, another galaxy, an exoplanet or a comet.
    detects
        How many molecules were detected in it, or a range.
    json
        Print full records as JSON.
    pager
        Show the results in a pager.
    """

    from spacetar import search
    from spacetar.app.show import show
    from spacetar.database import library

    found = search.sources(
        name, like=like, kind=kind, environment=environment, detects=detects
    )
    show(found, len(library().sources), json, pager)


__all__ = ["sources"]
