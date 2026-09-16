#!/usr/bin/env python3
"""Extract rows from an ANCE report. Logic: backend/app/pipeline/extract.py.

Run through the backend environment so pdfplumber is available:
    uv run --project backend python scripts/extract_ance.py data/raw/<raport>.pdf
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
try:
    from app.pipeline.extract import extrage  # noqa: E402
except ModuleNotFoundError as eroare:
    if eroare.name != "pdfplumber":
        raise
    sys.exit(
        "Lipsește pdfplumber. Rulează prin mediul backend-ului:\n"
        "  uv run --project backend python scripts/extract_ance.py <raport.pdf>"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Extrage rândurile dintr-un raport ANCE.")
    ap.add_argument("pdf", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("data/randuri.json"))
    a = ap.parse_args()

    if not a.pdf.is_file():
        print(f"Nu găsesc {a.pdf}.", file=sys.stderr)
        return 1

    randuri = [asdict(r) for r in extrage(a.pdf)]
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(randuri, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(randuri)} rânduri → {a.out}")
    if randuri:
        print("Primul rând:", json.dumps(randuri[0], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
