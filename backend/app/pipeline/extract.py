"""Extract the results table from an ANCE report (PDF).

Older annexes have 9 columns (no high-school average, no difference) and newer
ones 11, so columns are located by header text rather than by position.
"""
from __future__ import annotations

import math
import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

import pdfplumber
from pdfminer.pdfpage import PDFPage

type Celula = str | None
type Tabel = Sequence[Sequence[Celula]]

# Checked in order, one field per cell: "Rata de promovare" is claimed by
# rata_promovare before promovati gets to see it.
_ANTETE: dict[str, tuple[str, ...]] = {
    "raion": ("raion", "municipiu"),
    "localitate": ("localitate",),
    "denumire": ("institu", "denumire"),
    "candidati": ("total candida",),
    "rata_promovare": ("rata",),
    "promovati": ("promova",),
    "respinsi": ("respin",),
    "media_examen": ("media pe examen", "media examen"),
    "media_liceu": ("anii de liceu",),
    "diferenta": ("diferen",),
}
_MIN_COLOANE_ANTET = 5
_MIN_LUNGIME_DENUMIRE = 4


@dataclass(frozen=True)
class RandExtras:
    pagina: int
    raion: str
    localitate: str
    denumire: str
    candidati: float | None
    promovati: float | None
    respinsi: float | None
    rata_promovare: float | None
    media_examen: float | None
    media_liceu: float | None
    diferenta: float | None


def _text(celula: Celula) -> str:
    return " ".join((celula or "").split())


def mapeaza_coloane(antet: Sequence[Celula]) -> dict[str, int]:
    """Header cells → column indices. 'Nr. d/o' is ignored: it is renumbered every year."""
    coloane: dict[str, int] = {}
    for index, celula in enumerate(antet):
        text = _text(celula).lower()
        camp = next(
            (c for c, chei in _ANTETE.items() if c not in coloane and any(k in text for k in chei)),
            None,
        )
        if camp is not None:
            coloane[camp] = index
    return coloane


def numar(celula: Celula) -> float | None:
    curat = re.sub(r"[^\d,.\-]", "", celula or "").replace(",", ".")
    try:
        valoare = float(curat)
    except ValueError:
        return None
    # A long enough run of digits overflows to inf; no report has such a number.
    return valoare if math.isfinite(valoare) else None


def randuri_din_tabele(tabele: Iterable[tuple[int, Tabel]]) -> Iterator[RandExtras]:
    """(page, table) pairs → result rows. The header may repeat on every page."""
    coloane: dict[str, int] = {}
    for pagina, tabel in tabele:
        for celule_brute in tabel:
            celule = [_text(c) for c in celule_brute]
            if not coloane or _pare_antet(celule):
                propuse = mapeaza_coloane(celule)
                if len(propuse) >= _MIN_COLOANE_ANTET:
                    coloane = propuse
                    continue
            if coloane and (rand := _rand(pagina, celule, coloane)):
                yield rand


class RaportPreaLung(Exception):
    """More pages than the caller is willing to read. `pagini` is the count reached: limit + 1."""

    def __init__(self, pagini: int) -> None:
        super().__init__(f"raportul are cel puțin {pagini} pagini")
        self.pagini = pagini


def extrage(cale_pdf: Path, *, max_pagini: int | None = None) -> list[RandExtras]:
    with pdfplumber.open(cale_pdf) as pdf:
        if max_pagini is not None:
            # pdf.pages would build every page the file declares; walk the page tree lazily instead.
            numarate = sum(1 for _ in islice(PDFPage.create_pages(pdf.doc), max_pagini + 1))
            if numarate > max_pagini:
                raise RaportPreaLung(numarate)
        tabele = (
            (numar_pagina, tabel)
            for numar_pagina, pagina in enumerate(pdf.pages, start=1)
            for tabel in pagina.extract_tables()
        )
        return list(randuri_din_tabele(tabele))


def _pare_antet(celule: Sequence[str]) -> bool:
    return any("candida" in c.lower() for c in celule)


def _rand(pagina: int, celule: Sequence[str], coloane: dict[str, int]) -> RandExtras | None:
    def valoare(camp: str) -> str:
        index = coloane.get(camp)
        return celule[index] if index is not None and index < len(celule) else ""

    denumire = valoare("denumire")
    if len(denumire) < _MIN_LUNGIME_DENUMIRE:
        return None
    return RandExtras(
        pagina=pagina,
        raion=valoare("raion"),
        localitate=valoare("localitate"),
        denumire=denumire,
        candidati=numar(valoare("candidati")),
        promovati=numar(valoare("promovati")),
        respinsi=numar(valoare("respinsi")),
        rata_promovare=numar(valoare("rata_promovare")),
        media_examen=numar(valoare("media_examen")),
        media_liceu=numar(valoare("media_liceu")),
        diferenta=numar(valoare("diferenta")),
    )
