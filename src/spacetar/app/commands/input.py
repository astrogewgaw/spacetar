"""
`spacetar input`
"""

from pathlib import Path
from typing import Literal


def input(
    molecule: str,
    *,
    program: Literal["gaussian", "gamess", "orca", "psi4", "xyz", "zmatrix"] = "xyz",
    method: str = "B3LYP",
    basis: str = "cc-pVTZ",
    task: Literal["energy", "opt", "freq", "optfreq"] = "optfreq",
    multiplicity: int | None = None,
    internals: bool = False,
    output: Path | None = None,
) -> None:
    """
    Write an input file for a quantum chemistry program. Nothing is calculated, and the
    geometry is only a guess to start from.

    Parameters
    ----------
    molecule
        The molecule's name or formula, such as ethanol or c-C3H2.
    program
        What the file is for. "xyz" and "zmatrix" give only the geometry.
    method
        The method, as the program calls it.
    basis
        The basis set.
    task
        What to calculate. "optfreq" optimises the geometry, then finds the frequencies.
    multiplicity
        The spin multiplicity, if not the one of the ground state.
    internals
        Give the geometry as a Z-matrix.
    output
        A file to save to, which must not exist yet.
    """

    from spacetar import quantum, search
    from spacetar.errors import SpacetarError

    found = search.molecules(molecule, status="any") or search.molecules(
        formula=molecule, status="any"
    )
    if len(found) != 1:
        which = ", ".join(f"{m.label} ({m.name})" for m in found) or "NOTHING"
        raise SpacetarError(
            f"{molecule!r} SHOULD BE ONE MOLECULE, BUT IS {which}. ABORT."
        )
    if program == "xyz":
        text = quantum.xyz(found[0])
    elif program == "zmatrix":
        text = quantum.zmatrix(found[0])
    else:
        text = quantum.write(
            found[0],
            program,
            method=method,
            basis=basis,
            task=task,
            multiplicity=multiplicity,
            internals=internals,
        )
    if output is None:
        print(text, end="")
        return
    try:
        with output.open("x", encoding="utf-8") as file:
            file.write(text)
    except OSError as err:
        raise SpacetarError(
            f"COULD NOT WRITE {output}: {err.strerror}. ABORT."
        ) from err


__all__ = ["input"]
