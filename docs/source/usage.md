# In the terminal

## Browsing

Run `spacetar` by itself to open the terminal interface. There is one tab for
everything, and one each for molecules, sources, telescopes and references.

| Key | What it does |
|---|---|
| `Tab`, `Shift+Tab` | Go to the next or the previous tab |
| `Ctrl+F` or `/` | Search every tab at once |
| `Enter` | Open a record, or go from the search box to the results |
| `Esc` | Clear the search, or go back |
| `Ctrl+S` | Save the full records on this tab to `spacetar.json` |
| `Ctrl+T` | Next theme |
| `?` | Show every key |
| `q` | Quit |

You can search for names, formulas, places, telescopes, authors and years. If you type
several words, all of them have to match. `C2H5OH` and `CH3CH2OH` find the same thing.

An open record lists what it is linked to, so you can go from a molecule to a source,
and from there to everything else that was found in it. `Ctrl+S` never overwrites a file;
it picks a new name.

## Themes

`spacetar themes` lists the themes. Pick one with `--theme`, with the `SPACETAR_THEME`
environment variable, or in `~/.config/spacetar/spacetar.toml`, where you can also make
your own:

```toml
theme = "mine"

[themes.mine]
ink = "#0B0D1A"     # The background
accent = "#6C4BC9"  # The active tab and the selected row
text = "#E6E4F5"    # Everything you read
muted = "#33365A"   # Inactive tabs and quiet borders
```

## Commands

For scripts and quick questions, there are commands. If they find one record, they show
all of it; otherwise, they show a table. With `--json`, you get full records as JSON.

```bash
spacetar molecules ethanol                       # By name
spacetar molecules --formula C2H5OH              # By formula, however it is written
spacetar molecules --year 1970 1975              # By year of detection
spacetar molecules --environment comet           # By where they are found
spacetar molecules --source "Sgr B2" --cyclic    # Rings in Sgr B2
spacetar molecules --status tentative            # Those we aren't sure of
spacetar molecules --isotopologues               # With isotopologues, one by one
spacetar sources "Sgr B2"
spacetar telescopes --diameter 100
spacetar references --author Snyder --bibtex
spacetar input methanol --program orca           # An input file for ORCA
```

Names have to match exactly, unless you add `--like`. Only confirmed detections are
shown unless you use `--status`. See every option with `--help`, such as
`spacetar molecules --help`.
