<div align="center">

# spacetar

<br/><br/>
<img src="./images/header.svg" alt="spacetar" align="center">
<br/><br/>

[![CI][ci-badge]][ci]
[![Docs][docs-badge]][docs]
[![Doc Coverage][interrogate-badge]][interrogate]
![License][license-badge]
[![Gitmoji][gitmoji-badge]][gitmoji]
[![Ruff][ruff-badge]][ruff]

## Space molecules 🧪 ⚗️ in your terminal 💻 !

</div>

<br/>

<div align="justify">

Outer space is cold 🥶 and vast. Since molecules often need to collide with one another with sufficient energy to form and react, scientists assumed that there could never be any molecules in space. Space was just too cold and too big for two molecules to ever encounter one another with enough energy. And then radio astronomers 📡 detected some of the first molecules in space. A realisation hit the astronomical community at large; whatever they thought they knew about chemistry in space was wrong. Thus began a completely new field: ✨ **astrochemistry** ✨. Since then, we have discovered all kinds of molecules in space: from smelly *ammonia* 🤢 to intoxicating *ethanol*, 🍻. To date, we know of more than *400 molecules* 🤯 that our telescopes have detected in space, and the number increases each year.

[**spacetar**][repo] brings them right into your terminal 💻.

Just type `spacetar`, and start exploring:

![The spacetar TUI][preview]

You can search through everything at once 🔎, open a molecule to see where it was found, and go from there to what else is in the same place, which telescope 🔭 saw it, or the papers 📜 about it.

Want to know when the *first molecule* was discovered in space 🥇 ? Or which telescope 🔭 has detected the *most number of molecules*? Or maybe you want to know where you can find the most *ethanol* 🍻 🍷 so that you know where to stock-up when we all get our warp drives 👾? You can ask from the command line ⌨️ as well:

* The *first molecule* ?

    ```bash
    spacetar molecules --environment ism
    ```

    ![Molecules Table][molecules-table]

    (*The entries are arranged by year, so the first row is the first molecule discovered between the stars!* 😁)

* Which telescope has discovered the *most molecules* ?

    ```bash
    spacetar telescopes
    ```

    ![Telescope Table][telescopes-table]

    (*The entries are arranged by the number of molecules detected, so the first row is the winner!* 😁)

* Where is all the *ethanol* ?

    ```bash
    spacetar molecules ethanol
    ```

    ![Ethanol Summary][ethanol]

    (*This displays a pretty summary for ethanol. As you can see, **Sgr B2** is the place to be. This cloud has so much ethanol in it that we could use it to supply us with beers for millions of years!* 🍻)

    You can also get to know more about **Sgr B2** by typing:

    ```bash
    spacetar sources "Sgr B2"
    ```

    ![Sgr B2 Summary][Sgr-B2]

Or from Python 🐍:

```python
import spacetar

spacetar.molecules(environment="comet", year=(1990, 2000))
```

To install it, you need Python 3.11 or newer:

```bash
pip install git+https://github.com/astrogewgaw/spacetar.git
```

Excited 😁? Check out the [**docs**][docs] for more info on how to install and use spacetar, both from within Python and from the command line. If you find this project fun, star ⭐ the [**repo**][repo] on GitHub! You can also rave about spacetar, or bring up your ideas 💡 / feature requests, in the [**discussions**][discuss] or via [**email**][me-email]. You can also make an [**issue**][issues] if run into a bug 🐛.

[**spacetar**][repo], like everything else, stands on the *shoulders of giants*. Its data was put together from [**astromol**][astromol] by [*Prof. Brett McGuire*][brett-github], which goes with his [*census of molecules*][census-paper] 📝, and from [**The Astrochymist**][astrochymist] by *D. E. Woon*. Thank you both for the wonderful work 😄 ! Structures come from [**PubChem**][pubchem], and there are links to the [**CDMS**][cdms], [**JPL**][jpl] and [**HITRAN**][hitran] catalogues. If you end up using [**spacetar**][repo] for something that might lead to a scientific publication, don't forget to cite them 👍. The docs say more about [where the data is from][data].

</div>

[data]: https://astrogewgaw.github.io/spacetar/data.html
[gitmoji]: https://gitmoji.dev
[ruff]: https://github.com/astral-sh/ruff
[me-email]: mailto:ujjwalpanda97@gmail.com
[docs]: https://astrogewgaw.github.io/spacetar/
[repo]: https://github.com/astrogewgaw/spacetar
[astromol]: https://github.com/bmcguir2/astromol
[astrochymist]: https://www.astrochymist.org
[pubchem]: https://pubchem.ncbi.nlm.nih.gov
[cdms]: https://cdms.astro.uni-koeln.de
[jpl]: https://spec.jpl.nasa.gov
[hitran]: https://hitran.org
[brett-github]: https://github.com/bmcguir2
[census-paper]: https://doi.org/10.3847/1538-4365/ac2a48
[issues]: https://github.com/astrogewgaw/spacetar/issues
[discuss]: https://github.com/astrogewgaw/spacetar/discussions
[ci]: https://github.com/astrogewgaw/spacetar/actions/workflows/ci.yml
[preview]: https://raw.githubusercontent.com/astrogewgaw/spacetar/gifs/spacetar.gif
[interrogate]: https://interrogate.readthedocs.io/en/latest
[Sgr-B2]: https://raw.githubusercontent.com/astrogewgaw/spacetar/main/images/Sgr_B2.png
[ethanol]: https://raw.githubusercontent.com/astrogewgaw/spacetar/main/images/ethanol.png
[molecules-table]: https://raw.githubusercontent.com/astrogewgaw/spacetar/main/images/molecules_table.png
[telescopes-table]: https://raw.githubusercontent.com/astrogewgaw/spacetar/main/images/telescopes_table.png
[interrogate-badge]: https://img.shields.io/badge/dynamic/xml?url=https%3A%2F%2Fraw.githubusercontent.com%2Fastrogewgaw%2Fspacetar%2Fmain%2Fimages%2Finterrogate_badge.svg&query=%2F%2F*%5B%40data-interrogate%3D%27result%27%5D&style=for-the-badge&label=doc%20coverage&color=brightgreen
[ci-badge]: https://img.shields.io/github/actions/workflow/status/astrogewgaw/spacetar/ci.yml?branch=main&style=for-the-badge&label=CI
[docs-badge]: https://img.shields.io/github/actions/workflow/status/astrogewgaw/spacetar/docs.yml?branch=main&style=for-the-badge&label=docs
[license-badge]: https://img.shields.io/github/license/astrogewgaw/spacetar?style=for-the-badge
[gitmoji-badge]: https://img.shields.io/badge/gitmoji-%20😜%20😍-FFDD67.svg?style=for-the-badge
[ruff-badge]: https://img.shields.io/badge/code%20style-ruff-261230.svg?style=for-the-badge
