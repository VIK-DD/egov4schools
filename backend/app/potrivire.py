"""Matching extracted rows against the registry kept in the database.

Only institutions of the same normalised locality are candidates. A raw name an operator
already confirmed for an institution there (an alias) is a sure match on its own.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alias, Institutie
from app.pipeline.match import Decizie as Propunere
from app.pipeline.match import InstitutieRegistru, Registru, clasifica
from app.pipeline.normalize import normalizeaza_localitate

MOTIV_ALIAS = "alias confirmat"
MOTIV_FARA_CANDIDATI = "nicio instituție asemănătoare în localitate"


@dataclass(frozen=True)
class PropunereRand:
    propunere: Propunere
    scor: float | None
    motiv: str
    sugestii: list[dict[str, Any]]
    # Set only for a sure match; the row is then decided without a human.
    institutie_id: str | None


def _sugestie(institutie_id: str, scor: float, motiv: str) -> dict[str, Any]:
    return {"institutie_id": institutie_id, "scor": round(scor, 4), "motiv": motiv}


class RegistruDb:
    """A snapshot of institutions and aliases, read once per import."""

    def __init__(self, institutii: list[InstitutieRegistru], aliasuri: dict[tuple[str, str], set[str]]) -> None:
        self._registru = Registru(institutii)
        self._aliasuri = aliasuri

    @classmethod
    def incarca(cls, sesiune: Session) -> RegistruDb:
        institutii = [
            InstitutieRegistru(id_, cheie, localitate)
            for id_, cheie, localitate in sesiune.execute(
                select(Institutie.id, Institutie.cheie, Institutie.localitate_cheie)
            )
        ]
        aliasuri: dict[tuple[str, str], set[str]] = defaultdict(set)
        for text_brut, id_, localitate in sesiune.execute(
            select(Alias.text_brut, Institutie.id, Institutie.localitate_cheie).join(
                Institutie, Alias.institutie_id == Institutie.id
            )
        ):
            aliasuri[(localitate, text_brut)].add(id_)
        return cls(institutii, dict(aliasuri))

    def propune(self, denumire: str, localitate: str) -> PropunereRand:
        prin_alias = self._aliasuri.get((normalizeaza_localitate(localitate), denumire), set())
        # The same raw text confirmed for two institutions is no longer proof of either.
        if len(prin_alias) == 1:
            [id_] = prin_alias
            return PropunereRand(Propunere.AUTO, 1.0, MOTIV_ALIAS, [_sugestie(id_, 1.0, MOTIV_ALIAS)], id_)

        p = clasifica(denumire, localitate, self._registru)
        primul = p.candidati[0] if p.candidati else None
        motive = [*p.avertismente, primul.motiv if primul else MOTIV_FARA_CANDIDATI]
        return PropunereRand(
            p.decizie,
            primul.scor if primul else None,
            "; ".join(motive),
            [_sugestie(c.id, c.scor, c.motiv) for c in p.candidati],
            p.institutie_id,
        )
