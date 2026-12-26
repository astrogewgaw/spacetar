# Contributing

Found a mistake, or a molecule that is missing? Open an
[issue](https://github.com/astrogewgaw/spacetar/issues). To work on spacetar itself:

```bash
git clone https://github.com/astrogewgaw/spacetar.git
cd spacetar
pip install -e ".[dev]"
```

The commands are in the `justfile`, for [just](https://just.systems):

| Command | What it does |
|---|---|
| `just test` | Run the tests |
| `just lint` | Lint, check formatting, types and docstrings |
| `just db` | Rebuild the database from the JSON files |
| `just check` | See what is new in astromol, the Astrochymist and the catalogues |
| `just seen` | Mark what `just check` shows as looked at |
| `just docs` | Build these docs |
| `just gif` | Record the preview, with [VHS](https://github.com/charmbracelet/vhs) |
| `just shots` | Take the screenshots in the README, also with VHS |

Commit messages use [gitmoji](https://gitmoji.dev).
