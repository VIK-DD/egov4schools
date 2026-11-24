#!/usr/bin/env python3
"""Show how real ANCE name variants normalise. Logic: backend/app/pipeline/normalize.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.pipeline.normalize import normalizeaza  # noqa: E402

EXEMPLE = [
    ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC REPUBLICAN "ARISTOTEL"', "CHIŞINĂU"),
    ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "SPIRU HARET"', "CHIŞINĂU"),
    ('CHIŞINĂUInstituţia Publică Liceul Teoretic ""Spiru Haret""', "CHIŞINĂU"),
    ('INSTITUŢIA PUBLICĂ LICEUL TEORETIC "M.EMINESCU"', "BĂLŢI"),
    ("Instituția Publică Liceul Teoretic „Mihai Eminescu”", "BALTI"),
]


def main() -> int:
    print(f"{'cheie':22} {'tip':26} avertismente")
    print("-" * 88)
    for brut, localitate in EXEMPLE:
        d = normalizeaza(brut, localitate)
        print(f"{d.cheie[:22]:22} {str(d.tip)[:26]:26} {'; '.join(d.avertismente) or '—'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
