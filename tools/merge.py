"""
Merging astromol and Astrochymist into the JSON files behind the database.

- astromol has the last word on names, constants, telescopes and sources.
- Astrochymist adds papers (with titles, authors and links), ices, comets, and whatever is
  newer than astromol.
- `aliases.json` says which names mean the same thing, and `overrides.json` corrects
  mistakes. Both are kept by hand, and always win.

Everything that needs a human's eye ends up in `report.md`.
"""

import json
import re
from collections import defaultdict
from pathlib import Path

import astrochymist
import astromol
import citations
import pubchem
import spectra
from fetch import ASTROCHYMIST, ASTROMOL, fetch

from spacetar import chimie
from spacetar.database import DATA
from spacetar.errors import ParseError

HERE = Path(__file__).parent


def config(name: str) -> dict:
    """
    Read one of the files that are kept by hand.
    """

    return json.loads((HERE / f"{name}.json").read_text(encoding="utf-8"))


ALIASES, OVERRIDES = config("aliases"), config("overrides")


class Report:
    """
    Notes for whoever checks the merge.
    """

    def __init__(self):
        self.notes: dict[str, list[str]] = defaultdict(list)

    def note(self, about: str, what: str) -> None:
        """
        Write something down, once.
        """

        if what not in self.notes[about]:
            self.notes[about].append(what)

    def write(self, path: Path) -> None:
        """
        Save the notes as Markdown.
        """

        lines = ["# What to check after a merge", ""]
        lines += ["Written by `tools/merge.py`; don't edit it by hand.", ""]
        for about, notes in self.notes.items():
            lines += [f"## {about} ({len(notes)})", "", *(f"- {n}" for n in notes), ""]
        path.write_text("\n".join(lines), encoding="utf-8")


class Papers:
    """
    Every paper, once, however it was cited.
    """

    def __init__(self, report: Report):
        self.report = report
        self.records: dict[str, dict] = {}
        self.keys: dict[citations.Key, str] = {}

    def cite(self, text: str | None, origin: str = "astromol") -> list[str]:
        """
        Take in a string of citations in the census's style, and give back what each is
        called here.
        """

        text = re.sub(r"\"?\[[^\]]+\]\"?\s*", "; ", text or "")
        found = []
        for one in re.split(r";\s+|;$", text):
            one = " ".join(one.split()).strip(' ;"')
            one = OVERRIDES["citations"].get(one, one)
            if not one:
                continue
            parts = citations.fromcensus(one)
            if parts is None:
                self.report.note("Citations that could not be taken apart", one)
                year = re.search(r"\b(1[89]\d\d|20[0-3]\d)\b", one)
                parts = {"year": int(year[1])} if year else {}
            name = self.keys.get(citations.key(parts)) or one
            if name not in self.records:
                self.records[name] = {"citation": name, **parts, "origin": origin}
                if citations.key(parts):
                    self.keys[citations.key(parts)] = name
            found.append(name)
        return list(dict.fromkeys(found))

    def know(self, paper: dict) -> str | None:
        """
        What a paper is called here, if it is known.
        """

        keys = (citations.frombibcode(paper.get("bibcode")), citations.key(paper))
        return next((self.keys[k] for k in keys if k in self.keys), None)

    def enrich(self, name: str, paper: dict) -> None:
        """
        Fill in what wasn't known about a paper.
        """

        record = self.records[name]
        for k, v in paper.items():
            if v and not record.get(k):
                record[k] = v
        bib = citations.frombibcode(record.get("bibcode"))
        if bib:
            self.keys.setdefault(bib, name)

    def add(self, paper: dict, origin: str) -> str:
        """
        Take in a paper that comes with details, and give back what it is called here.
        """

        paper = dict(paper)
        bib = citations.frombibcode(paper.get("bibcode"))
        if bib and bib != citations.key(paper):
            self.report.note(
                "Papers whose link and citation disagree (the link wins)",
                f"{citations.cite(paper)} links to `{paper['bibcode']}`",
            )
            year, volume, page = bib
            paper |= {"year": year, "volume": volume, "page": page.upper()}
        name = self.know(paper)
        if name is None:
            name = citations.cite(paper)
            self.records[name] = {"citation": name, "origin": origin}
            if citations.key(paper):
                self.keys[citations.key(paper)] = name
        self.enrich(name, paper)
        return name


