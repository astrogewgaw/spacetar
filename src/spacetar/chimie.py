"""
Just enough chemistry: parsing formulas, and what follows from them.
"""

import re
from functools import lru_cache

import pyparsing as pyp

from spacetar.errors import ParseError

# The elements, in order of atomic number.
symbols = (
    "H",
    "He",
    "Li",
    "Be",
    "B",
    "C",
    "N",
    "O",
    "F",
    "Ne",
    "Na",
    "Mg",
    "Al",
    "Si",
    "P",
    "S",
    "Cl",
    "Ar",
    "K",
    "Ca",
    "Sc",
    "Ti",
    "V",
    "Cr",
    "Mn",
    "Fe",
    "Co",
    "Ni",
    "Cu",
    "Zn",
    "Ga",
    "Ge",
    "As",
    "Se",
    "Br",
    "Kr",
    "Rb",
    "Sr",
    "Y",
    "Zr",
    "Nb",
    "Mo",
    "Tc",
    "Ru",
    "Rh",
    "Pd",
    "Ag",
    "Cd",
    "In",
    "Sn",
    "Sb",
    "Te",
    "I",
    "Xe",
    "Cs",
    "Ba",
    "La",
    "Ce",
    "Pr",
    "Nd",
    "Pm",
    "Sm",
    "Eu",
    "Gd",
    "Tb",
    "Dy",
    "Ho",
    "Er",
    "Tm",
    "Yb",
    "Lu",
    "Hf",
    "Ta",
    "W",
    "Re",
    "Os",
    "Ir",
    "Pt",
    "Au",
    "Hg",
    "Tl",
    "Pb",
    "Bi",
    "Po",
    "At",
    "Rn",
    "Fr",
    "Ra",
    "Ac",
    "Th",
    "Pa",
    "U",
    "Np",
    "Pu",
    "Am",
    "Cm",
    "Bk",
    "Cf",
    "Es",
    "Fm",
    "Md",
    "No",
    "Lr",
    "Rf",
    "Db",
    "Sg",
    "Bh",
    "Hs",
    "Mt",
    "Ds",
    "Rg",
    "Cn",
    "Uut",
    "Fl",
    "Uup",
    "Lv",
    "Uus",
    "Uuo",
)

# Standard atomic weights (in a.m.u.), in the same order.
masses = (
    1.008,
    4.002602,
    6.94,
    9.0121831,
    10.81,
    12.011,
    14.007,
    15.999,
    18.998403163,
    20.1797,
    22.98976928,
    24.305,
    26.9815385,
    28.085,
    30.973761998,
    32.06,
    35.45,
    39.948,
    39.0983,
    40.078,
    44.955908,
    47.867,
    50.9415,
    51.9961,
    54.938044,
    55.845,
    58.933194,
    58.6934,
    63.546,
    65.38,
    69.723,
    72.630,
    74.921595,
    78.971,
    79.904,
    83.798,
    85.4678,
    87.62,
    88.90584,
    91.224,
    92.90637,
    95.95,
    98,
    101.07,
    102.90550,
    106.42,
    107.8682,
    112.414,
    114.818,
    118.710,
    121.760,
    127.60,
    126.90447,
    131.293,
    132.90545196,
    137.327,
    138.90547,
    140.116,
    140.90766,
    144.242,
    145,
    150.36,
    151.964,
    157.25,
    158.92535,
    162.500,
    164.93033,
    167.259,
    168.93422,
    173.045,
    174.9668,
    178.49,
    180.94788,
    183.84,
    186.207,
    190.23,
    192.217,
    195.084,
    196.966569,
    200.592,
    204.38,
    207.2,
    208.98040,
    209,
    210,
    222,
    223,
    226,
    227,
    232.0377,
    231.03588,
    238.02891,
    237,
    244,
    243,
    247,
    247,
    251,
    252,
    257,
    258,
    259,
    266,
    267,
    268,
    269,
    270,
    269,
    278,
    281,
    282,
    285,
    286,
    289,
    289,
    293,
    294,
    294,
)

ELECTRONMASS = 5.489e-4

