"""Statistics over published results. Computed, never typed in; all arithmetic in Decimal."""
from __future__ import annotations

import statistics
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

# Within a tenth of a point of the national difference, a school grades like everyone else.
TOLERANTA_POZITIE = Decimal("0.10")
_SUTA = Decimal(100)


@dataclass(frozen=True)
class Rezultat:
    """One institution in one session, with corrections already applied."""

    institutie_id: str
    an: int
    raion: str
    candidati: Decimal
    promovati: Decimal
    respinsi: Decimal
    media_examen: Decimal | None
    media_liceu: Decimal | None

    @property
    def diferenta(self) -> Decimal | None:
        """Exam minus school average: below zero, the school grades higher than the exam."""
        if self.media_examen is None or self.media_liceu is None:
            return None
        return self.media_examen - self.media_liceu


def rotunjeste(valoare: Decimal | None) -> float | None:
    return None if valoare is None else float(valoare.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _rata(promovati: Decimal, candidati: Decimal) -> float | None:
    return rotunjeste(promovati / candidati * _SUTA) if candidati else None


def _medie_ponderata(perechi: Iterable[tuple[Decimal | None, Decimal]]) -> Decimal | None:
    cu_valoare = [(v, p) for v, p in perechi if v is not None and p > 0]
    total = sum((p for _, p in cu_valoare), Decimal(0))
    return sum((v * p for v, p in cu_valoare), Decimal(0)) / total if total else None


def statistici_sesiune(rezultate: list[Rezultat]) -> dict[str, Any]:
    candidati = sum((r.candidati for r in rezultate), Decimal(0))
    promovati = sum((r.promovati for r in rezultate), Decimal(0))
    medii = [r.media_examen for r in rezultate if r.media_examen is not None]

    pe_raion: dict[str, list[Rezultat]] = defaultdict(list)
    for rez in rezultate:
        pe_raion[rez.raion].append(rez)

    return {
        "candidati": int(candidati),
        "promovati": int(promovati),
        "respinsi": int(sum((r.respinsi for r in rezultate), Decimal(0))),
        "rata_promovare": _rata(promovati, candidati),
        "media_examen": rotunjeste(_medie_ponderata((r.media_examen, r.candidati) for r in rezultate)),
        "mediana_examen": rotunjeste(statistics.median(medii)) if medii else None,
        "institutii": len({r.institutie_id for r in rezultate}),
        "diferenta": rotunjeste(diferenta_nationala(rezultate)),
        "raioane": {
            raion: {
                "institutii": len({r.institutie_id for r in grup}),
                "candidati": int(sum((r.candidati for r in grup), Decimal(0))),
                "promovati": int(sum((r.promovati for r in grup), Decimal(0))),
                "rata_promovare": _rata(
                    sum((r.promovati for r in grup), Decimal(0)), sum((r.candidati for r in grup), Decimal(0))
                ),
            }
            for raion, grup in sorted(pe_raion.items())
        },
    }


def diferenta_nationala(rezultate: list[Rezultat]) -> Decimal | None:
    return _medie_ponderata((r.diferenta, r.candidati) for r in rezultate)


def pozitie(diferenta: Decimal | None, nationala: Decimal | None) -> str | None:
    """Descriptive, never an accusation: how the school grades compared with the national gap."""
    if diferenta is None or nationala is None:
        return None
    abatere = diferenta - nationala
    if abatere < -TOLERANTA_POZITIE:
        return "mai_indulgent"
    if abatere > TOLERANTA_POZITIE:
        return "mai_sever"
    return "apropiat"


def evolutie(pe_sesiuni: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    campuri = ("candidati", "promovati", "rata_promovare", "media_examen", "diferenta", "institutii")
    return [{"an": an, **{c: s[c] for c in campuri}} for an, s in sorted(pe_sesiuni.items())]
