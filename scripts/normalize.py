#!/usr/bin/env python3
"""Normalizarea denumirilor de instituții din rapoartele ANCE.

Rapoartele sunt publicate ca PDF, iar aceeași instituție apare scrisă diferit
de la o sesiune la alta. Modulul reduce fiecare denumire la o cheie stabilă.

Diferențe reale observate în rapoartele publicate:
  - diacritice cu sedilă (ş, ţ) în loc de virgulă (ș, ț)
  - forma juridică prezentă sau absentă („Instituţia Publică")
  - majuscule inconsecvente
  - ghilimele duplicate, rezultate din export CSV
  - localitatea lipită de denumire, fără spațiu
  - prenume abreviate („M.EMINESCU" vs „Mihai Eminescu")
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

# sedilă -> virgulă (Unicode diferit, aspect aproape identic)
LEGACY = str.maketrans({"ş": "ș", "Ş": "Ș", "ţ": "ț", "Ţ": "Ț"})

# forme juridice — nu identifică instituția, deci ies din cheie
FORME_JURIDICE = [
    r"INSTITUTIA PRIVATA DE INVATAMANT",
    r"INSTITUTIA PUBLICA DE INVATAMANT",
    r"INSTITUTIA PRIVATA",
    r"INSTITUTIA PUBLICA",
    r"\bIPLT\b",
    r"\bI\.?\s?P\.?\b",
]

# tipul instituției — îl păstrăm ca metadata, nu îl aruncăm
TIPURI = [
    ("liceu_teoretic_republican", r"LICEUL TEORETIC REPUBLICAN"),
    ("liceu_creativitate", r"LICEUL DE CREATIVITATE SI INVENTICA"),
    ("liceu_teoretic", r"LICEUL TEORETIC"),
    ("gimnaziu_liceu", r"GIMNAZIU[- ]LICEU"),
    ("colegiu", r"COLEGIUL"),
    ("liceu", r"LICEUL"),
]


@dataclass
class Denumire:
    brut: str
    cheie: str
    nume_propriu: str
    tip: str | None
    rest: str
    avertismente: list[str] = field(default_factory=list)


def fara_diacritice(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def separa_localitatea(localitate: str, denumire: str) -> tuple[str, bool]:
    """Unele anexe lipesc localitatea de denumire: 'CHIŞINĂULICEUL ...'."""
    loc = fara_diacritice(localitate.translate(LEGACY)).upper().strip()
    txt = denumire.translate(LEGACY)
    plat = fara_diacritice(txt).upper().strip()
    if loc and plat.startswith(loc) and len(plat) > len(loc):
        return txt[len(loc):].strip(), True
    return txt, False


def normalizeaza(brut: str, localitate: str = "") -> Denumire:
    avert: list[str] = []
    txt, lipit = separa_localitatea(localitate, brut)
    if lipit:
        avert.append("localitate lipită de denumire")

    s = fara_diacritice(txt.translate(LEGACY)).upper()
    s = s.replace("„", '"').replace("”", '"').replace("«", '"').replace("»", '"')
    s = re.sub(r'"{2,}', '"', s)
    s = re.sub(r"\s+", " ", s).strip()

    for forma in FORME_JURIDICE:
        s = re.sub(forma, " ", s)

    tip = None
    for nume, tipar in TIPURI:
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
        avert.append("fără ghilimele — nume propriu dedus din tot șirul")

    rest = re.sub(r"\s+", " ", s).strip(" -,.")
    propriu = re.sub(r"\s+", " ", propriu).strip(" -,.")

    if re.search(r"\b[A-Z]\.\s*[A-Z]", propriu):
        avert.append("inițială abreviată — necesită confirmare umană")

    cheie = re.sub(r"[^A-Z0-9]+", "", propriu)
    return Denumire(brut=brut, cheie=cheie, nume_propriu=propriu, tip=tip, rest=rest, avertismente=avert)


if __name__ == "__main__":
    EXEMPLE = [
        ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC REPUBLICAN "ARISTOTEL"', "CHIŞINĂU"),
        ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "SPIRU HARET"', "CHIŞINĂU"),
        ('CHIŞINĂUInstituţia Publică Liceul Teoretic ""Spiru Haret""', "CHIŞINĂU"),
        ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "M.EMINESCU"', "BĂLŢI"),
        ('Instituția Publică Liceul Teoretic „Mihai Eminescu”', "BALTI"),
    ]
    print(f"{'cheie':22} {'tip':26} avertismente")
    print("-" * 88)
    for brut, loc in EXEMPLE:
        d = normalizeaza(brut, loc)
        print(f"{d.cheie[:22]:22} {str(d.tip)[:26]:26} {'; '.join(d.avertismente) or '—'}")