def tidy(record: dict) -> dict:
    """
    A record without its empty fields.
    """

    return {k: v for k, v in record.items() if v not in (None, "", [], False)}


def split(text) -> list[str]:
    """
    Names with commas between them, as a list.
    """

    if isinstance(text, list):
        return text
    return [x for x in re.split(r"\s*,\s*", text or "") if x]


def loose(name: str) -> str:
    """
    A name without what tends to differ between two ways of writing it.
    """

    return re.sub(r"[\s_()\-]", "", name).casefold()


def isotopologue(record: dict) -> str:
    """
    An isotopologue's formula with superscripts, from its LaTeX if there is any: C18O and
    the eighteen carbon atoms of C18 look the same otherwise.
    """

    tex = record.get("table_formula") or record["formula"]
    if "^" not in tex:
        return chimie.pretty(tex)
    tex = re.sub(r"\^\{?(\d+)\}?", lambda m: m[1].translate(chimie.SUPS), tex)
    tex = re.sub(r"_\{?(\d+)\}?", lambda m: m[1].translate(chimie.SUBS), tex)
    return re.sub(r"\d", lambda m: m[0].translate(chimie.SUBS), tex)


class Merge:
    """
    The merge itself. Each step adds to what the steps before it found.
    """

    def __init__(self):
        self.report = Report()
        self.papers = Papers(self.report)
        self.molecules: dict[str, dict] = {}
        self.sources: dict[str, dict] = {}
        self.telescopes: dict[str, dict] = {}

    # Step one: astromol.

    def astromol(self) -> None:
        """
        Take in everything astromol has.
        """

        molecules, sources, telescopes = astromol.load()
        # Before anything else, since detections refer to telescopes by name.
        named = {t["name"]: t for t in telescopes.values()}
        for name, changes in OVERRIDES["telescopes"].items():
            named[name].update(changes)
        for s in sources.values():
            self.sources[s["name"]] = {
                "name": s["name"],
                "kind": s.get("type"),
                "ra": s.get("ra"),
                "dec": s.get("dec"),
                "simbad": s.get("simbad_url"),
                "origin": "astromol",
            }
        for t in telescopes.values():
            self.telescopes[t["name"]] = {
                "name": t["name"],
                "nick": t.get("shortname") or t["name"],
                "kind": t.get("type"),
                "wavelengths": t.get("wavelength"),
                "latitude": t.get("latitude"),
                "longitude": t.get("longitude"),
                "diameter": t.get("diameter"),
                "built": t.get("built"),
                "decommissioned": t.get("decommissioned"),
                "notes": t.get("notes"),
                "origin": "astromol",
            }
        # Galaxies, which astromol only has by name, with their positions.
        for s in config("sources"):
            self.sources.setdefault(s["name"], dict(s))
        sourcenames = {k: s["name"] for k, s in sources.items()}
        telescopenames = {k: t["name"] for k, t in telescopes.items()}
        for m in molecules.values():
            self.census(m, sourcenames, telescopenames)

        for paper in astromol.bibliography():
            name = self.papers.know(paper)
            if name:
                self.papers.enrich(name, paper)
        for m in molecules.values():
            for k, ids in m.items():
                if k.endswith("_bib_ids") or k.endswith("_ref_bib_ids"):
                    for bibcode in filter(citations.frombibcode, ids or []):
                        name = self.papers.know({"bibcode": bibcode})
                        if name:
                            self.papers.enrich(name, {"bibcode": bibcode})

    def census(self, m: dict, sources: dict, telescopes: dict) -> None:
        """
        Take in one of astromol's molecules.
        """

        cite = self.papers.cite
        detections = [
            {
                "environment": "ism",
                "year": m["year"],
                "sources": [sources[s] for s in m["sources"] or []],
                "telescopes": [telescopes[t] for t in m["telescopes"] or []],
                "wavelengths": m["wavelengths"],
                "references": cite(m["d_refs"]),
            }
        ]
        for iso in split(m.get("isotopologues")):
            detections.append(
                {
                    "environment": "ism",
                    "isotopologue": chimie.pretty(iso),
                    "references": cite(m.get("isos_d_refs")),
                }
            )
        for where in ("ice", "ppd", "exgal", "exo"):
            if m.get(where):
                names = split(m.get(f"{where}_sources"))
                for name in names:
                    self.source(name, where, "astromol")
                detections.append(
                    {
                        "environment": where,
                        "status": "tentative" if m[where] == "Tentative" else None,
                        "sources": names,
                        "references": cite(m.get(f"{where}_d_refs")),
                    }
                )
            for iso in m.get(f"{where}_isos") or []:
                detections.append(
                    {
                        "environment": where,
                        "isotopologue": isotopologue(iso),
                        "references": cite(iso.get(f"{where}_d_refs")),
                    }
                )
        lab = [m.get(k) for k in ("l_refs", "isos_l_refs", "ice_l_refs")]
        self.molecules[m["label"]] = {
            "label": m["label"],
            "name": (m["name"] or m["formula"]).strip(),
            "formula": m["formula"],
            **{k: m.get(k) for k in ("cyclic", "fullerene", "pah")},
            **{k: number(m.get(f"{k}con")) for k in "ABC"},
            **{k: number(m.get(k)) for k in ("mua", "mub", "muc")},
            "smiles": m.get("smiles"),
            "smilesfrom": "astromol" if m.get("smiles") else None,
            "notes": m.get("notes"),
            "labrefs": list(dict.fromkeys(r for text in lab for r in cite(text))),
            "origin": "astromol",
            "detections": [d | {"origin": "astromol"} for d in detections],
        }

    # Step two: Astrochymist.

    def source(self, name: str, environment: str, origin: str) -> str:
        """
        What a source is called here. It is added if it is new.
        """

        name = ALIASES["sources"].get(name, name)
        known = {loose(s): s for s in self.sources}
        if loose(name) in known:
            return known[loose(name)]
        where = environment if environment in ("exgal", "exo", "comet") else "ism"
        self.sources[name] = {
            "name": name,
            "kind": "Comet" if where == "comet" else None,
            "environment": where,
            "origin": origin,
        }
        if where != "comet":
            self.report.note("New sources, without positions", name)
        return name

    def match(self, row: astrochymist.Row, page: str) -> dict | None:
        """
        The molecule a row is about, if there is one already: one with the same atoms,
        and either the same name or the same label.
        """

        same = [m for m in self.molecules.values() if equal(m["formula"], row.formula)]
        named = [m for m in same if row.name and loose(m["name"]) == loose(row.name)]
        # Labels made up here are only formulas, which isomers may share.
        sure = [m for m in same if m["origin"] == "astromol" or not row.name]
        labelled = [m for m in sure if loose(row.formula) == loose(m["label"])]
        written = [m for m in sure if loose(row.formula) == loose(m["formula"])]
        for found in (named, labelled, written):
            if len(found) == 1:
                return found[0]
        if len(same) == 1 and not row.name:
            self.report.note(
                "Matched by its atoms alone, as it has no name",
                f"{row.formula} ({row.year}, {page} page) is taken to be "
                f"{same[0]['label']} ({same[0]['name']})",
            )
            return same[0]
        if same:
            options = ", ".join(f"{m['label']} ({m['name']})" for m in same)
            self.report.note(
                "Has the atoms of something known, but is kept apart",
                f"{row.formula} ({row.name or 'no name'}, {row.year}, {page} page): "
                f"{options}",
            )
        return None

    def chymist(self, page: str, environment: str) -> None:
        """
        Take in one of Astrochymist's tables.
        """

        file = f"astrochymist/{page}.html"
        rows = astrochymist.read(
            fetch(f"{ASTROCHYMIST}/astrochymist_{page}.html", file)
        )
        for row in rows:
            for text in row.unread:
                if "|" not in text or text.split("|")[1].strip():
                    self.report.note("Papers that could not be read", text)
            what, iso = row.formula, None
            if chimie.plain(what) != what:  # It has mass numbers.
                iso = re.sub(r"\d", lambda m: m[0].translate(chimie.SUBS), what)
                iso = re.sub(r"[+-]", lambda m: m[0].translate(chimie.SUPS), iso)
                row.formula = re.sub("[⁰¹²³⁴⁵⁶⁷⁸⁹]", "", what)
            try:
                chimie.composition(row.formula)
            except ParseError:
                self.report.note(
                    "Formulas that make no sense", f"{what} ({row.year}, {page})"
                )
                continue
            alias = ALIASES["molecules"].get(f"{row.formula} | {row.name or ''}", {})
            alias = {"label": alias} if isinstance(alias, str) else alias
            row.name = alias.get("name", row.name)
            if alias:
                molecule = self.molecules.get(alias["label"])
            else:
                molecule = self.match(row, page)
            if molecule is None and "D" in chimie.composition(row.formula):
                iso = chimie.pretty(row.formula)
                row.formula, row.name = row.formula.replace("D", "H"), None
                molecule = self.match(row, page)
            if row.status in ("undetected", "withdrawn"):
                self.reject(molecule, row, environment)
                continue
            if molecule is None:
                molecule = self.new(row, page, alias.get("label"))
            self.detect(molecule, row, environment, iso, alias.get("notes"))

    def reject(self, molecule: dict | None, row, environment: str) -> None:
        """
        Deal with a row that says something was not detected. If the detection itself was
        withdrawn, then astromol's word for it is no longer good enough either.
        """

        what = f"{row.formula} ({row.name or 'no name'}, {row.year}), {environment}"
        if row.status == "undetected":
            self.report.note("Not detected, so left out", what)
            return
        found = [
            d
            for d in (molecule or {"detections": []})["detections"]
            if d["environment"] == environment
        ]
        for d in found:
            d["status"] = "disputed"
        outcome = "marked as disputed" if found else "left out"
        self.report.note("Withdrawn by Astrochymist", f"{what}: {outcome}")

    def new(self, row, page: str, label: str | None = None) -> dict:
        """
        Make a new molecule out of a row.
        """

        prefix, stoich, charge = chimie.partition(row.formula)
        formula = stoich + charge
        name = row.name or formula
        label = label or prefix + formula
        if label in self.molecules:
            label = f"{label} ({name})"
        self.report.note(
            f"New molecules from the {page} page",
            f"{label} ({name}), {row.year}, {row.status}",
        )
        atoms = chimie.composition(formula)
        self.molecules[label] = {
            "label": label,
            "name": name,
            "formula": formula,
            "cyclic": prefix.startswith("c-"),
            "fullerene": set(atoms) == {"C"} and atoms["C"] >= 20,
            "origin": "astrochymist",
            "detections": [],
        }
        return self.molecules[label]

    def detect(self, molecule: dict, row, environment: str, iso=None, notes=None):
        """
        Add what a row says to the detection it is about, or make one.
        """

        cited = [self.papers.add(p, "astrochymist") for p in row.papers]

        def sources() -> list[str]:
            """
            The sources in the row. Only called if they are needed, since it adds them.
            """

            return [self.source(s, environment, "astrochymist") for s in row.sources]

        if row.pubchem and not iso:
            molecule["pubchem"] = row.pubchem
        for d in molecule["detections"]:
            same = (d["environment"], d.get("isotopologue"), d.get("notes"))
            if same == (environment, iso, notes):
                break
        else:
            d = {
                "environment": environment,
                "isotopologue": iso,
                "notes": notes,
                "status": row.status,
                "origin": "astrochymist",
            }
            molecule["detections"].append(d)
        if d["origin"] == "astromol":
            status = d.get("status") or "confirmed"
            if status != row.status:
                # Astrochymist labels the first paper, and astromol knows of the later ones
                # that confirmed it. Disputes, though, come after what astromol cites.
                d["status"] = "disputed" if row.status == "disputed" else status
                self.report.note(
                    "The two disagree on how sure a detection is",
                    f"{molecule['label']} ({molecule['name']}), {environment}: "
                    f"{status} in astromol, {row.status} in Astrochymist; "
                    f"taken to be {d['status']}",
                )
            if d.get("year") and abs(d["year"] - row.year) > 1:
                self.report.note(
                    "The two disagree on the year by more than one (astromol wins)",
                    f"{molecule['label']} ({molecule['name']}): {d['year']} in "
                    f"astromol, {row.year} in Astrochymist",
                )
            if not d.get("year"):
                d["year"] = row.year
            d["references"] = [*dict.fromkeys([*d.get("references", []), *cited])]
            # Only fill in what astromol says nothing about.
            if environment != "ism" and not d.get("sources"):
                d["sources"] = sources()
            if environment != "ism" and not d.get("wavelengths"):
                d["wavelengths"] = row.bands
            return
        d["year"] = min(d.get("year") or row.year, row.year)
        if row.status == "confirmed":
            d["status"] = "confirmed"
        for k, more in (
            ("sources", sources()),
            ("wavelengths", row.bands),
            ("references", cited),
        ):
            d[k] = [*dict.fromkeys([*d.get(k, []), *more])]

    # Step three: finishing up.

    def override(self) -> None:
        """
        Apply the corrections that are kept by hand.
        """

        for label, changes in OVERRIDES["molecules"].items():
            if label in self.molecules:
                molecule = self.molecules.pop(label) | changes
                self.molecules[molecule["label"]] = molecule
        for name, changes in OVERRIDES["sources"].items():
            self.sources[name].update(changes)

    def place(self) -> None:
        """
        Work out which sources are in other galaxies, or are exoplanets.
        """

        found = defaultdict(set)
        for m in self.molecules.values():
            for d in m["detections"]:
                for s in d.get("sources") or []:
                    found[s].add(d["environment"])
        for name, where in found.items():
            source = self.sources[name]
            if "environment" not in source:
                only = where.pop() if len(where) == 1 else "ism"
                source["environment"] = only if only in ("exgal", "exo") else "ism"
        unused = [s for s in self.sources if s not in found]
        for name in unused:
            del self.sources[name]
        used = {
            t
            for m in self.molecules.values()
            for d in m["detections"]
            for t in d.get("telescopes") or []
        }
        self.telescopes = {k: t for k, t in self.telescopes.items() if k in used}
        if unused:
            self.report.note(
                "Sources nothing was found in, left out", ", ".join(unused)
            )

    def catalogues(self) -> None:
        """
        Link molecules to their entries in CDMS, JPL and HITRAN.
        """

        placed, unplaced = spectra.match([*self.molecules.values()], ALIASES["spectra"])
        for label, entries in placed.items():
            self.molecules[label]["spectra"] = [
                {"catalog": e.catalog, "tag": e.tag, "name": e.name, "url": e.url}
                for e in entries
            ]
        for entry, options in unplaced:
            self.report.note(
                "Catalogue entries that fit more than one molecule, or none exactly",
                f"{entry.catalog} {entry.tag} ({entry.name}): "
                + ", ".join(f"{m['label']} ({m['name']})" for m in options),
            )

    def smiles(self) -> None:
        """
        Write structures down as SMILES. Those drawn by hand, in `smiles.json`, go first,
        and then PubChem's, as long as they have the right atoms.
        """

        drawn = config("smiles")
        for label in set(drawn) - set(self.molecules):
            self.report.note("Structures drawn for molecules that don't exist", label)
        for label, molecule in self.molecules.items():
            if label in drawn:
                molecule |= {"smiles": drawn[label], "smilesfrom": "by hand"}
                self.report.note("Structures drawn by hand", f"{label}: {drawn[label]}")
            elif not molecule.get("smiles"):
                compound = pubchem.find(molecule)
                if compound is None:
                    self.report.note(
                        "Without a structure", f"{label} ({molecule['name']})"
                    )
                    continue
                molecule |= {
                    "smiles": compound["SMILES"],
                    "smilesfrom": "PubChem",
                    "pubchem": compound["CID"],
                }

    def write(self) -> None:
        """
        Write the JSON files, and the report.
        """

        molecules = [
            tidy(m) | {"detections": [tidy(d) for d in m["detections"]]}
            for m in self.molecules.values()
        ]
        for name, records in {
            "molecules": molecules,
            "sources": [tidy(s) for s in self.sources.values()],
            "telescopes": [tidy(t) for t in self.telescopes.values()],
            "references": [tidy(r) for r in self.papers.records.values()],
            "meta": {"astromol": ASTROMOL[:7]},
        }.items():
            path = DATA / f"{name}.json"
            text = json.dumps(records, indent=1, ensure_ascii=False)
            path.write_text(text + "\n", encoding="utf-8")
            print(f"{len(records):5d} {name}")
        self.report.write(HERE / "report.md")

    def run(self) -> None:
        """
        All of it, in order.
        """

        self.astromol()
        self.override()
        self.chymist("ism", "ism")
        self.chymist("ism_ice", "ice")
        self.chymist("comet", "comet")
        self.override()
        self.place()
        self.catalogues()
        self.smiles()
        self.write()


def number(value) -> float | None:
    """
    A number, or None. The census has an asterisk where a value isn't known.
    """

    return None if value in (None, "*") else float(value)


def equal(one: str, other: str) -> bool:
    """
    Do two formulas have the same atoms and charge?
    """

    a, b = chimie.parse(one), chimie.parse(other)
    return dict(a[0]) == dict(b[0]) and a[1] == b[1]


if __name__ == "__main__":
    Merge().run()
