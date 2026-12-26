"""
Input files for quantum chemistry packages: Gaussian, GAMESS, ORCA and Psi4.

Nothing is calculated here. The geometries are guesses to start from, made by RDKit from
the molecule's SMILES, except for diatomics whose rotational constant is known. Always
optimise them first.
"""

import math
from collections.abc import Callable, Sequence
from typing import NamedTuple

from spacetar import chimie
from spacetar.errors import SpacetarError
from spacetar.models import Molecule

SEED = 1  # So that a molecule always gets the same geometry.
ROTATIONAL = 505379.0  # h / 8π², in MHz a.m.u. Å²
STRAIGHT = 5.0  # Angles this close to 0° or 180° can't be used in a Z-matrix.

# Covalent radii in Å, for single, double and triple bonds, from Pyykkö and Atsumi 2009
# (Chem. Eur. J. 15, 186 and 12770) and Pyykkö et al. 2005 (Chem. Eur. J. 11, 3511).
RADII = {
    "H": (0.32,),
    "Li": (1.33, 1.24),
    "C": (0.75, 0.67, 0.60),
    "N": (0.71, 0.60, 0.54),
    "O": (0.63, 0.57, 0.53),
    "F": (0.64, 0.59, 0.53),
    "Na": (1.55, 1.60),
    "Mg": (1.39, 1.32, 1.27),
    "Al": (1.26, 1.13, 1.11),
    "Si": (1.16, 1.07, 1.02),
    "P": (1.11, 1.02, 0.94),
    "S": (1.03, 0.94, 0.95),
    "Cl": (0.99, 0.95, 0.93),
    "K": (1.96, 1.93),
    "Ca": (1.71, 1.47, 1.33),
    "Ti": (1.36, 1.17, 1.08),
    "V": (1.34, 1.12, 1.06),
    "Cr": (1.22, 1.11, 1.03),
    "Fe": (1.16, 1.09, 1.02),
    "Br": (1.14, 1.09, 1.10),
}
METALS = {"Li", "Na", "Mg", "Al", "K", "Ca", "Ti", "V", "Cr", "Fe"}

# GAMESS has its own names for basis sets.
GAMESSBASES = {
    "sto-3g": "GBASIS=STO NGAUSS=3",
    "6-31g": "GBASIS=N31 NGAUSS=6",
    "6-31g(d)": "GBASIS=N31 NGAUSS=6 NDFUNC=1",
    "6-31g(d,p)": "GBASIS=N31 NGAUSS=6 NDFUNC=1 NPFUNC=1",
    "6-311g(d,p)": "GBASIS=N311 NGAUSS=6 NDFUNC=1 NPFUNC=1",
    "6-311++g(d,p)": "GBASIS=N311 NGAUSS=6 NDFUNC=1 NPFUNC=1 DIFFSP=.T. DIFFS=.T.",
    **{f"cc-pv{n}z": f"GBASIS=CC{n.upper()}" for n in "dtq56"},
    **{f"aug-cc-pv{n}z": f"GBASIS=ACC{n.upper()}" for n in "dtq56"},
}


class Atom(NamedTuple):
    """
    An atom, or, if its symbol is "X", a dummy atom, and its position in Å.
    """

    symbol: str
    isotope: str | None
    xyz: tuple[float, float, float]

    @property
    def mass(self) -> float | None:
        """
        Its mass, if it is a rarer isotope.
        """

        if self.isotope is None:
            return None
        return chimie.COMMON["D"] if self.isotope == "2H" else chimie.RARE[self.isotope]


class Row(NamedTuple):
    """
    A line of a Z-matrix: an atom, and up to three earlier ones, counted from 1, with the
    distance, the angle and the dihedral to them.
    """

    atom: Atom
    refs: tuple[int, ...]
    values: tuple[float, ...]


def dot(u: Sequence[float], v: Sequence[float]) -> float:
    """
    The dot product of two vectors.
    """

    return sum(x * y for x, y in zip(u, v, strict=True))


