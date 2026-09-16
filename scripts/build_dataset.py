#!/usr/bin/env python3
"""Construiește public/data/licee.json.

Două moduri:

  1. Dacă data/raw/ conține rapoarte ANCE (PDF sau CSV), le procesează:
     extragere → normalizare → potrivire → set de date.
  2. Dacă nu, generează date DEMONSTRATIVE, ca aplicația să pornească.
     Fișierul rezultat este marcat cu provenienta="demo", iar interfața
     afișează o bandă de avertisment. Nimic nu se poate confunda cu date reale.
"""
from __future__ import annotations

import json
import random
from datetime import date
from pathlib import Path

RADACINA = Path(__file__).resolve().parent.parent
RAW = RADACINA / "data" / "raw"
IESIRE = RADACINA / "public" / "data" / "licee.json"
SESIUNI = [2019, 2021, 2022, 2023, 2024, 2025]  # 2020 nu a avut sesiune comparabilă

# Raioanele și municipiile Republicii Moldova — informație publică, nu date inventate.
RAIOANE = [
    ("Chișinău", 78), ("Bălți", 14), ("Orhei", 12), ("Cahul", 11), ("Ungheni", 10),
    ("Hîncești", 9), ("Soroca", 9), ("Edineț", 8), ("Căușeni", 7), ("Strășeni", 7),
    ("Fălești", 7), ("Ialoveni", 7), ("Anenii Noi", 6), ("Drochia", 6), ("Sîngerei", 6),
    ("Rîșcani", 5), ("Rezina", 5), ("Florești", 5), ("Telenești", 5), ("Criuleni", 5),
]
PROFILURI = [["real"], ["umanist"], ["real", "umanist"], ["real", "arte"], ["umanist", "sport"]]
LIMBI = [["romana"], ["romana"], ["romana"], ["romana", "rusa"], ["rusa"]]

# Probele BAC: limba de instruire, proba de profil, limba străină, o probă la alegere.
PROBA_PROFIL = {"real": "Matematică", "umanist": "Istoria românilor și universală"}
LA_ALEGERE = {
    "real": ["Fizică", "Chimie", "Biologie", "Informatică"],
    "umanist": ["Geografie", "Biologie", "Limba străină II"],
}


def discipline_demo(rnd: random.Random, media: float, profiluri: list[str], limbi: list[str]) -> list[dict]:
    """Per-subject averages around the session average, for demo data only."""
    profil = "real" if "real" in profiluri else "umanist"
    probe = [
        "Limba română" if "romana" in limbi else "Limba rusă",
        PROBA_PROFIL[profil],
        "Limba engleză",
        rnd.choice(LA_ALEGERE[profil]),
    ]
    return [
        {"disciplina": p, "medie": round(max(5.0, min(10.0, media + rnd.uniform(-0.7, 0.6))), 2)}
        for p in probe
    ]


def genereaza_demo() -> dict:
    rnd = random.Random(2025)  # determinist: aceleași date la fiecare rulare
    licee = []
    for raion, cate in RAIOANE:
        for i in range(1, cate + 1):
            baza = rnd.uniform(5.8, 8.6)
            sesiuni = []
            for an in SESIUNI:
                deriva = (an - SESIUNI[0]) * rnd.uniform(-0.04, 0.09)
                media = max(5.0, min(10.0, baza + deriva + rnd.uniform(-0.15, 0.15)))
                candidati = rnd.randint(18, 160)
                rata = max(38.0, min(100.0, 46 + (media - 5.8) * 13 + rnd.uniform(-6, 6)))
                promovati = round(candidati * rata / 100)
                media_liceu = max(5.0, min(10.0, media + rnd.uniform(-0.35, 0.9)))
                sesiuni.append({
                    "an": an,
                    "candidati": candidati,
                    "promovati": promovati,
                    "respinsi": candidati - promovati,
                    "rataPromovare": round(100 * promovati / candidati, 1),
                    "mediaExamen": round(media, 2),
                    "mediaLiceu": round(media_liceu, 2),
                    "diferenta": round(media - media_liceu, 2),
                })
            liceu = {
                "id": f"demo-{raion.lower().replace(' ', '-').replace('î', 'i').replace('ș', 's')}-{i:03d}",
                "denumire": f"Liceul Teoretic nr. {i}",
                "raion": raion,
                "localitate": raion,
                "profiluri": rnd.choice(PROFILURI),
                "limbi": rnd.choice(LIMBI),
                "sesiuni": sesiuni,
            }
            # Separate generator, so these fields leave the figures above unchanged.
            for s in sesiuni:
                extra = random.Random(f"{raion}-{i}-{s['an']}")
                s["discipline"] = discipline_demo(extra, s["mediaExamen"], liceu["profiluri"], liceu["limbi"])
                s["note910"] = round(max(0.0, min(70.0, (s["mediaExamen"] - 6.6) * 16 + extra.uniform(-5, 5))), 1)
            licee.append(liceu)

    return {
        "provenienta": "demo",
        "generatLa": date.today().isoformat(),
        "sesiuni": SESIUNI,
        "note": (
            "DATE DEMONSTRATIVE, generate determinist pentru dezvoltare. "
            "Denumirile sunt generice, iar cifrele nu reprezintă rezultate reale. "
            "Pune rapoartele ANCE în data/raw/ și rulează din nou pentru datele oficiale."
        ),
        "licee": licee,
    }


def main() -> int:
    surse = sorted([p for p in RAW.glob("*") if p.suffix.lower() in (".pdf", ".csv", ".xlsx")])
    if surse:
        print(f"Am găsit {len(surse)} fișiere în data/raw/:")
        for s in surse:
            print(f"  · {s.name}")
        print()
        print("Extragerea din PDF nu este încă implementată — vezi scripts/extract_ance.py.")
        print("Până atunci, generez setul demonstrativ ca aplicația să pornească.")
        print()

    date_set = genereaza_demo()
    IESIRE.parent.mkdir(parents=True, exist_ok=True)
    IESIRE.write_text(json.dumps(date_set, ensure_ascii=False, indent=1), encoding="utf-8")

    n = len(date_set["licee"])
    kb = IESIRE.stat().st_size / 1024
    print(f"Scris {IESIRE.relative_to(RADACINA)} — {n} licee, {len(SESIUNI)} sesiuni, {kb:.0f} KB")
    print(f"Provenienta: {date_set['provenienta']} (interfața va afișa banda de avertisment)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
