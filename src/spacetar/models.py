"""
The database's tables.

A `Molecule` has one `Detection` or more. Each is in one kind of environment, and has
the sources, telescopes, wavelengths and references that belong to it.

Each table has a `...Base` class with its plain columns. SQLModel does not validate
its tables when they are created, so the data is validated through those instead (see
`spacetar.database`).
"""

# NOTE: No `from __future__ import annotations` here: it breaks SQLModel relationships.

from enum import StrEnum
from typing import Optional

from sqlmodel import Field, Relationship, SQLModel

from spacetar import chimie


class Environment(StrEnum):
    """
    The kinds of places molecules are found in.
    """

    ISM = "ism"
    ICE = "ice"
    PPD = "ppd"
    EXGAL = "exgal"
    EXO = "exo"
    COMET = "comet"

    @property
    def title(self) -> str:  # type: ignore[override]
        """
        The environment's name, written out.
        """

        return {
            "ism": "ISM/CSM",
            "ice": "Interstellar ices",
            "ppd": "Protoplanetary disks",
            "exgal": "Extragalactic",
            "exo": "Exoplanets",
            "comet": "Comets",
        }[self.value]


class Status(StrEnum):
    """
    How sure we are of a detection.
    """

    CONFIRMED = "confirmed"
    TENTATIVE = "tentative"
    DISPUTED = "disputed"


class DetectionSource(SQLModel, table=True):
    """
    Links detections to sources.
    """

    detectionid: int | None = Field(
        default=None, foreign_key="detection.id", primary_key=True
    )
    sourceid: int | None = Field(
        default=None, foreign_key="source.id", primary_key=True
    )


class DetectionTelescope(SQLModel, table=True):
    """
    Links detections to telescopes.
    """

    detectionid: int | None = Field(
        default=None, foreign_key="detection.id", primary_key=True
    )
    telescopeid: int | None = Field(
        default=None, foreign_key="telescope.id", primary_key=True
    )


class DetectionWavelength(SQLModel, table=True):
    """
    Links detections to wavelength bands.
    """

    detectionid: int | None = Field(
        default=None, foreign_key="detection.id", primary_key=True
    )
    wavelengthid: int | None = Field(
        default=None, foreign_key="wavelength.id", primary_key=True
    )


class DetectionReference(SQLModel, table=True):
    """
    Links detections to the papers that reported them.
    """

    detectionid: int | None = Field(
        default=None, foreign_key="detection.id", primary_key=True
    )
    referenceid: int | None = Field(
        default=None, foreign_key="reference.id", primary_key=True
    )


class LabReference(SQLModel, table=True):
    """
    Links molecules to the laboratory work on them.
    """

    moleculeid: int | None = Field(
        default=None, foreign_key="molecule.id", primary_key=True
    )
    referenceid: int | None = Field(
        default=None, foreign_key="reference.id", primary_key=True
    )


class TelescopeWavelength(SQLModel, table=True):
    """
    Links telescopes to the wavelength bands they work in.
    """

    telescopeid: int | None = Field(
        default=None, foreign_key="telescope.id", primary_key=True
    )
    wavelengthid: int | None = Field(
        default=None, foreign_key="wavelength.id", primary_key=True
    )


class Authorship(SQLModel, table=True):
    """
    Links references to their authors, in order.
    """

    referenceid: int | None = Field(
        default=None, foreign_key="reference.id", primary_key=True
    )
    authorid: int | None = Field(
        default=None, foreign_key="author.id", primary_key=True
    )
    position: int = 0


class Named(SQLModel):
    """
    Anything with a name to go by.
    """

    name: str = Field(index=True)

    def __str__(self) -> str:
        return f"<{type(self).__name__}: {self.name}>"

    def __repr__(self) -> str:
        return str(self)