def angle(a: Sequence[float], b: Sequence[float], c: Sequence[float]) -> float:
    """
    The angle a-b-c, in degrees.
    """

    u, v = (
        [x - y for x, y in zip(a, b, strict=True)],
        [x - y for x, y in zip(c, b, strict=True)],
    )
    cosine = dot(u, v) / (math.hypot(*u) * math.hypot(*v))
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def cross(u: Sequence[float], v: Sequence[float]) -> list[float]:
    """
    The cross product of two vectors.
    """

    return [
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    ]


def dihedral(a, b, c, d) -> float:
    """
    The dihedral angle a-b-c-d, in degrees.
    """

    u, v, w = (
        [y - x for x, y in zip(p, q, strict=True)] for p, q in ((a, b), (b, c), (c, d))
    )
    m, n = cross(u, v), cross(v, w)
    return math.degrees(math.atan2(math.hypot(*v) * dot(u, n), dot(m, n)))


def bondlength(molecule: Molecule) -> float | None:
    """
    The length of a diatomic's bond, from its rotational constant. Isotopologues use the
    constant and the masses of their parent.
    """

    known = molecule if molecule.B else (molecule.parent or molecule)
    kinds = [k for k, n in chimie.isotopes(known.formula).items() for _ in range(n)]
    masses = chimie.COMMON | chimie.RARE
    if not known.B or len(kinds) != 2 or not set(kinds) <= set(masses):
        return None
    one, two = (masses[k] for k in kinds)
    return math.sqrt(ROTATIONAL * (one + two) / (one * two * known.B))


def cage(mol) -> list[tuple[float, float, float]]:
    """
    The positions of the atoms in a fullerene, from how they are bonded: the lowest
    vibrations of the network, but for the first, trace out its shape.
    """

    import numpy as np
    from rdkit import Chem

    bonded = np.array(Chem.GetAdjacencyMatrix(mol), dtype=float)
    _, vectors = np.linalg.eigh(np.diag(bonded.sum(axis=0)) - bonded)
    points = vectors[:, 1:4]
    ends = np.argwhere(np.triu(bonded))
    lengths = np.linalg.norm(points[ends[:, 0]] - points[ends[:, 1]], axis=1)
    return [(x, y, z) for x, y, z in (points * 1.43 / lengths.mean()).tolist()]


def reach(one: str, other: str, order: float = 1) -> float:
    """
    How long a bond between two elements is.
    """

    level = min(3, max(1, round(order))) - 1
    return sum(RADII[x][min(level, len(RADII[x]) - 1)] for x in (one, other))


def relax(mol) -> None:
    """
    Improve a guess with a force field. These don't know radicals and ions well, so there
    the bonds are held at typical lengths.
    """

    from rdkit.Chem import AllChem
    from rdkit.Chem import rdForceFieldHelpers as helpers

    odd = any(a.GetNumRadicalElectrons() or a.GetFormalCharge() for a in mol.GetAtoms())
    if not odd and helpers.MMFFHasAllMoleculeParams(mol):
        AllChem.MMFFOptimizeMolecule(mol, maxIters=2000)  # type: ignore[attr-defined]
        return
    if not helpers.UFFHasAllMoleculeParams(mol):
        return
    field = helpers.UFFGetMoleculeForceField(mol)
    field.Initialize()
    triple = {
        a.GetIdx()
        for b in mol.GetBonds()
        if b.GetBondTypeAsDouble() == 3
        for a in (b.GetBeginAtom(), b.GetEndAtom())
    }
    for bond in mol.GetBonds():
        one, two = bond.GetBeginAtom(), bond.GetEndAtom()
        if bond.GetIsAromatic():
            continue
        length = reach(one.GetSymbol(), two.GetSymbol(), bond.GetBondTypeAsDouble())
        if bond.GetBondTypeAsDouble() == 1 and {one.GetIdx(), two.GetIdx()} <= triple:
            length -= 0.12  # Between triple bonds, single ones are shorter.
        field.UFFAddDistanceConstraint(
            one.GetIdx(), two.GetIdx(), False, length, length, 5000.0
        )
    field.Minimize(maxIts=2000)


