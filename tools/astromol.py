"""
Reading Brett McGuire's astromol, the living version of his census of molecules in space:
https://github.com/bmcguir2/astromol.

Its data is written as Python. It is only parsed here, never run.
"""

import ast
import re

import bibtexparser
import citations
from fetch import ASTROMOLURL, fetch

BIBS = ("exgal", "exo", "ice", "ppd")


def value(node: ast.expr):
    """
    What an expression stands for: a literal, a variable's name, or, for a call such as
    Molecule(...), a dictionary of its arguments.
    """

    match node:
        case ast.Name():
            return node.id
        case ast.List() | ast.Tuple():
            return [value(x) for x in node.elts]
        case ast.Call():
            return {k.arg: value(k.value) for k in node.keywords}
        case ast.Dict():
            return None
        case _:
            return ast.literal_eval(node)


def calls(source: str) -> dict[str, dict]:
    """
    Everything a file creates by calling a class, by the name of the variable.
    """

    return {
        node.targets[0].id: value(node.value)
        for node in ast.parse(source).body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and isinstance(node.value, ast.Call)
    }


def bibliography() -> list[dict]:
    """
    The papers in astromol's BibTeX files.
    """

    found = {}
    for name in BIBS:
        source = fetch(f"{ASTROMOLURL}/bibtex/{name}_refs.bib", f"astromol/{name}.bib")
        parser = bibtexparser.bparser.BibTexParser(common_strings=True)
        for entry in bibtexparser.loads(source, parser).entries:
            found[entry["ID"]] = {
                "authors": [
                    plain(a) for a in re.split(r"\s+and\s+", entry.get("author", ""))
                ],
                "title": plain(entry.get("title", "")),
                "year": int(entry["year"]),
                "journal": None,
                "volume": entry.get("volume"),
                "page": re.split(r"-+", entry.get("pages", ""))[0] or None,
                "doi": entry.get("doi"),
                "bibcode": entry["ID"] if citations.frombibcode(entry["ID"]) else None,
            }
    return list(found.values())


def plain(tex: str) -> str:
    """
    LaTeX as plain text, as far as names and titles need it.
    """

    from bibtexparser.latexenc import latex_to_unicode

    text = latex_to_unicode(" ".join(tex.split()))
    text = re.sub(r"\\(?:math)?(?:rm|it|sc|bf)\b|\\|\$|~", " ", text)
    text = re.sub(r"[{}]", "", text)
    return " ".join(re.sub(r"\s*([_^])\s*", r"\1", text).replace("_", "").split())


def load() -> tuple[dict, dict, dict]:
    """
    Astromol's molecules, sources and telescopes, by the names of their variables.
    """

    return tuple(
        calls(fetch(f"{ASTROMOLURL}/{name}.py", f"astromol/{name}.py"))
        for name in ("molecules", "sources", "telescopes")
    )
