# From Python

There is one function to search for each kind of record: {func}`spacetar.molecules`,
{func}`spacetar.sources`, {func}`spacetar.telescopes` and {func}`spacetar.references`.
They take the same options as the commands do, and only check what you ask for.

```python
import spacetar

spacetar.molecules(environment="exgal", cation=True)
spacetar.molecules(year=(1970, 1975), telescope="NRAO 36-ft")
spacetar.references(author="Snyder", like=True)
```

What you get back is a list that you can narrow down further:

```python
found = spacetar.molecules(environment="ism")
found.most("mass")              # The heaviest
found.least("year")             # The first
found.between("natoms", (2, 4)) # The small ones
found.orderby("mass", reverse=True)
```

## Molecules and detections

A molecule can be detected in several kinds of environments: `ism`, `ice`, `ppd`
(protoplanetary disks), `exgal` (extragalactic), `exo` (exoplanets) and `comet`. Each is
a detection, with its own year, status, sources, telescopes, wavelengths and papers.

```python
water = spacetar.molecules(formula="H2O")[0]
for detection in water.detections:
    print(detection.environment.title, detection.year)
```

`molecule.year` is the year it was first detected outside the Solar System. For those
only known from comets, it is the year they were first detected in one.

A molecule also has a `smiles`, links to its `spectra` in CDMS, JPL and HITRAN, and
`draw()`, which gives you a picture of its structure if RDKit is installed.

## Isotopologues

Isotopologues are molecules of their own, with a `parent`. They are part of it unless you
ask otherwise: searches find the parent, whose `within()`, `sources` and `year` include
them.

```python
water.isotopologues                          # HDO, H₂¹⁸O and H₂¹⁷O
spacetar.molecules(formula="13CO")[0].parent # carbon monoxide
spacetar.molecules(isotopologues=True)       # Everything, one by one
```

Isotopes are written as `[13C]O`, but `¹³CO` and `13CO` also work.

## Coordinates

With [Astropy](https://www.astropy.org) (`pip install spacetar[astro]`), a source's
position is a `SkyCoord`, or None if it doesn't have one:

```python
spacetar.sources("TMC-1")[0].coordinates.galactic
```

## Quantum chemistry

spacetar writes input files for Gaussian, GAMESS, ORCA and Psi4, but it doesn't run them.
This needs RDKit (`pip install spacetar[chem]`):

```python
methanol = spacetar.molecules("methanol")[0]
print(methanol.input("orca", method="B3LYP", basis="def2-TZVP", task="optfreq"))
print(methanol.zmatrix())
```

From the command line, it is `spacetar input methanol --program orca`.

- The geometry is only a guess, so optimise it first. For flexible molecules, it may not
  be the conformer that is seen in space.
- `multiplicity` is that of the ground state, and `multiplicityfrom` says how we know it:
  from CDMS, a paper, the number of electrons, or by hand, which means that it wasn't
  checked against a paper. Without one, you have to give it yourself.
- Methods and basis sets are passed on as they are. GAMESS has its own names for basis
  sets, and only some are translated.

## Your own queries

The database is SQLite, with [SQLModel](https://sqlmodel.tiangolo.com) on top:

```python
from sqlmodel import Session, select

from spacetar.database import engine
from spacetar.models import Molecule

with Session(engine()) as session:
    rings = session.exec(select(Molecule).where(Molecule.cyclic)).all()
```