def embed(mol, name: str) -> list[tuple[float, float, float]]:
    """
    Positions for the atoms of a molecule that is all in one piece.
    """

    from rdkit.Chem import AllChem

    if mol.GetNumAtoms() == 1:
        return [(0.0, 0.0, 0.0)]
    if mol.GetNumAtoms() == 2:
        bond = mol.GetBondWithIdx(0)
        one, two = (a.GetSymbol() for a in mol.GetAtoms())
        return [
            (0.0, 0.0, 0.0),
            (reach(one, two, bond.GetBondTypeAsDouble()), 0.0, 0.0),
        ]
    options = AllChem.ETKDGv3()  # type: ignore[attr-defined]
    options.randomSeed = SEED
    options.timeout = 5
    if AllChem.EmbedMolecule(mol, options) != 0:  # type: ignore[attr-defined]
        # Small, strained rings need more freedom.
        options.useRandomCoords = True
        options.useBasicKnowledge = False
        options.useExpTorsionAnglePrefs = False
        options.useMacrocycleTorsions = False
        options.ignoreSmoothingFailures = True
        if AllChem.EmbedMolecule(mol, options) != 0:  # type: ignore[attr-defined]
            raise SpacetarError(f"NO GEOMETRY COULD BE MADE FOR {name}. ABORT.")
    relax(mol)
    return [(x, y, z) for x, y, z in mol.GetConformer().GetPositions().tolist()]


def aligned(points: Sequence[Sequence[float]]) -> list[tuple[float, float, float]]:
    """
    Positions around the origin, with the longest side of the molecule along x.
    """

    import numpy as np

    centred = np.array(points) - np.mean(points, axis=0)
    _, _, axes = np.linalg.svd(centred)
    return [(x, y, z) for x, y, z in (centred @ axes.T).tolist()]


Placed = list[tuple[str, tuple[float, float, float]]]


def crowded(ion: Placed, others: Placed) -> bool:
    """
    Is an ion too close to others?
    """

    for one, here in ion:
        for two, there in others:
            # Without a metal, it is a hydrogen bond, which is longer.
            stretch = 1.0 if {one, two} & METALS else 1.5
            if math.dist(here, there) < stretch * reach(one, two):
                return True
    return False


def stack(pieces: Sequence[tuple[list[str], list]]) -> list[list]:
    """
    Put the ions of a salt side by side, as far apart as their closest atoms want.
    """

    placed: Placed = []
    out = []
    for symbols, points in pieces:
        ion = list(zip(symbols, aligned(points), strict=True))
        while crowded(ion, placed):
            ion = [(symbol, (x, y, z + 0.02)) for symbol, (x, y, z) in ion]
        placed += ion
        out.append([point for _, point in ion])
    return out


def bend(points: Sequence[Sequence[float]], names: Sequence[str]) -> list:
    """
    Fold a straight molecule by 40° at its heaviest inner atom. An optimisation that
    starts from a straight line may never leave it.
    """

    x = [p[0] for p in aligned(points)]
    inner = sorted(range(len(x)), key=x.__getitem__)[1:-1]
    middle = max(inner, key=lambda i: chimie.NUMBERS[names[i]])
    cosine, sine = math.cos(math.radians(40)), math.sin(math.radians(40))
    return [
        (r * cosine, r * sine, 0.0) if r > 0 else (r, 0.0, 0.0)
        for r in (value - x[middle] for value in x)
    ]


def straight(points: Sequence[Sequence[float]]) -> bool:
    """
    Are these all in a line?
    """

    return all(math.hypot(y, z) < 0.05 for _, y, z in aligned(points))


