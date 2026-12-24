"""
Fetching upstream data. Every page is kept in `tools/cache`, so each is only asked for
once; delete the folder (or one file in it) to get fresh copies.
"""

import hashlib
import time
from pathlib import Path

import requests

CACHE = Path(__file__).parent / "cache"

# Pinned, so that the data only changes when we mean it to.
ASTROMOL = "c8b8a8d2d3e178929ca89cfc844d6fec4a72bc30"

ASTROMOLURL = f"https://raw.githubusercontent.com/bmcguir2/astromol/{ASTROMOL}/astromol"
ASTROCHYMIST = "https://www.astrochymist.org"
CDMS = "https://cdms.astro.uni-koeln.de/classic/entries/"
JPL = "https://spec.jpl.nasa.gov/ftp/pub/catalog/catdir.cat"
HITRAN = "https://hitran.org/docs/molec-meta/"

AGENT = {"User-Agent": "Mozilla/5.0 (compatible; data script)"}


def fetch(url: str, name: str | None = None, missing: bool = False) -> str:
    """
    The text at a URL, from the cache if it is there. With `missing`, a page that does
    not exist gives an empty string, and that is remembered too.
    """

    path = CACHE / (name or hashlib.sha1(url.encode()).hexdigest())
    if path.exists():
        return path.read_text(encoding="utf-8")
    time.sleep(0.2)  # Be polite.
    response = requests.get(url, headers=AGENT, timeout=20)
    if missing and response.status_code == 404:
        text = ""
    else:
        response.raise_for_status()
        response.encoding = response.encoding or "utf-8"
        text = response.text
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return text
