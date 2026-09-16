#!/usr/bin/env python3
"""Extragerea tabelului de rezultate dintr-un raport ANCE în format PDF.

Structura confirmată în bac2023_rezultate_finale_licee.pdf:

    Nr. d/o | Raion/Municipiu | Localitate | Instituția de învățământ |
    Total candidați | Candidați promovați | Candidați respinși |
    Rata de promovare (%) | Media pe examen | Media pe anii de liceu |
    Diferența dintre medii

Anexele mai vechi au 9 coloane (fără mediile pe anii de liceu și diferență),
deci maparea se face după antet, nu după poziție fixă.

Necesită pdfplumber:  pip install pdfplumber
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ANTETE = {
    "raion": ["raion", "municipiu"],
    "localitate": ["localitate"],
    "denumire": ["institu", "denumire"],
    "candidati": ["total candida"],
    "promovati": ["promova"],
    "respinsi": ["respin"],
    "rataPromovare": ["rata"],
    "mediaExamen": ["media pe examen", "media examen"],
    "mediaLiceu": ["anii de liceu"],
    "diferenta": ["diferen"],
}


def mapeaza_coloane(antet: list[str]) -> dict[str, int]:
    """Antet real → indici de coloană. Ignoră 'Nr. d/o': se schimbă anual."""
    gasit: dict[str, int] = {}
    for i, celula in enumerate(antet):
        c = (celula or "").lower().strip()
        for camp, chei in ANTETE.items():
            if camp in gasit:
                continue
            if any(k in c for k in chei):
                gasit[camp] = i
    return gasit


def numar(txt: str | None) -> float | None:
    if not txt:
        return None
    t = re.sub(r"[^\d,.\-]", "", txt).replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def extrage(pdf_path: Path) -> list[dict]:
    try:
        import pdfplumber  # type: ignore
    except ImportError:
        print("Lipsește pdfplumber. Instalează: pip install pdfplumber", file=sys.stderr)
        raise SystemExit(2)

    randuri: list[dict] = []
    coloane: dict[str, int] = {}
    with pdfplumber.open(pdf_path) as pdf:
        for pagina in pdf.pages:
            for tabel in pagina.extract_tables():
                if not tabel:
                    continue
                for rand in tabel:
                    celule = [(c or "").strip() for c in rand]
                    if not coloane or any("candida" in (c or "").lower() for c in celule):
                        propuse = mapeaza_coloane(celule)
                        if len(propuse) >= 5:
                            coloane = propuse
                            continue
                    if not coloane:
                        continue
                    ia = lambda k: celule[coloane[k]] if k in coloane and coloane[k] < len(celule) else None
                    denumire = ia("denumire")
                    if not denumire or len(denumire) < 4:
                        continue
                    randuri.append({
                        "raion": ia("raion") or "",
                        "localitate": ia("localitate") or "",
                        "denumire": denumire,
                        "candidati": numar(ia("candidati")),
                        "promovati": numar(ia("promovati")),
                        "respinsi": numar(ia("respinsi")),
                        "rataPromovare": numar(ia("rataPromovare")),
                        "mediaExamen": numar(ia("mediaExamen")),
                        "mediaLiceu": numar(ia("mediaLiceu")),
                        "diferenta": numar(ia("diferenta")),
                    })
    return randuri


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrage rândurile dintr-un raport ANCE.")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("data/randuri.json"))
    a = ap.parse_args()

    randuri = extrage(a.pdf)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(randuri, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(randuri)} rânduri → {a.out}")
    if randuri:
        print("Primul rând:", json.dumps(randuri[0], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
