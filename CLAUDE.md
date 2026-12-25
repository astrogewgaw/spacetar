# CLAUDE.md

## What spacetar is

`spacetar` ("Space molecules in your terminal!") is a database of the molecules detected
in space, with a TUI, a CLI and a Python API. The data is merged from astromol and the
Astrochymist.

## Layout

```
src/spacetar/
  __init__.py   public API re-exports
  errors.py     SpacetarError and subclasses; messages are ALL-CAPS and end in "ABORT."
  chimie.py     parsing formulas: composition, charge, mass, pretty, plain
  models.py     SQLModel tables; no `from __future__ import annotations` here, since it
                breaks SQLModel's relationships
  database.py   build() (JSON -> SQLite), engine() (read-only), library() (all in memory)
  search.py     Results, one search function per kind of record, and find() for the TUI
  display.py    rich tables and summaries, and JSON
  app/          cyclopts CLI; commands import what they need lazily, to stay fast
  tui/          Textual app: app, screens, widgets, themes, spacetar.tcss
  data/         JSON, and spacetar.db, which is built from it; both are committed
tools/          maintainer-only: fetches and merges the upstream data; not in the wheel
tests/          one test_<module>.py per module
docs/source/    Sphinx (furo + MyST)
```

## Data

- Never edit `src/spacetar/data` by hand; `just data` overwrites it. Corrections go into
  `tools/aliases.json` (which upstream row is which molecule or source, and catalogue
  entries), `tools/overrides.json` (fields) and `tools/smiles.json` (structures).
- After a merge, read `tools/report.md`. Nothing should be dropped without being listed.
- `tools/cache` holds the downloads, and is not committed. Upstream files are parsed, never
  executed; astromol's Python goes through `ast`, at a pinned commit.
- Don't match on formulas alone: isomers share them.
- A dispute on the Astrochymist wins over astromol. "Tentative" there doesn't, since it
  labels the first paper and astromol cites the later ones.
- Tests check that the database matches the JSON, and SMILES match formulas.

## Conventions

- Short, lowercase, run-together names. Docstrings on everything, with the quotes on their
  own lines, tests included.
- `just test` and `just lint` before committing. Gitmoji commit messages.
- User-facing changes go into `CHANGELOG.md`, under "Unreleased".