def detected(detections) -> "list[Molecule]":
    """
    The distinct molecules among some detections that are confirmed. Isotopologues count
    as the molecule they belong to.
    """

    found = {
        m.label: m
        for d in detections
        if d.status == Status.CONFIRMED and d.molecule is not None
        for m in [d.molecule.parent or d.molecule]
    }
    return sorted(found.values(), key=lambda m: (m.year or 9999, m.id or 0))


class MoleculeBase(Named):
    """
    What we know about a molecule, wherever it was found.
    """

    label: str = Field(unique=True)
    formula: str = Field(index=True)

    cyclic: bool = False
    fullerene: bool = False
    pah: bool = False

    A: float | None = None
    B: float | None = None
    C: float | None = None

    mua: float | None = None
    mub: float | None = None
    muc: float | None = None

    smiles: str | None = None
    smilesfrom: str | None = None
    pubchem: int | None = None

    multiplicity: int | None = None
    multiplicityfrom: str | None = None

    notes: str | None = None
    origin: str | None = None


class Molecule(MoleculeBase, table=True):
    """
    A molecule detected in space. Isotopologues are molecules too, whose `parent` is the
    one with the common isotopes.
    """

    id: int | None = Field(default=None, primary_key=True)
    parentid: int | None = Field(default=None, foreign_key="molecule.id", index=True)
    parent: Optional["Molecule"] = Relationship(
        back_populates="isotopologues",
        sa_relationship_kwargs={"remote_side": "Molecule.id"},
    )
    isotopologues: list["Molecule"] = Relationship(back_populates="parent")
    detections: list["Detection"] = Relationship(back_populates="molecule")
    spectra: list["Spectrum"] = Relationship(back_populates="molecule")
    labrefs: list["Reference"] = Relationship(
        back_populates="labmolecules", link_model=LabReference
    )

    def __str__(self) -> str:
        return f"<Molecule: {self.formula} ({self.name})>"

    def within(
        self,
        environment: str | None = None,
        status: str | None = Status.CONFIRMED,
    ) -> "list[Detection]":
        """
        The molecule's detections in one kind of environment (or, with None, any) and
        with one status (or, with None, any). Those of its isotopologues are included.
        """

        return [
            d
            for m in (self, *self.isotopologues)
            for d in m.detections
            if (environment is None or d.environment == environment)
            and (status is None or d.status == status)
        ]

    def gather(self, attribute: str) -> list:
        """
        Everything the molecule's confirmed detections have under an attribute, without
        repeats.
        """

        return list(
            {x.id: x for d in self.within() for x in getattr(d, attribute)}.values()
        )

    @property
    def year(self) -> int | None:
        """
        The year the molecule was first detected. Comets, which are in the Solar System,
        only count for molecules that are not found anywhere else.
        """

        found = self.within() or self.within(status=None)
        beyond = [d for d in found if d.environment != Environment.COMET]
        years = [d.year for d in (beyond or found) if d.year]
        return min(years, default=None)

    @property
    def environments(self) -> list[Environment]:
        """
        The kinds of environments the molecule is found in.
        """

        found = {d.environment for d in self.within()}
        return [e for e in Environment if e in found]

    @property
    def confirmed(self) -> bool:
        """
        Is at least one of the molecule's detections confirmed?
        """

        return bool(self.within())

    @property
    def sources(self) -> "list[Source]":
        """
        Every source the molecule is found in.
        """

        return self.gather("sources")

    @property
    def telescopes(self) -> "list[Telescope]":
        """
        Every telescope that detected the molecule.
        """

        return self.gather("telescopes")

    @property
    def wavelengths(self) -> "list[Wavelength]":
        """
        Every wavelength band the molecule is detected in.
        """

        return self.gather("wavelengths")

    @property
    def references(self) -> "list[Reference]":
        """
        Every paper that reported the molecule in space.
        """

        return self.gather("references")

    @property
    def ice(self) -> bool:
        """
        Is it found in interstellar ices?
        """

        return Environment.ICE in self.environments

    @property
    def ppd(self) -> bool:
        """
        Is it found in protoplanetary disks?
        """

        return Environment.PPD in self.environments

    @property
    def exgal(self) -> bool:
        """
        Is it found in other galaxies?
        """

        return Environment.EXGAL in self.environments

    @property
    def exo(self) -> bool:
        """
        Is it found in the atmospheres of exoplanets?
        """

        return Environment.EXO in self.environments

    @property
    def comet(self) -> bool:
        """
        Is it found in comets?
        """

        return Environment.COMET in self.environments

    @property
    def composition(self) -> dict[str, int]:
        """
        How many atoms of each element the molecule has.
        """

        return chimie.composition(self.formula)

    @property
    def natoms(self) -> int:
        """
        How many atoms the molecule has.
        """

        return sum(self.composition.values())

    @property
    def nelectrons(self) -> int:
        """
        How many electrons the molecule has.
        """

        return chimie.electrons(self.formula)

    @property
    def mass(self) -> float:
        """
        The molecular mass, in a.m.u.
        """

        return chimie.mass(self.formula)

    @property
    def charge(self) -> int:
        """
        The molecule's charge.
        """

        return chimie.charge(self.formula)

    @property
    def neutral(self) -> bool:
        """
        Does the molecule have no charge?
        """

        return self.charge == 0

    @property
    def cation(self) -> bool:
        """
        Is the molecule positively charged?
        """

        return self.charge > 0

    @property
    def anion(self) -> bool:
        """
        Is the molecule negatively charged?
        """

        return self.charge < 0

    @property
    def radical(self) -> bool:
        """
        Does the molecule have an odd number of electrons?
        """

        return self.nelectrons % 2 == 1

    @property
    def unsaturation(self) -> float | None:
        """
        The degree of unsaturation: rings plus pi bonds. None if the molecule has
        elements for which the count means little.
        """

        atoms = self.composition
        monovalent = ("H", "D", "F", "Cl", "Br", "I")
        if not set(atoms) <= {"C", "N", "O", *monovalent}:
            return None
        return 1 + 0.5 * (
            2 * atoms.get("C", 0)
            + atoms.get("N", 0)
            - sum(atoms.get(symbol, 0) for symbol in monovalent)
        )

    @property
    def kappa(self) -> float | None:
        """
        Ray's asymmetry parameter: -1 for a prolate top, 1 for an oblate one.
        None if the rotational constants are not known.
        """

        if self.B is None:
            return None
        if self.A is None and self.C is None:
            return -1.0
        A = self.B if self.A is None else self.A
        C = self.B if self.C is None else self.C
        return None if A == C else (2 * self.B - A - C) / (A - C)

    @property
    def kinds(self) -> list[str]:
        """
        What kind of molecule this is, in words.
        """

        return [
            name
            for name, yes in (
                ("Neutral", self.neutral),
                ("Cation", self.cation),
                ("Anion", self.anion),
                ("Radical", self.radical),
                ("Cyclic", self.cyclic),
                ("Fullerene", self.fullerene),
                ("PAH", self.pah),
            )
            if yes
        ]

    def xyz(self) -> str:
        """
        A geometry to start calculations from, in the XYZ format. Needs RDKit.
        """

        from spacetar import quantum

        return quantum.xyz(self)

    def zmatrix(self) -> str:
        """
        A geometry to start calculations from, as a Z-matrix. Needs RDKit.
        """

        from spacetar import quantum

        return quantum.zmatrix(self)

    def input(self, program: str, **options) -> str:
        """
        An input file for "gaussian", "gamess", "orca" or "psi4". Needs RDKit. See
        `spacetar.quantum.write` for the options.
        """

        from spacetar import quantum

        return quantum.write(self, program, **options)

    def draw(self, size: tuple[int, int] = (400, 300)):
        """
        Draw the molecule's structure, as a PIL image. Needs RDKit, which
        `pip install spacetar[chem]` brings along.
        """

        from spacetar.errors import SpacetarError

        if self.smiles is None:
            raise SpacetarError(f"NO SMILES STRING FOR {self.formula}. ABORT.")
        try:
            from rdkit import Chem
            from rdkit.Chem import Draw
        except ImportError as err:
            raise SpacetarError(
                "DRAWING NEEDS RDKIT: pip install spacetar[chem]. ABORT."
            ) from err
        return Draw.MolToImage(
            Chem.MolFromSmiles(self.smiles, sanitize=False), size=size
        )


