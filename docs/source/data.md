# The data

spacetar has its own database, which was put together from the work of others, and is
kept up to date and corrected by hand. If you use it for a publication, please cite them:

- **[astromol](https://github.com/bmcguir2/astromol)**, by Brett McGuire, which goes with
  the [census of molecules](https://doi.org/10.3847/1538-4365/ac2a48). Most of the
  constants, telescopes, sources and laboratory work come from here.
- **[The Astrochymist](https://www.astrochymist.org)**, by D. E. Woon. The comets, the
  newest detections, and the titles and authors of papers come from here.
- **[PubChem](https://pubchem.ncbi.nlm.nih.gov)**, for most of the structures.
- **[CDMS](https://cdms.astro.uni-koeln.de)**, **[JPL](https://spec.jpl.nasa.gov)** and
  **[HITRAN](https://hitran.org)**, which spacetar links to.

## Where they disagree

- If a detection is disputed on the Astrochymist, it is disputed here too.
- If it is tentative there, but confirmed in astromol, it is confirmed here, since
  astromol cites the later papers.
- What is marked as a non-detection is left out.
- An isomer is its own molecule. A conformer isn't.

- If one of them has a mistake, such as a wrong name or constant, it is corrected here.
- Brown dwarfs are counted with exoplanets. Dust, clouds and ices count too, with a note.
- What has only been in a preprint that is still under review has to wait.

The decisions made when they were first put together are listed in
[`tools/report.md`](https://github.com/astrogewgaw/spacetar/blob/main/tools/report.md).
Each record has an `origin`, which says where it came from.

## Structures

PubChem doesn't have many of the radicals and ions found in space. Those were drawn by
hand, and are marked with `smilesfrom = "by hand"`. A SMILES string only shows one way to
draw a molecule, so take the bonds in these with a grain of salt. All structures
have the same atoms and charge as their formulas. A few molecules, such as H₃⁺, don't
have one at all.

## Updating it

`just check` shows what changed in astromol, the Astrochymist and the catalogues since the
last time, a line at a time. It doesn't change anything here. For what is worth adding:

1. Read the paper.
2. Edit the JSON files in `src/spacetar/data`, and the date in `meta.json`.
3. Run `just db`, which rebuilds the database, and `just test`.
4. Run `just seen`, so that `just check` won't show the same things again, and commit
   `tools/seen.json` as well.

astromol's data is used under the
[MIT license](https://github.com/astrogewgaw/spacetar/blob/main/src/spacetar/data/LICENSE-astromol.txt).