def geometry(molecule: Molecule) -> list[Atom]:
    """
    A geometry to start from. Needs RDKit, which `pip install spacetar[chem]` brings
    along.
    """

    if molecule.smiles is None:
        raise SpacetarError(f"NO SMILES STRING FOR {molecule.formula}. ABORT.")
    try:
        from rdkit import Chem, rdBase
    except ImportError as err:
        raise SpacetarError(
            "GEOMETRIES NEED RDKIT: pip install spacetar[chem]. ABORT."
        ) from err

    with rdBase.BlockLogs():
        mol = Chem.AddHs(Chem.MolFromSmiles(molecule.smiles))
        names = [a.GetSymbol() for a in mol.GetAtoms()]
        length = bondlength(molecule)
        indices: list = []
        parts = Chem.GetMolFrags(mol, asMols=True, fragsMolAtomMapping=indices)
        if length is not None and len(names) == 2:
            points = [(0.0, 0.0, 0.0), (0.0, 0.0, length)]
        elif molecule.fullerene:
            points = cage(mol)
        elif len(parts) == 1:
            points = embed(mol, molecule.formula)
        else:
            pieces = [
                ([a.GetSymbol() for a in p.GetAtoms()], embed(p, molecule.formula))
                for p in parts
            ]
            where = dict(
                zip(
                    (i for group in indices for i in group),
                    (p for piece in stack(pieces) for p in piece),
                    strict=True,
                )
            )
            points = [where[i] for i in range(len(names))]
    # A molecule with three different constants isn't straight, whatever RDKit thinks.
    known = molecule if molecule.B else (molecule.parent or molecule)
    if len(names) > 2 and known.A and known.C and straight(points):
        points = bend(points, names)
    return [
        Atom(
            a.GetSymbol(),
            f"{a.GetIsotope()}{a.GetSymbol()}" if a.GetIsotope() else None,
            point,
        )
        for a, point in zip(mol.GetAtoms(), points, strict=True)
    ]


def internal(atoms: Sequence[Atom]) -> list[Row]:
    """
    A geometry as a Z-matrix. If its first three atoms are in a line, as they are in a
    carbon chain, a dummy atom is put beside them, since angles of 180° have no dihedrals.
    """

    placed: list[Atom] = []
    rows: list[Row] = []

    def bent(a: Sequence[float], b: Sequence[float], c: Sequence[float]) -> bool:
        """
        Is this angle far enough from a straight line?
        """

        return a != c and STRAIGHT < angle(a, b, c) < 180 - STRAIGHT

    def put(atom: Atom) -> None:
        """
        Add an atom, from those that are nearest to it.
        """

        near = sorted(
            range(len(placed)), key=lambda i: math.dist(placed[i].xyz, atom.xyz)
        )
        if not near:
            rows.append(Row(atom, (), ()))
            placed.append(atom)
            return
        first = near[0]
        one = placed[first].xyz
        refs, values = [first], [math.dist(one, atom.xyz)]
        if len(placed) > 1:
            others = [i for i in near if i != first]
            second = next(
                (i for i in others if bent(atom.xyz, one, placed[i].xyz)), None
            )
            if second is None:
                put(beside(one, placed[others[0]].xyz))
                put(atom)
                return
            two = placed[second].xyz
            refs, values = [*refs, second], [*values, angle(atom.xyz, one, two)]
            if len(placed) > 2:
                third = next(
                    i for i in others if i != second and bent(one, two, placed[i].xyz)
                )
                refs.append(third)
                values.append(dihedral(atom.xyz, one, two, placed[third].xyz))
        rows.append(Row(atom, tuple(i + 1 for i in refs), tuple(values)))
        placed.append(atom)

    for atom in atoms:
        put(atom)
    return rows


def beside(here: Sequence[float], there: Sequence[float]) -> Atom:
    """
    A dummy atom, 1 Å from one atom, at a right angle to the line to another.
    """

    line = [y - x for x, y in zip(here, there, strict=True)]
    least = min(range(3), key=lambda i: abs(line[i]))
    across = cross(line, [float(i == least) for i in range(3)])
    size = math.hypot(*across)
    x, y, z = (h + a / size for h, a in zip(here, across, strict=True))
    return Atom("X", None, (x, y, z))


def cartesian(atoms: Sequence[Atom], label: Callable[[Atom], str]) -> str:
    """
    Atoms and their positions, a line each.
    """

    return "\n".join(
        f"{label(a):<14}" + "".join(f"{x:14.8f}" for x in a.xyz) for a in atoms
    )


def tabular(rows: Sequence[Row], label: Callable[[Atom], str]) -> str:
    """
    A Z-matrix, with each earlier atom before its value, as most programs want it.
    """

    return "\n".join(
        (
            f"{label(row.atom):<14}"
            + "".join(
                f"{i:4d}{v:13.7f}" for i, v in zip(row.refs, row.values, strict=True)
            )
        ).rstrip()
        for row in rows
    )


