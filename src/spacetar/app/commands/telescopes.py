"""
`spacetar telescopes`
"""

from spacetar.app.commands.molecules import Pair


def telescopes(
    name: str | None = None,
    *,
    like: bool = False,
    kind: str | None = None,
    wavelength: str | None = None,
    diameter: Pair = None,
    built: Pair = None,
    decommissioned: Pair = None,
    detects: Pair = None,
    json: bool = False,
    pager: bool = True,
) -> None:
    """
    Search for telescopes, most molecules first.

    Parameters
    ----------
    name
        The telescope's name, long or short, such as "IRAM 30-m".
    like
        Match any part of names, not just all of them.
    kind
        What kind of telescope it is, such as "Single Dish".
    wavelength
        A band it works in: cm, mm, sub-mm, IR, Vis or UV.
    diameter
        Its diameter in metres, or a range.
    built
        The year it was built, or a range.
    decommissioned
        The year it closed, or a range.
    detects
        How many molecules it detected, or a range.
    json
        Print full records as JSON.
    pager
        Show the results in a pager.
    """

    from spacetar import search
    from spacetar.app.show import show
    from spacetar.database import library

    found = search.telescopes(
        name,
        like=like,
        kind=kind,
        wavelength=wavelength,
        diameter=diameter,
        built=built,
        decommissioned=decommissioned,
        detects=detects,
    )
    show(found, len(library().telescopes), json, pager)


__all__ = ["telescopes"]
