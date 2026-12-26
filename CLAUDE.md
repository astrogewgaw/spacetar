# CLAUDE.md

## What spacetar is

`spacetar` ("Space molecules in your terminal!") is a database of the molecules detected
in space, with a TUI, a CLI and a Python API. The database is its own, first merged from
astromol and the Astrochymist, and since then kept by hand.

## Layout

```
src/spacetar/
  __init__.py   public API re-exports
  errors.py     SpacetarError and subclasses; messages are ALL-CAPS and end in "ABORT."
  chimie.py     parsing formulas: composition, charge, mass, pretty, plain
  models.py     SQLModel tables; no `from __future__ import annotations` here, since it
                breaks SQLModel's relationships
  database.py   build() (JSON -> SQLite), engine() (read-only), library() (all in memory)
  quantum.py    geometries, Z-matrices and input files; needs RDKit, runs nothing
  search.py     Results, one search function per kind of record, and find() for the TUI
  display.py    rich tables and summaries, and JSON
  app/          cyclopts CLI; commands import what they need lazily, to stay fast
  tui/          Textual app: app, screens, widgets, themes, spacetar.tcss
  data/         JSON, and spacetar.db, which is built from it; both are committed
                LICENSE-astromol.txt covers what came from astromol
tools/          maintainer-only: shows what is new upstream; not in the wheel
tapes/          VHS tapes, for the README's GIF and screenshots; run from the top folder
tests/          one test_<module>.py per module
docs/source/    Sphinx (furo + MyST)
```

## Data

- `src/spacetar/data/*.json` is the master copy. Edit it, then `just db`. The database is
  never edited, and nothing upstream overwrites either.
- `just check` shows what changed in astromol (its `refactor` branch), the Astrochymist and
  the catalogues since the last `just seen`, which writes `tools/seen.json`. The two are
  equals. Upstream files are parsed, never executed.
- Read the paper before adding a detection, and take names from it. Corrections that differ
  from upstream are on purpose; `git log` says why.
- Don't match on formulas alone: isomers share them. An isomer (E/Z too) is its own
  molecule, a conformer is a note on a detection.
- An isotopologue has a `parent`, and a formula such as `[13C]O`; deuterium is just `D`. It
  counts as its parent everywhere, unless asked for.
- Brown dwarfs go under `exo`. Dust, clouds and ices get a note. Preprints under review wait.
- Tests check that the database matches the JSON, SMILES match formulas, and nothing is
  left unused.

## Conventions

- Short, lowercase, run-together names. Docstrings on everything, with the quotes on their
  own lines, tests included.
- `just test` and `just lint` before committing. Gitmoji commit messages.
- User-facing changes go into `CHANGELOG.md`, under "Unreleased".
