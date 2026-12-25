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
    print(detection.environment.title, detection.year, detection.isotopologue)
```

`molecule.year` is the year it was first detected outside the Solar System. For those
only known from comets, it is the year they were first detected in one.

A molecule also has a `smiles`, links to its `spectra` in CDMS, JPL and HITRAN, and
`draw()`, which gives you a picture of its structure if RDKit is installed.

## Your own queries

The database is SQLite, with [SQLModel](https://sqlmodel.tiangolo.com) on top:

```python
from sqlmodel import Session, select

from spacetar.database import engine
from spacetar.models import Molecule

with Session(engine()) as session:
    rings = session.exec(select(Molecule).where(Molecule.cyclic)).all()
```
