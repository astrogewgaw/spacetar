# Changelog

All notable changes to spacetar are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## Unreleased

This release is a rewrite, so code that uses spacetar needs updating.

### Added

- A terminal interface, which `spacetar` opens by itself, with themes.
- Data up to 2026: 416 molecules, up from 240.
- Molecules in comets, and in more ices, disks, galaxies, exoplanets and brown dwarfs.
- `Detection`: each molecule has one for every kind of environment it is found in, with
  its own year, status, sources and papers. Tentative and disputed ones are hidden unless
  you ask for them.
- Papers, with titles, authors, bibcodes and BibTeX: `spacetar references`.
- Structures, as SMILES, and `Molecule.draw()`.
- Links to CDMS, JPL and HITRAN.
- Isotopologues, as molecules with a `parent`: `--isotopologues`.
- Input files for Gaussian, GAMESS, ORCA and Psi4: `spacetar input`.
- `Source.coordinates`, as an Astropy `SkyCoord`, and links to telescopes' websites.
- `--json`, `--author`, `--environment` and `--status`.

### Changed

- Python 3.11 or newer is required.
- Searching is done with `spacetar.molecules`, `sources`, `telescopes` and `references`.
- Ranges are given as two numbers, such as `--year 1970 1975`.
- Formulas can be written in any way: `C2H5OH` finds CH3CH2OH.

### Removed

- `spacetar usage`. Use `--help`.

### Fixed

- NH3D+ was read as NH3+.
- Searches left out molecules without a source, telescope or band.
- The database could not be rebuilt from its JSON files.