class DetectionBase(SQLModel):
    """
    What was reported about a molecule in one kind of environment.
    """

    environment: Environment = Field(index=True)
    status: Status = Field(default=Status.CONFIRMED, index=True)
    year: int | None = Field(default=None, index=True)
    notes: str | None = None
    origin: str | None = None


class Detection(DetectionBase, table=True):
    """
    A detection of a molecule in one kind of environment.
    """

    id: int | None = Field(default=None, primary_key=True)
    moleculeid: int | None = Field(default=None, foreign_key="molecule.id", index=True)
    molecule: Molecule | None = Relationship(back_populates="detections")
    sources: list["Source"] = Relationship(
        back_populates="detections", link_model=DetectionSource
    )
    telescopes: list["Telescope"] = Relationship(
        back_populates="detections", link_model=DetectionTelescope
    )
    wavelengths: list["Wavelength"] = Relationship(
        back_populates="detections", link_model=DetectionWavelength
    )
    references: list["Reference"] = Relationship(
        back_populates="detections", link_model=DetectionReference
    )

    def __str__(self) -> str:
        what = self.molecule.formula if self.molecule else "?"
        return f"<Detection: {what} in {self.environment.title} ({self.status})>"

    def __repr__(self) -> str:
        return str(self)


class SourceBase(Named):
    """
    What we know about a source.
    """

    name: str = Field(unique=True)
    kind: str | None = None
    ra: str | None = None
    dec: str | None = None
    environment: Environment = Environment.ISM
    simbad: str | None = None
    origin: str | None = None


