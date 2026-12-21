"""Reduce institution names from ANCE reports to a stable matching key.

The same institution is spelled differently from one report to the next:
cedilla vs comma-below diacritics, legal form present or not, inconsistent
case, doubled quotes from CSV exports, locality glued to the name, and
abbreviated first names ("M.EMINESCU" vs "Mihai Eminescu").
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

AVERT_LOCALITATE_LIPITA = "localitate lipită de denumire"
AVERT_FARA_GHILIMELE = "fără ghilimele — nume propriu dedus din tot șirul"
AVERT_INITIALA = "inițială abreviată — necesită confirmare umană"
AVERT_FARA_NUME = "denumire fără nume propriu"

_GHILIMELE = str.maketrans(dict.fromkeys("„“”«»", '"'))

# Legal forms do not identify an institution, so they are dropped from the key.
_FORME_JURIDICE = (
    r"INSTITUTIA PRIVATA DE INVATAMANT",
    r"INSTITUTIA PUBLICA DE INVATAMANT",
    r"INSTITUTIA PRIVATA",
    r"INSTITUTIA PUBLICA",
    r"\bIPLT\b",
    r"\bI\.?\s?P\.?\b",
)

# Most specific first: the first match wins.
_TIPURI = (
    ("liceu_teoretic_republican", r"LICEUL TEORETIC REPUBLICAN"),
    ("liceu_creativitate", r"LICEUL DE CREATIVITATE SI INVENTICA"),
    ("liceu_teoretic", r"LICEUL TEORETIC"),
    ("gimnaziu_liceu", r"GIMNAZIU[- ]LICEU"),
    ("colegiu", r"COLEGIUL"),
    ("liceu", r"LICEUL"),
)

TIPURI = tuple(tip for tip, _ in _TIPURI)


@dataclass(frozen=True)
class Denumire:
    brut: str
    cheie: str
    nume_propriu: str
    tip: str | None
    rest: str
    avertismente: tuple[str, ...] = ()


def fara_diacritice(text: str) -> str:
    """Drop diacritics. Cedilla (ş, ţ) and comma-below (ș, ț) fold to the same letter."""
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _plat(text: str) -> str:
    return fara_diacritice(text).upper()


def normalizeaza_localitate(localitate: str) -> str:
    return " ".join(_plat(localitate).split())


def separa_localitatea(localitate: str, denumire: str) -> tuple[str, bool]:
    """Strip a locality glued to the name ('CHIŞINĂULICEUL …'); report whether it was there."""
    loc = normalizeaza_localitate(localitate)
    # After NFC, _plat keeps the length of Romanian text, so slicing by len(loc) is safe.
    text = unicodedata.normalize("NFC", denumire).strip()
    if loc and len(text) > len(loc) and _plat(text).startswith(loc):
        return text[len(loc):].strip(), True
    return text, False


def normalizeaza(brut: str, localitate: str = "") -> Denumire:
    avertismente: list[str] = []
    text, lipit = separa_localitatea(localitate, brut)
    if lipit:
        avertismente.append(AVERT_LOCALITATE_LIPITA)

    s = _plat(text).translate(_GHILIMELE)
    s = re.sub(r'"{2,}', '"', s)
    s = " ".join(s.split())
    for forma in _FORME_JURIDICE:
        s = re.sub(forma, " ", s)

    tip = None
    for nume, tipar in _TIPURI:
        if re.search(tipar, s):
            tip = nume
            s = re.sub(tipar, " ", s, count=1)
            break

    ghilimele = re.findall(r'"([^"]+)"', s)
    if ghilimele:
        propriu = ghilimele[0]
        s = re.sub(r'"[^"]*"', " ", s)
    else:
        propriu = s
        avertismente.append(AVERT_FARA_GHILIMELE)

    propriu = " ".join(propriu.split()).strip(" -,.")
    if re.search(r"\b[A-Z]\.\s*[A-Z]", propriu):
        avertismente.append(AVERT_INITIALA)

    cheie = re.sub(r"[^A-Z0-9]+", "", propriu)
    if not cheie:
        avertismente.append(AVERT_FARA_NUME)

    return Denumire(
        brut=brut,
        cheie=cheie,
        nume_propriu=propriu,
        tip=tip,
        rest=" ".join(s.split()).strip(" -,."),
        avertismente=tuple(avertismente),
    )