# Looked up by symbol. Deuterium is written as an element of its own.
NUMBERS = {symbol: i + 1 for i, symbol in enumerate(symbols)} | {"D": 1}
WEIGHTS = dict(zip(symbols, masses, strict=True)) | {"D": 2.014}

# Molecules with a rarer isotope are one isotopologue in particular, so their masses come
# from single isotopes: the ones written out, and the most common ones for the rest.
COMMON = {
    "H": 1.007825,
    "D": 2.014102,
    "He": 4.002603,
    "C": 12.0,
    "N": 14.003074,
    "O": 15.994915,
    "F": 18.998403,
    "Na": 22.989769,
    "Mg": 23.985042,
    "Al": 26.981538,
    "Si": 27.976927,
    "P": 30.973762,
    "S": 31.972071,
    "Cl": 34.968853,
    "Ar": 39.962383,
    "K": 38.963706,
    "Ca": 39.962591,
    "Ti": 47.947941,
    "V": 50.943957,
    "Cr": 51.940505,
    "Fe": 55.934936,
}
RARE = {
    "13C": 13.003355,
    "15N": 15.000109,
    "17O": 16.999132,
    "18O": 17.999160,
    "25Mg": 24.985837,
    "26Mg": 25.982593,
    "26Al": 25.986892,
    "29Si": 28.976495,
    "30Si": 29.973770,
    "33S": 32.971459,
    "34S": 33.967867,
    "36S": 35.967081,
    "36Ar": 35.967545,
    "38Ar": 37.962732,
    "37Cl": 36.965903,
}

SUBS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
SUPS = str.maketrans("+-0123456789", "⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
PLAIN = str.maketrans("₀₁₂₃₄₅₆₇₈₉⁺⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789+-0123456789")

# Isotopes are kept as [13C], but can also be written as ¹³C, or 13C at the start.
RAISED = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹]+)([A-Z][a-z]?)")
LEADING = re.compile(r"^(\d+)([A-Z][a-z]?)")
ISOTOPE = re.compile(r"\[(\d+)([A-Z][a-z]?)\]")

# Prefixes that tell isomers apart: cyclic, linear, iso, normal, and so on.
PREFIXES = re.compile(
    r"^((?:[clintsomgEZ]|cis|trans|syn|anti|gauche|aGg'|\d(?:,\d)*)-)+"
)

# Bonds may be written out, as in CH2=CH-CH=NH. They make no difference here.
BONDS = re.compile(r"[=≡]|-(?=[A-Z(])")

ELEMENT = r"""
    A[cglmrstu]|
    B[aehikr]?|
    C[adeflmorsu]?|
    D[bsy]?|
    E[rsu]|
    F[emr]?|
    G[ade]|
    H[efgos]?|
    I[nr]?|
    Kr?|
    L[airu]|
    M[dgnot]|
    N[abdeiop]?|
    Os?|
    P[abdmortu]?|
    R[abefghnu]|
    S[bcegimnr]?|
    T[abcehilm]|
    Uu[bhopqst]|U|V|W|Xe|Yb?|Z[nr]
"""


@lru_cache(maxsize=1)
def parser() -> pyp.ParserElement:
    """
    The grammar for a formula without its prefix or charge, e.g. (CH3)2CO.
    """

    lpar, rpar = pyp.Suppress("("), pyp.Suppress(")")
    integer = pyp.Word(pyp.nums).set_parse_action(lambda t: int(str(t[0])))
    element = pyp.Regex(ELEMENT, flags=re.VERBOSE)
    isotope = pyp.Regex(ISOTOPE).set_parse_action(lambda t: str(t[0])[1:-1])
    formula = pyp.Forward()
    unit = isotope | element | pyp.Group(lpar + formula + rpar)
    formula <<= pyp.OneOrMore(pyp.Group(unit + pyp.Optional(integer, default=1)))
    return formula


