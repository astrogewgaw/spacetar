"""
Fetching upstream data.
"""

import requests

# Where McGuire works on the next census. Once it is merged, this should become "main".
BRANCH = "refactor"

ASTROMOL = f"https://raw.githubusercontent.com/bmcguir2/astromol/{BRANCH}/astromol/data"
ASTROCHYMIST = "https://www.astrochymist.org"
CDMS = "https://cdms.astro.uni-koeln.de/classic/entries/"
JPL = "https://spec.jpl.nasa.gov/ftp/pub/catalog/catdir.cat"
HITRAN = "https://hitran.org/docs/molec-meta/"

AGENT = {"User-Agent": "Mozilla/5.0 (compatible; data script)"}


def fetch(url: str) -> str:
    """
    The text at a URL.
    """

    response = requests.get(url, headers=AGENT, timeout=30)
    response.raise_for_status()
    response.encoding = response.encoding or "utf-8"
    return response.text