class Source(SourceBase, table=True):
    """
    Somewhere in space where molecules are found.
    """

    id: int | None = Field(default=None, primary_key=True)
    detections: list[Detection] = Relationship(
        back_populates="sources", link_model=DetectionSource
    )

    @property
    def coordinates(self):
        """
        Where it is in the sky, as an Astropy `SkyCoord`, or None if it has no position.
        Needs Astropy, which `pip install spacetar[astro]` brings along.
        """

        if self.ra is None or self.dec is None:
            return None
        try:
            from astropy.coordinates import SkyCoord
        except ImportError as err:
            from spacetar.errors import SpacetarError

            raise SpacetarError(
                "COORDINATES NEED ASTROPY: pip install spacetar[astro]. ABORT."
            ) from err
        return SkyCoord(self.ra, self.dec, unit=("hourangle", "deg"), frame="icrs")

    @property
    def molecules(self) -> list[Molecule]:
        """
        The molecules detected here.
        """

        return detected(self.detections)

    @property
    def detects(self) -> int:
        """
        How many molecules were detected here.
        """

        return len(self.molecules)


class TelescopeBase(Named):
    """
    What we know about a telescope.
    """

    name: str = Field(unique=True)
    nick: str = Field(unique=True)
    kind: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    diameter: float | None = None
    built: int | None = None
    decommissioned: int | None = None
    url: str | None = None
    notes: str | None = None
    origin: str | None = None


class Telescope(TelescopeBase, table=True):
    """
    A telescope that has detected molecules in space.
    """

    id: int | None = Field(default=None, primary_key=True)
    detections: list[Detection] = Relationship(
        back_populates="telescopes", link_model=DetectionTelescope
    )
    wavelengths: list["Wavelength"] = Relationship(
        back_populates="telescopes", link_model=TelescopeWavelength
    )

    @property
    def molecules(self) -> list[Molecule]:
        """
        The molecules it detected.
        """

        return detected(self.detections)

    @property
    def detects(self) -> int:
        """
        How many molecules it detected.
        """

        return len(self.molecules)


