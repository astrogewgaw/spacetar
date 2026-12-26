"""
See what is new upstream: `just check`.

Everything that astromol, the Astrochymist and the catalogues say is boiled down to
lines, and compared with those in `seen.json`, which have been looked at already. What
differs is printed, and it is up to us to decide what to change in `src/spacetar/data`:
nothing here does that. When done, `just seen` remembers that these were looked at.
"""

import json
import sys
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import astrochymist
import astromol
import citations
import spectra
from fetch import ASTROCHYMIST, ASTROMOL, CDMS, HITRAN, JPL, fetch

SEEN = Path(__file__).parent / "seen.json"


def chymist(page: str) -> list[str]:
    """
    What one of Astrochymist's tables says, a line for each row.
    """

    lines = []
    for row in astrochymist.read(page):
        where = ", ".join(row.sources) or "no source"
        papers = "; ".join([*map(citations.cite, row.papers), *row.unread])
        name = row.name or "no name"
        lines.append(
            f"{row.formula} ({name}), {row.year}, {row.status}, {where}: {papers}"
        )
    return lines


UPSTREAM: dict[str, tuple[str, Callable[[str], list[str]]]] = {
    "astromol: molecules": (f"{ASTROMOL}/molecules.json", astromol.molecules),
    "astromol: detections": (f"{ASTROMOL}/detections.json", astromol.detections),
    "Astrochymist: ISM": (f"{ASTROCHYMIST}/astrochymist_ism.html", chymist),
    "Astrochymist: ices": (f"{ASTROCHYMIST}/astrochymist_ism_ice.html", chymist),
    "Astrochymist: comets": (f"{ASTROCHYMIST}/astrochymist_comet.html", chymist),
    "CDMS": (CDMS, spectra.cdms),
    "JPL": (JPL, spectra.jpl),
    "HITRAN": (HITRAN, spectra.hitran),
}


def read(name: str) -> list[str] | Exception:
    """
    What is upstream now, or what went wrong. Finding nothing at all means that a page
    looks different from what we expect, and not that everything in it is gone.
    """

    url, parse = UPSTREAM[name]
    try:
        found = sorted(set(parse(fetch(url))))
        return found or ValueError("nothing was found in it")
    except Exception as error:
        return error


def compare(seen: list[str], now: list[str]) -> list[str]:
    """
    What is new, after a plus, and what is gone, after a minus. Something that changed is
    both, one after the other.
    """

    new = {(line, "+") for line in set(now) - set(seen)}
    gone = {(line, "-") for line in set(seen) - set(now)}
    return [f"{sign} {line}" for line, sign in sorted(new | gone)]


def main(remember: bool = False) -> int:
    """
    Print what changed. With `remember`, it won't be printed the next time.
    """

    seen = json.loads(SEEN.read_text(encoding="utf-8")) if SEEN.exists() else {}
    with ThreadPoolExecutor() as pool:
        found = dict(zip(UPSTREAM, pool.map(read, UPSTREAM), strict=True))
    failed = False
    for name, now in found.items():
        if isinstance(now, Exception):
            failed = True
            print(f"\n{name}: could not be read ({type(now).__name__}: {now})")
            continue
        changes = compare(seen.get(name, []), now)
        print(f"\n{name}: {len(changes) or 'no'} changes")
        print("\n".join(changes), end="\n" if changes else "")
        seen[name] = now
    if remember:
        text = json.dumps(seen, indent=1, ensure_ascii=False)
        SEEN.write_text(text + "\n", encoding="utf-8")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(remember="--seen" in sys.argv))