def heading(molecule: Molecule) -> str:
    """
    A title, in plain ASCII, since some programs read nothing else.
    """

    title = f"{molecule.name}, from spacetar: a geometry to start from"
    return chimie.plain(title).encode("ascii", "replace").decode()


def xyz(molecule: Molecule) -> str:
    """
    A geometry to start from, in the XYZ format.
    """

    atoms = geometry(molecule)
    return (
        f"{len(atoms)}\n{heading(molecule)}\n{cartesian(atoms, lambda a: a.symbol)}\n"
    )


def zmatrix(molecule: Molecule) -> str:
    """
    A geometry to start from, as a Z-matrix.
    """

    return tabular(internal(geometry(molecule)), lambda a: a.symbol) + "\n"


class Job(NamedTuple):
    """
    What to calculate.
    """

    title: str
    atoms: list[Atom]
    rows: list[Row] | None
    charge: int
    multiplicity: int
    method: str
    basis: str
    optimise: bool
    frequencies: bool

    def body(self, label: Callable[[Atom], str]) -> str:
        """
        The geometry, as Cartesian coordinates or as a Z-matrix.
        """

        if self.rows is None:
            return cartesian(self.atoms, label)
        return tabular(self.rows, label)


def gaussian(job: Job) -> str:
    """
    An input file for Gaussian.
    """

    def label(atom: Atom) -> str:
        """
        An atom, with its mass number if it is a rarer isotope.
        """

        if atom.isotope is None:
            return atom.symbol
        return f"{atom.symbol}(Iso={atom.isotope.removesuffix(atom.symbol)})"

    route = " ".join(
        ["#P", f"{job.method}/{job.basis}"]
        + ["Opt"] * job.optimise
        + ["Freq"] * job.frequencies
    )
    state = f"{job.charge} {job.multiplicity}"
    return f"{route}\n\n{job.title}\n\n{state}\n{job.body(label)}\n\n"


def orca(job: Job) -> str:
    """
    An input file for ORCA.
    """

    route = " ".join(
        ["!", job.method, job.basis]
        + ["Opt"] * job.optimise
        + ["Freq"] * job.frequencies
    )

    def mass(atom: Atom) -> str:
        """
        The mass of a rarer isotope, which goes at the end of its line.
        """

        return "" if atom.mass is None else f"  M = {atom.mass:.6f}"

    if job.rows is None:
        kind = "xyz"
        lines = [cartesian([a], lambda a: a.symbol) + mass(a) for a in job.atoms]
    else:
        kind = "int"
        lines = []
        for atom, refs, values in job.rows:
            refs = (*refs, 0, 0, 0)[:3]
            values = (*values, 0.0, 0.0, 0.0)[:3]
            symbol = "DA" if atom.symbol == "X" else atom.symbol
            line = "".join(f"{i:4d}" for i in refs)
            line += "".join(f"{v:13.7f}" for v in values)
            lines.append(f"{symbol:<4}{line}{mass(atom)}")
    body = "\n".join(lines)
    return (
        f"# {job.title}\n{route}\n\n"
        f"* {kind} {job.charge} {job.multiplicity}\n{body}\n*\n"
    )


def psi4(job: Job) -> str:
    """
    An input file for Psi4.
    """

    def label(atom: Atom) -> str:
        """
        An atom, with its mass if it is a rarer isotope.
        """

        return atom.symbol + ("" if atom.mass is None else f"@{atom.mass:.6f}")

    calls = ["optimize"] * job.optimise + ["frequency"] * job.frequencies
    lines = "\n".join(f"{call}('{job.method}')" for call in calls or ["energy"])
    reference = "rhf" if job.multiplicity == 1 else "uhf"
    return (
        f"# {job.title}\nmolecule {{\n{job.charge} {job.multiplicity}\n"
        f"{job.body(label)}\nunits angstrom\n}}\n\n"
        f"set basis {job.basis}\nset reference {reference}\n\n{lines}\n"
    )


