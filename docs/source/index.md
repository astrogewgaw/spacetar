# spacetar

**Space molecules in your terminal!** A database of the molecules detected in space,
with the places they were found in, the telescopes that saw them, and the papers about
them. Browse it in a terminal interface, search it from the command line, or use it
from Python.

```python
import spacetar

ethanol = spacetar.molecules(name="ethanol")[0]
ethanol.year                          # 1975
[s.name for s in ethanol.sources]     # Sgr B2, and more
```

```{toctree}
:maxdepth: 2
:caption: Contents

install
usage
python
data
naming
contributing
api
changelog
```
