"""Checks on each extracted row.

Blocking problems keep an import from becoming `pregatit`; advisories are shown to the
operator but publishing can go ahead. Arithmetic is done in Decimal from the printed
values, so rounding in the report is not mistaken for an error.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from decimal import Decimal
from typing import Any

from app.pipeline.extract import RandExtras

_SCALA = (Decimal(1), Decimal(10))
# Reports print the pass rate with two decimals; anything past a tenth of a point is not rounding.
_TOLERANTA_RATA = Decimal("0.1")
# Each average is rounded to two decimals before the difference is printed.
_TOLERANTA_DIFERENTA = Decimal("0.01")
_CAMPURI_OBLIGATORII = ("candidati", "promovati", "respinsi", "rata_promovare")


@dataclass(frozen=True)
class Problema:
    cod: str
    mesaj: str
    blocant: bool

    def ca_json(self) -> dict[str, Any]:
        return asdict(self)


def _d(valoare: float | None) -> Decimal | None:
    return None if valoare is None else Decimal(str(valoare))


def _format(valoare: Decimal) -> str:
    return f"{valoare:.2f}".replace(".", ",")


def valideaza_rand(rand: RandExtras) -> list[Problema]:
    probleme: list[Problema] = []

    if not rand.denumire.strip():
        probleme.append(Problema("denumire_lipsa", "rândul nu are denumirea instituției", True))

    for camp in _CAMPURI_OBLIGATORII:
        if getattr(rand, camp) is None:
            probleme.append(Problema("numar_necitibil", f"valoarea „{camp}” lipsește sau nu e un număr", True))

    candidati, promovati, respinsi = _d(rand.candidati), _d(rand.promovati), _d(rand.respinsi)
    examen, liceu = _d(rand.media_examen), _d(rand.media_liceu)

    for nume, valoare in (("candidați", candidati), ("promovați", promovati), ("respinși", respinsi)):
        if valoare is not None and valoare < 0:
            probleme.append(Problema("numar_negativ", f"{nume} ({valoare:f}) nu poate fi negativ", True))
        # A count read as 62,5 is a misread cell (often a rate in the wrong column), not people.
        if valoare is not None and valoare != valoare.to_integral_value():
            probleme.append(Problema("numar_fractionar", f"{nume} ({valoare:f}) nu e un număr întreg", True))

    # With nobody passing, ANCE leaves the exam average empty; otherwise it must be there.
    if examen is None and promovati is not None and promovati > 0:
        probleme.append(Problema("numar_necitibil", "valoarea „media_examen” lipsește sau nu e un număr", True))

    if None not in (candidati, promovati, respinsi) and candidati != promovati + respinsi:
        probleme.append(
            Problema(
                "candidati_incoerenti",
                f"candidați ({candidati:f}) ≠ promovați ({promovati:f}) + respinși ({respinsi:f})",
                True,
            )
        )

    for nume, medie in (("media pe examen", examen), ("media pe anii de liceu", liceu)):
        if medie is not None and not _SCALA[0] <= medie <= _SCALA[1]:
            probleme.append(Problema("medie_in_afara_scalei", f"{nume} {_format(medie)} nu e între 1 și 10", True))

    rata = _d(rand.rata_promovare)
    if rata is not None and not Decimal(0) <= rata <= Decimal(100):
        probleme.append(Problema("rata_in_afara_scalei", f"rata de promovare {_format(rata)} % nu e între 0 și 100", True))
    if None not in (rata, promovati, candidati) and candidati > 0:
        calculata = promovati / candidati * 100
        if abs(calculata - rata) > _TOLERANTA_RATA:
            probleme.append(
                Problema(
                    "rata_diferita",
                    f"rata de promovare {_format(rata)} % diferă de cea calculată, {_format(calculata)} %",
                    False,
                )
            )

    diferenta = _d(rand.diferenta)
    # The report prints the gap without a sign; the direction comes from the two averages.
    if None not in (examen, liceu, diferenta) and abs(abs(examen - liceu) - abs(diferenta)) > _TOLERANTA_DIFERENTA:
        probleme.append(
            Problema(
                "diferenta_diferita",
                f"diferența {_format(abs(diferenta))} nu e distanța dintre medii, {_format(abs(examen - liceu))}",
                False,
            )
        )

    return probleme