def gamess(job: Job) -> str:
    """
    An input file for GAMESS (US).
    """

    basis = GAMESSBASES.get(job.basis.lower())
    if basis is None:
        choices = ", ".join(GAMESSBASES)
        raise SpacetarError(
            f"NO GAMESS NAME KNOWN FOR {job.basis!r}: TRY {choices}. ABORT."
        )
    heavy = [(i, a.mass) for i, a in enumerate(job.atoms, 1) if a.mass is not None]
    if heavy and job.rows is not None:
        raise SpacetarError(
            "GAMESS MAY REORDER A Z-MATRIX, SO ISOTOPES NEED CARTESIANS. ABORT."
        )
    method = job.method.upper()
    level = {"HF": "", "MP2": " MPLVL=2"}.get(method, f" DFTTYP={method}")
    run = "OPTIMIZE" if job.optimise else "HESSIAN" if job.frequencies else "ENERGY"
    groups = [
        f"$CONTRL SCFTYP={'RHF' if job.multiplicity == 1 else 'UHF'}{level}",
        f" RUNTYP={run} ICHARG={job.charge} MULT={job.multiplicity}",
        f" COORD={'UNIQUE' if job.rows is None else 'ZMT'} UNITS=ANGS ISPHER=1 $END",
        f"$BASIS {basis} $END",
    ]
    if job.optimise and job.frequencies:
        groups.append("$STATPT HSSEND=.T. $END")
    if heavy:
        masses = [f" AMASS({i})={mass:.6f}" for i, mass in heavy]
        groups += ["$MASS", *masses, "$END"]
    numbers = chimie.NUMBERS

    def label(atom: Atom) -> str:
        """
        An atom's name, and, with Cartesian coordinates, its nuclear charge.
        """

        if job.rows is not None:
            return atom.symbol
        return f"{atom.symbol:<4}{numbers[atom.symbol]:.1f}"

    lines = [f" {group}" for group in groups]
    return "\n".join([*lines, " $DATA", job.title, "C1", job.body(label), " $END", ""])


PROGRAMS: dict[str, Callable[[Job], str]] = {
    "gaussian": gaussian,
    "gamess": gamess,
    "orca": orca,
    "psi4": psi4,
}
TASKS = {
    "energy": (False, False),
    "opt": (True, False),
    "freq": (False, True),
    "optfreq": (True, True),
}


def write(
    molecule: Molecule,
    program: str,
    *,
    method: str = "B3LYP",
    basis: str = "cc-pVTZ",
    task: str = "optfreq",
    multiplicity: int | None = None,
    internals: bool = False,
) -> str:
    """
    An input file for a program: "gaussian", "gamess", "orca" or "psi4".

    The method and the basis are passed on as they are, without checking that the program
    has them for every element. `task` is "energy", "opt", "freq" or "optfreq", which
    optimises the geometry first. `multiplicity` replaces the one in the database, and
    `internals` gives the geometry as a Z-matrix.
    """

    if program.lower() not in PROGRAMS:
        raise SpacetarError(
            f"NO PROGRAM CALLED {program!r}: TRY {', '.join(PROGRAMS)}. ABORT."
        )
    if task not in TASKS:
        raise SpacetarError(f"NO TASK CALLED {task!r}: TRY {', '.join(TASKS)}. ABORT.")
    spin = molecule.multiplicity if multiplicity is None else multiplicity
    if spin is None:
        raise SpacetarError(
            f"THE MULTIPLICITY OF {molecule.formula} IS NOT KNOWN: GIVE ONE. ABORT."
        )
    if spin < 1 or (spin - 1) % 2 != molecule.nelectrons % 2:
        raise SpacetarError(
            f"{molecule.formula} HAS {molecule.nelectrons} ELECTRONS, "
            f"SO ITS MULTIPLICITY CAN'T BE {spin}. ABORT."
        )
    atoms = geometry(molecule)
    optimise, frequencies = TASKS[task]
    job = Job(
        title=heading(molecule),
        atoms=atoms,
        rows=internal(atoms) if internals else None,
        charge=molecule.charge,
        multiplicity=spin,
        method=method,
        basis=basis,
        optimise=optimise,
        frequencies=frequencies,
    )
    return PROGRAMS[program.lower()](job)


__all__ = [
    "PROGRAMS",
    "TASKS",
    "Atom",
    "geometry",
    "internal",
    "write",
    "xyz",
    "zmatrix",
]
