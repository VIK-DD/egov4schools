"""Match normalised institution names against the registry.

ANCE reports carry no institution code, so identity is rebuilt from name and
locality, and candidates are only looked up within the same locality.
A match is automatic only when it is unambiguous; everything else goes to a human.
"""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from enum import StrEnum

from app.pipeline.normalize import normalizeaza, normalizeaza_localitate

PRAG_AUTO = 0.95
PRAG_REVIZUIRE = 0.80
MAX_SUGESTII = 3

# "NR1" vs "NR11" are different institutions until a human says otherwise.
_SCOR_MAXIM_NUMERE_DIFERITE = 0.94


class Decizie(StrEnum):
    AUTO = "auto"
    REVIZUIRE = "revizuire"
    NOUA = "noua"


@dataclass(frozen=True)
class InstitutieRegistru:
    id: str
    cheie: str
    localitate: str


@dataclass(frozen=True)
class Candidat:
    id: str
    scor: float
    motiv: str


@dataclass(frozen=True)
class Potrivire:
    decizie: Decizie
    cheie: str
    tip: str | None
    candidati: tuple[Candidat, ...]
    avertismente: tuple[str, ...]

    @property
    def institutie_id(self) -> str | None:
        return self.candidati[0].id if self.decizie is Decizie.AUTO else None


class Registru:
    """Institution registry indexed by normalised locality."""

    def __init__(self, institutii: Iterable[InstitutieRegistru]) -> None:
        self._pe_localitate: dict[str, list[InstitutieRegistru]] = defaultdict(list)
        for inst in institutii:
            self._pe_localitate[normalizeaza_localitate(inst.localitate)].append(inst)

    def din_localitatea(self, localitate: str) -> Sequence[InstitutieRegistru]:
        return self._pe_localitate.get(normalizeaza_localitate(localitate), ())


def expandare_initiala(a: str, b: str) -> bool:
    """'MEMINESCU' vs 'MIHAIEMINESCU': the shorter key abbreviates the first name."""
    scurt, lung = (a, b) if len(a) < len(b) else (b, a)
    if len(scurt) < 3:
        return False
    return lung.startswith(scurt[0]) and lung.endswith(scurt[1:])


def scor(a: str, b: str) -> tuple[float, str]:
    if a == b:
        return 1.0, "identic"
    numere_diferite = re.findall(r"\d+", a) != re.findall(r"\d+", b)
    if expandare_initiala(a, b):
        # The number check comes first: 'S12' vs 'S112' must not read as a mere abbreviation.
        if numere_diferite:
            return 0.90, "numere diferite — necesită confirmare"
        return 0.90, "inițială expandată"
    raport = SequenceMatcher(None, a, b).ratio()
    if raport < PRAG_REVIZUIRE:
        return raport, "diferit"
    if numere_diferite:
        return min(raport, _SCOR_MAXIM_NUMERE_DIFERITE), "numere diferite — necesită confirmare"
    if raport >= 0.92:
        return raport, "aproape identic"
    return raport, "similar — necesită confirmare"


def potriveste(cheie: str, localitate: str, registru: Registru) -> list[Candidat]:
    if not cheie:
        return []
    candidati = []
    for inst in registru.din_localitatea(localitate):
        valoare, motiv = scor(cheie, inst.cheie)
        if valoare >= PRAG_REVIZUIRE:
            candidati.append(Candidat(inst.id, valoare, motiv))
    return sorted(candidati, key=lambda c: c.scor, reverse=True)


def clasifica(denumire: str, localitate: str, registru: Registru) -> Potrivire:
    d = normalizeaza(denumire, localitate)
    candidati = potriveste(d.cheie, localitate, registru)
    sigure = [c for c in candidati if c.scor >= PRAG_AUTO]

    if not candidati:
        decizie = Decizie.NOUA
    elif len(sigure) == 1 and not d.avertismente:
        decizie = Decizie.AUTO
    else:
        decizie = Decizie.REVIZUIRE

    return Potrivire(decizie, d.cheie, d.tip, tuple(candidati[:MAX_SUGESTII]), d.avertismente)
