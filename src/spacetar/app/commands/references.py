"""
`spacetar references`
"""

from spacetar.app.commands.molecules import Pair


def references(
    title: str | None = None,
    *,
    like: bool = False,
    author: str | None = None,
    year: Pair = None,
    bibcode: str | None = None,
    molecule: str | None = None,
    json: bool = False,
    bibtex: bool = False,
    pager: bool = True,
) -> None:
    """
    Search for the papers behind the detections, oldest first.

    Parameters
    ----------
    title
        The paper's title, or its citation.
    like
        Match any part of the text, not just all of it.
    author
        Someone who wrote it, such as McGuire.
    year
        The year it came out, or a range.
    bibcode
        Its bibcode on ADS.
    molecule
        A molecule it is about, by name or formula.
    json
        Print full records as JSON.
    bibtex
        Print BibTeX entries.
    pager
        Show the results in a pager.
    """

    from spacetar import search
    from spacetar.app.show import show
    from spacetar.database import library

    found = search.references(
        title, like=like, author=author, year=year, bibcode=bibcode, molecule=molecule
    )
    if bibtex:
        print("\n\n".join(r.bibtex for r in found))
        return
    show(found, len(library().references), json, pager)


__all__ = ["references"]
