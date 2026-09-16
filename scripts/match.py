#!/usr/bin/env python3
"""Match extracted rows against the registry. Logic: backend/app/pipeline/match.py."""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.pipeline.match import Decizie, InstitutieRegistru, Registru, clasifica  # noqa: E402


def citeste_registru(cale: Path) -> Registru:
    if not cale.exists():
        return Registru([])
    date = json.loads(cale.read_text("utf-8"))
    return Registru(InstitutieRegistru(id_, v["cheie"], v["localitate"]) for id_, v in date.items())


def main() -> int:
    ap = argparse.ArgumentParser(description="Potrivește instituțiile cu registrul.")
    ap.add_argument("--randuri", type=Path, default=Path("data/randuri.json"))
    ap.add_argument("--registru", type=Path, default=Path("data/registru.json"))
    ap.add_argument("--report", action="store_true", help="doar rezumatul, fără detalii")
    a = ap.parse_args()

    if not a.randuri.exists():
        print(f"Nu găsesc {a.randuri}. Rulează întâi scripts/extract_ance.py.", file=sys.stderr)
        return 1

    registru = citeste_registru(a.registru)
    randuri = json.loads(a.randuri.read_text("utf-8"))
    rezultate = [(r, clasifica(r["denumire"], r.get("localitate", ""), registru)) for r in randuri]
    pe_decizie = Counter(p.decizie for _, p in rezultate)
    total = len(rezultate)
    procent = round(100 * pe_decizie[Decizie.AUTO] / total, 1) if total else 0.0

    print(f"total rânduri        : {total}")
    print(f"potrivite automat    : {pe_decizie[Decizie.AUTO]} ({procent}%)")
    print(f"trimise la revizuire : {pe_decizie[Decizie.REVIZUIRE]}")
    print(f"instituții noi       : {pe_decizie[Decizie.NOUA]}")
    if not a.report:
        detalii = [{"rand": r, **asdict(p)} for r, p in rezultate]
        print(json.dumps(detalii, ensure_ascii=False, indent=2)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
