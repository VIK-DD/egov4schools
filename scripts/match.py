#!/usr/bin/env python3
"""Potrivirea denumirilor normalizate cu registrul de instituții.

Rapoartele ANCE nu conțin cod de instituție — doar numerotare secvențială,
care se schimbă de la an la an. Identitatea trebuie reconstruită din
denumire + localitate.

Praguri:
  >= 0.95  potrivire automată
  >= 0.80  trimisă la revizuire umană, cu sugestie
   < 0.80  instituție nouă
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from normalize import normalizeaza  # noqa: E402

AUTO = 0.95
REVIZUIRE = 0.80


@dataclass
class Candidat:
    id: str
    scor: float
    motiv: str


def expandare_initiala(a: str, b: str) -> bool:
    """'MEMINESCU' vs 'MIHAIEMINESCU' — aceeași instituție?"""
    scurt, lung = (a, b) if len(a) < len(b) else (b, a)
    if len(scurt) < 3:
        return False
    return lung.endswith(scurt[1:]) and lung.startswith(scurt[0])


def scor(a: str, b: str) -> tuple[float, str]:
    if a == b:
        return 1.0, "identic"
    if expandare_initiala(a, b):
        return 0.90, "inițială expandată"
    r = SequenceMatcher(None, a, b).ratio()
    if r >= 0.92:
        return r, "aproape identic"
    if r >= REVIZUIRE:
        return r, "similar — necesită confirmare"
    return r, "diferit"


def potriveste(cheie: str, localitate: str, registru: dict) -> list[Candidat]:
    """Compară doar în aceeași localitate — reduce drastic fals pozitivele."""
    out: list[Candidat] = []
    for id_, inst in registru.items():
        if inst["localitate"].upper() != localitate.upper():
            continue
        s, motiv = scor(cheie, inst["cheie"])
        if s >= REVIZUIRE:
            out.append(Candidat(id=id_, scor=round(s, 3), motiv=motiv))
    return sorted(out, key=lambda c: -c.scor)


def proceseaza(randuri: list[dict], registru: dict) -> dict:
    """randuri: [{denumire, raion, localitate, ...}] → raport de import."""
    automate, revizuire, noi = [], [], []
    for r in randuri:
        d = normalizeaza(r["denumire"], r.get("localitate", ""))
        cand = potriveste(d.cheie, r.get("localitate", ""), registru)
        top = cand[0] if cand else None
        if top and top.scor >= AUTO and not d.avertismente:
            automate.append({"rand": r, "id": top.id, "scor": top.scor})
        elif top:
            revizuire.append({"rand": r, "cheie": d.cheie, "candidati": [c.__dict__ for c in cand[:3]],
                              "avertismente": d.avertismente})
        else:
            noi.append({"rand": r, "cheie": d.cheie, "tip": d.tip, "avertismente": d.avertismente})

    total = len(randuri)
    return {
        "total": total,
        "automate": len(automate),
        "revizuire": len(revizuire),
        "noi": len(noi),
        "procent_automat": round(100 * len(automate) / total, 1) if total else 0.0,
        "detalii": {"automate": automate, "revizuire": revizuire, "noi": noi},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Potrivește instituțiile cu registrul.")
    ap.add_argument("--randuri", type=Path, help="JSON cu rândurile extrase din raport")
    ap.add_argument("--registru", type=Path, default=Path("data/registru.json"))
    ap.add_argument("--report", action="store_true", help="doar rezumatul, fără detalii")
    a = ap.parse_args()

    if not a.randuri or not a.randuri.exists():
        print("Nu am rânduri de procesat. Rulează întâi: npm run data:build", file=sys.stderr)
        return 1

    registru = json.loads(a.registru.read_text("utf-8")) if a.registru.exists() else {}
    raport = proceseaza(json.loads(a.randuri.read_text("utf-8")), registru)

    print(f"total rânduri        : {raport['total']}")
    print(f"potrivite automat    : {raport['automate']} ({raport['procent_automat']}%)")
    print(f"trimise la revizuire : {raport['revizuire']}")
    print(f"instituții noi       : {raport['noi']}")
    if not a.report:
        print(json.dumps(raport["detalii"], ensure_ascii=False, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
