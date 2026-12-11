"""Initial data for a fresh installation: the ANCE high-school reports listed in data/surse.json.

The oldest session founds the registry: with nothing to match against, each of its rows is a
new institution. It is then marked ready and published. Every later session is matched against
that registry and left in review, so what cannot be decided mechanically still reaches a person.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.importuri import DocumentExistent, ImportNepregatit, creeaza_import, extrage_import, marcheaza_pregatit, sumar_randuri
from app.models import DecizieRand, Institutie, RandImport, Rol, StareImport, Utilizator
from app.publicare import activeaza, publica, ultima_versiune_activa
from app.revizuire import DecizieInvalida, decide_rand
from app.stocare import stocheaza_document


@dataclass(frozen=True)
class Rezumat:
    sesiune: int
    fisier: str
    stare: StareImport | None = None
    randuri: int = 0
    automate: int = 0
    nedecise: int = 0
    mesaj: str = ""


def _surse(director_date: Path) -> list[dict]:
    surse = json.loads((director_date / "surse.json").read_text(encoding="utf-8"))
    # High schools only, and only the population comparable across sessions.
    alese = [s for s in surse if s["tip"] == "licee" and s["populatie"] == "absolventi"]
    return sorted(alese, key=lambda s: s["sesiune"])


def _intemeiaza_registrul(sesiune: Session, id_import, actor: Utilizator) -> int:  # noqa: ANN001
    """Every undecided row of the founding session becomes a new institution; returns the refusals."""
    refuzate = 0
    for id_rand in sesiune.scalars(
        select(RandImport.id).where(RandImport.import_id == id_import, RandImport.decizie.is_(None)).order_by(RandImport.pozitie)
    ).all():
        try:
            with sesiune.begin_nested():
                decide_rand(sesiune, id_import, id_rand, decizie=DecizieRand.NOUA, actor=actor)
        except DecizieInvalida:
            refuzate += 1  # e.g. no proper name: left for a person
    return refuzate


def incarca_date_initiale(
    sesiune: Session,
    director_date: Path,
    *,
    actor: Utilizator,
    director_documente: Path,
    director_publicare: Path,
) -> list[Rezumat]:
    """Load, extract and match every listed report found in `director_date/raw`. Commits as it goes."""
    if actor.rol is not Rol.ADMINISTRATOR:
        raise PermissionError("datele inițiale le încarcă un administrator")

    rezultate = []
    for sursa in _surse(director_date):
        cale = director_date / "raw" / sursa["fisier"]
        if not cale.is_file():
            continue
        with cale.open("rb") as flux:
            stocat = stocheaza_document(flux, director=director_documente)
        try:
            importul = creeaza_import(
                sesiune,
                stocat,
                nume_fisier=sursa["fisier"],
                sesiune_an=sursa["sesiune"],
                url_sursa=sursa["url"],
                descarcat_la=date.fromisoformat(sursa["descarcat_la"][:10]),
                actor=actor,
            )
        except DocumentExistent:
            sesiune.rollback()
            rezultate.append(Rezumat(sursa["sesiune"], sursa["fisier"], mesaj="deja încărcat"))
            continue
        registru_gol = not sesiune.scalar(select(func.count()).select_from(Institutie))
        sesiune.commit()

        importul = extrage_import(sesiune, importul.id, director=director_documente)
        mesaj = ""
        if importul.stare is StareImport.REVIZUIRE and registru_gol:
            refuzate = _intemeiaza_registrul(sesiune, importul.id, actor)
            try:
                marcheaza_pregatit(sesiune, importul.id, actor=actor)
                publica(sesiune, importul.id, actor=actor, director=director_publicare)
                sesiune.commit()
                activeaza(director_publicare, ultima_versiune_activa(sesiune))
                mesaj = "a întemeiat registrul; publicat"
            except ImportNepregatit as eroare:
                sesiune.commit()
                mesaj = f"a întemeiat registrul ({refuzate} rânduri lăsate unui om): {eroare}"

        sumar = sumar_randuri(sesiune, [importul.id]).get(importul.id)
        rezultate.append(
            Rezumat(
                sursa["sesiune"],
                sursa["fisier"],
                importul.stare,
                sumar.randuri if sumar else 0,
                sumar.automate if sumar else 0,
                sumar.nedecise if sumar else 0,
                mesaj or (importul.mesaj_eroare or ""),
            )
        )
    return rezultate
