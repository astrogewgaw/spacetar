# The data

spacetar puts together the work of others. If you use it for a publication, please cite
them:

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

Every decision that was made along the way is listed in
[`tools/report.md`](https://github.com/astrogewgaw/spacetar/blob/main/tools/report.md).

## Structures

PubChem doesn't have many of the radicals and ions found in space. Those were drawn by
hand, and are marked with `smilesfrom = "by hand"`. A SMILES string only shows one way to
draw a molecule, so take the bonds in these with a grain of salt. All structures
have the same atoms and charge as their formulas. A few molecules, such as H₃⁺, don't
have one at all.

## Updating it

`just data` fetches everything again, if `tools/cache` is empty, and merges it. Then,
look through `tools/report.md`. Corrections go into `tools/aliases.json`,
`tools/overrides.json` and `tools/smiles.json`, never into `src/spacetar/data`, which
gets overwritten.