class Wavelength(Named, table=True):
    """
    A wavelength band. Mass spectrometers, which visit comets, count as one too.
    """

    id: int | None = Field(default=None, primary_key=True)
    detections: list[Detection] = Relationship(
        back_populates="wavelengths", link_model=DetectionWavelength
    )
    telescopes: list[Telescope] = Relationship(
        back_populates="wavelengths", link_model=TelescopeWavelength
    )


class ReferenceBase(SQLModel):
    """
    What we know about a paper. Only the citation is always there.
    """

    citation: str = Field(unique=True)
    title: str | None = None
    year: int | None = Field(default=None, index=True)
    journal: str | None = None
    volume: str | None = None
    page: str | None = None
    bibcode: str | None = Field(default=None, index=True)
    doi: str | None = None
    origin: str | None = None


class Reference(ReferenceBase, table=True):
    """
    A paper.
    """

    id: int | None = Field(default=None, primary_key=True)
    detections: list[Detection] = Relationship(
        back_populates="references", link_model=DetectionReference
    )
    labmolecules: list[Molecule] = Relationship(
        back_populates="labrefs", link_model=LabReference
    )
    authors: list["Author"] = Relationship(
        back_populates="references",
        link_model=Authorship,
        sa_relationship_kwargs={"order_by": "Authorship.position"},
    )

    def __str__(self) -> str:
        return f"<Reference: {self.citation}>"

    def __repr__(self) -> str:
        return str(self)

    @property
    def molecules(self) -> list[Molecule]:
        """
        The molecules the paper is about: detected in it, or measured in the lab.
        Isotopologues count as the molecule they belong to.
        """

        found = {
            (m.parent or m).id: m.parent or m
            for m in (*(d.molecule for d in self.detections), *self.labmolecules)
            if m is not None
        }
        return sorted(found.values(), key=lambda m: m.id or 0)

    @property
    def url(self) -> str | None:
        """
        Where to read the paper: its DOI, or else its page on ADS.
        """

        if self.doi:
            return f"https://doi.org/{self.doi}"
        if self.bibcode:
            from urllib.parse import quote

            return f"https://ui.adsabs.harvard.edu/abs/{quote(self.bibcode)}/abstract"
        return None

    @property
    def bibtex(self) -> str:
        """
        The paper as a BibTeX entry, with whatever is known about it.
        """

        import re

        key = self.bibcode or re.sub(r"\W+", "", self.citation)
        fields = {
            "author": " and ".join(a.name for a in self.authors),
            "title": f"{{{self.title}}}" if self.title else None,
            "journal": self.journal,
            "volume": self.volume,
            "pages": self.page,
            "year": self.year,
            "doi": self.doi,
            "url": self.url,
            "note": None if self.title else self.citation,
        }
        for k in ("author", "title", "journal", "note"):
            fields[k] = re.sub(r"([&%#_$])", r"\\\1", fields[k] or "")
        lines = [f"  {k} = {{{v}}}," for k, v in fields.items() if v]
        return "\n".join([f"@article{{{key},", *lines, "}"])


class Author(Named, table=True):
    """
    Someone who wrote a paper.
    """

    id: int | None = Field(default=None, primary_key=True)
    references: list[Reference] = Relationship(
        back_populates="authors", link_model=Authorship
    )


class SpectrumBase(SQLModel):
    """
    An entry for a molecule in a spectroscopic catalogue.
    """

    catalog: str
    tag: str
    name: str | None = None
    url: str
    origin: str | None = None


class Spectrum(SpectrumBase, table=True):
    """
    A link from a molecule to its entry in a spectroscopic catalogue.
    """

    id: int | None = Field(default=None, primary_key=True)
    moleculeid: int | None = Field(default=None, foreign_key="molecule.id", index=True)
    molecule: Molecule | None = Relationship(back_populates="spectra")


__all__ = [
    "Author",
    "Detection",
    "Environment",
    "Molecule",
    "Reference",
    "Source",
    "Spectrum",
    "Status",
    "Telescope",
    "Wavelength",
]
