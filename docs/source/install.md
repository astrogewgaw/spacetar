# Installing

spacetar needs Python 3.11 or newer. It isn't on PyPI yet, so install it from GitHub:

```bash
pip install git+https://github.com/astrogewgaw/spacetar.git
```

To draw structures, install it with [RDKit](https://www.rdkit.org) as well:

```bash
pip install "spacetar[chem] @ git+https://github.com/astrogewgaw/spacetar.git"
```

Check that it works with:

```bash
spacetar --version
```
