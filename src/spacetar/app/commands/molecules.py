"""
`spacetar molecules`
"""

from typing import Annotated, Literal

from cyclopts import Parameter

Pair = Annotated[list[float] | None, Parameter(consume_multiple=True, negative="")]
Flag = Annotated[bool | None, Parameter(show_default=False)]


def molecules(
    name: str | None = None,
    *,
    formula: str | None = None,
    like: bool = False,
    year: Pair = None,
    environment: Literal["ism", "ice", "ppd", "exgal", "exo", "comet"] | None = None,
    status: Literal["confirmed", "tentative", "disputed", "any"] = "confirmed",
    source: str | None = None,
    telescope: str | None = None,
    wavelength: str | None = None,
    author: str | None = None,
    natoms: Pair = None,
    mass: Pair = None,
    neutral: Flag = None,
    cation: Flag = None,
    anion: Flag = None,
    radical: Flag = None,
    cyclic: Flag = None,
    fullerene: Flag = None,
    pah: Flag = None,
    isotopologues: bool = False,
    json: bool = False,
    pager: bool = True,
) -> None:
    """
    Search for molecules, oldest detection first.

    Parameters
    ----------
    name
        The molecule's name, such as ethanol.
    formula
        Its formula, such as C2H5OH.
    like
        Match any part of names, not just all of them.
    year
        The year it was first detected, or the first and last of a range.
    environment
        Where it is found.
    status
        How sure its detection is.
    source
        Somewhere it is found, such as "Sgr B2".
    telescope
        A telescope that detected it, such as "IRAM 30-m".
    wavelength
        A band it is detected in: cm, mm, sub-mm, IR, Vis, UV or "Mass spec.".
    author
        An author of a paper that detected it.
    natoms
        How many atoms it has, or a range.
    mass
        Its mass in a.m.u., or a range.
    neutral
        Whether it has no charge.
    cation
        Whether it has a positive charge.
    anion
        Whether it has a negative charge.
    radical
        Whether it has an odd number of electrons.
    cyclic
        Whether it has a ring.
    fullerene
        Whether it is a fullerene.
    pah
        Whether it is a polycyclic aromatic hydrocarbon.
    isotopologues
        List isotopologues by themselves as well.
    json
        Print full records as JSON.
    pager
        Show the results in a pager.
    """

    from spacetar import search
    from spacetar.app.show import show
    from spacetar.database import library

    found = search.molecules(
        name,
        formula,
        like=like,
        year=year,
        environment=environment,
        status=status,
        source=source,
        telescope=telescope,
        wavelength=wavelength,
        author=author,
        natoms=natoms,
        mass=mass,
        neutral=neutral,
        cation=cation,
        anion=anion,
        radical=radical,
        cyclic=cyclic,
        fullerene=fullerene,
        pah=pah,
        isotopologues=isotopologues,
    )
    total = sum(m.parent is None or isotopologues for m in library().molecules)
    show(found, max(total, len(found)), json, pager)


__all__ = ["molecules"]