def partition(formula: str) -> tuple[str, str, str]:
    """
    Split a formula into its prefix, its atoms and its charge: "c-C3H2+" gives
    ("c-", "C3H2", "+"). Isotopes come out in brackets: "¹³CO" gives "[13C]O".
    """

    formula = RAISED.sub(r"[\1\2]", formula).translate(PLAIN).strip()
    match = PREFIXES.match(formula)
    prefix = match.group(0) if match else ""
    body = BONDS.sub("", formula[len(prefix) :])
    body = LEADING.sub(r"[\1\2]", body)
    match = re.fullmatch(r"([^+-]+)([+-]\d*)?", body)
    if match is None:
        raise ParseError(f"CANNOT PARSE THE FORMULA {formula!r}. ABORT.")
    return prefix, match.group(1), match.group(2) or ""


def count(tokens, times: int = 1) -> dict[str, int]:
    """
    Count the atoms in parsed tokens, multiplying out any brackets.
    """

    atoms: dict[str, int] = {}
    for unit, number in tokens:
        inner = {unit: 1} if isinstance(unit, str) else count(unit)
        for symbol, n in inner.items():
            atoms[symbol] = atoms.get(symbol, 0) + n * number * times
    return atoms


@lru_cache(maxsize=4096)
def parse(formula: str) -> tuple[tuple[tuple[str, int], ...], int]:
    """
    The atoms and the charge of a formula. Cached, since it is asked for often.
    """

    _, stoich, charge = partition(formula)
    try:
        atoms = count(parser().parse_string(stoich, parse_all=True))
    except pyp.ParseException as err:
        raise ParseError(f"CANNOT PARSE THE FORMULA {formula!r}. ABORT.") from err
    if unknown := [k for k in atoms if k[0].isdigit() and k not in RARE]:
        raise ParseError(f"NO ISOTOPE CALLED {unknown[0]}. ABORT.")
    sign = {"": 0, "+": 1, "-": -1}[charge[:1]]
    return tuple(atoms.items()), sign * int(charge[1:] or 1)


def isotopes(formula: str) -> dict[str, int]:
    """
    How many atoms of each kind a formula has, with isotopes apart: "H[13C]CH" gives
    {"H": 2, "13C": 1, "C": 1}.
    """

    return dict(parse(formula)[0])


def composition(formula: str) -> dict[str, int]:
    """
    How many atoms of each element a formula has: "C2H5OH" gives
    {"C": 2, "H": 6, "O": 1}. Of the isotopes, only deuterium is told apart.
    """

    atoms: dict[str, int] = {}
    for kind, n in isotopes(formula).items():
        symbol = kind.lstrip("0123456789")
        atoms[symbol] = atoms.get(symbol, 0) + n
    return atoms


def charge(formula: str) -> int:
    """
    The charge of a formula: 1 for "HCO+", -1 for "C6H-".
    """

    return parse(formula)[1]


def mass(formula: str) -> float:
    """
    The molecular mass of a formula, in a.m.u., less any missing electrons. It is an
    average over the isotopes there are, unless the formula names one.
    """

    atoms, q = parse(formula)
    named = any(kind == "D" or kind in RARE for kind, _ in atoms)
    weights = WEIGHTS | COMMON | RARE if named else WEIGHTS
    total = sum(weights[kind] * n for kind, n in atoms)
    return total - q * ELECTRONMASS


def electrons(formula: str) -> int:
    """
    How many electrons a formula has.
    """

    atoms = composition(formula)
    return sum(NUMBERS[symbol] * n for symbol, n in atoms.items()) - charge(formula)


def pretty(formula: str) -> str:
    """
    A formula with proper subscripts and superscripts: "HCO+" gives "HCO⁺".
    Anything that isn't a formula is returned as it is.
    """

    try:
        prefix, stoich, q = partition(formula)
    except ParseError:
        return formula
    stoich = ISOTOPE.sub(lambda m: m.group(1).translate(SUPS) + m.group(2), stoich)
    return prefix + stoich.translate(SUBS) + q.translate(SUPS)


def plain(text: str) -> str:
    """
    Undo `pretty`, so that C₂H₅OH and C2H5OH are the same thing to a search, and so are
    [13C]O, ¹³CO and 13CO.
    """

    return ISOTOPE.sub(r"\1\2", text).translate(PLAIN)


__all__ = [
    "charge",
    "composition",
    "electrons",
    "isotopes",
    "mass",
    "masses",
    "plain",
    "pretty",
    "symbols",
]
