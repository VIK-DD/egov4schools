"""Account administration from the terminal.

    uv run --directory backend python -m app.cli creeaza-utilizator \\
        --email nume@example.md --nume "Nume Complet" --rol operator

Passwords are read with getpass, never taken as arguments: an argument would sit in the
shell history and in the process list.
"""
from __future__ import annotations

import argparse
import sys
from getpass import getpass
from pathlib import Path

from sqlalchemy.orm import Session

from app.conturi import (
    ContExistent,
    ContNecunoscut,
    ParolaSlaba,
    creeaza_cont,
    dezactiveaza_cont,
    gaseste_cont,
    listeaza_conturi,
    schimba_parola,
)
from app.config import setari
from app.db import creeaza_motor
from app.models import Rol
from app.securitate import LUNGIME_MAXIMA, LUNGIME_MINIMA


def _cere_parola() -> str:
    parola = getpass(f"Parolă ({LUNGIME_MINIMA}–{LUNGIME_MAXIMA} caractere): ")
    if parola != getpass("Repetă parola: "):
        raise SystemExit("Parolele nu coincid.")
    return parola


# Next to the repo locally; Compose mounts the same folder at /srv/date.
_DATE_IMPLICIT = Path("/srv/date") if Path("/srv/date").is_dir() else Path(__file__).resolve().parents[2] / "data"


def _sesiune() -> Session:
    return Session(creeaza_motor(setari().database_url))


def comanda_creeaza(argumente: argparse.Namespace) -> None:
    parola = _cere_parola()
    with _sesiune() as sesiune, sesiune.begin():
        cont = creeaza_cont(sesiune, argumente.email, argumente.nume, parola, Rol(argumente.rol))
        print(f"Cont creat: {cont.email} ({cont.rol.value})")


def comanda_listeaza(_: argparse.Namespace) -> None:
    with _sesiune() as sesiune:
        conturi = listeaza_conturi(sesiune)
        if not conturi:
            print("Niciun cont încă. Creează primul cu: creeaza-utilizator")
            return
        for cont in conturi:
            stare = "activ" if cont.activ else "dezactivat"
            print(f"{cont.email:<32} {cont.rol.value:<14} {stare:<11} {cont.nume}")


def comanda_dezactiveaza(argumente: argparse.Namespace) -> None:
    with _sesiune() as sesiune, sesiune.begin():
        dezactiveaza_cont(sesiune, argumente.email)
        print(f"Cont dezactivat: {argumente.email}")


def comanda_schimba_parola(argumente: argparse.Namespace) -> None:
    parola = _cere_parola()
    with _sesiune() as sesiune, sesiune.begin():
        schimba_parola(sesiune, argumente.email, parola)
        print(f"Parolă schimbată pentru {argumente.email}")


def comanda_date_initiale(argumente: argparse.Namespace) -> None:
    from app.date_initiale import incarca_date_initiale

    with _sesiune() as sesiune:
        cont = gaseste_cont(sesiune, argumente.email)
        if cont is None or not cont.activ:
            raise ContNecunoscut(f"nu există un cont activ pentru {argumente.email}")
        rezumat = incarca_date_initiale(
            sesiune,
            Path(argumente.date),
            actor=cont,
            director_documente=setari().director_documente,
            director_publicare=setari().director_publicare,
        )
    for r in rezumat:
        stare = r.stare.value if r.stare else "—"
        print(f"{r.sesiune}  {r.fisier:40}  {stare:10}  {r.randuri:4} rânduri  {r.automate:4} automat  {r.nedecise:4} de revizuit  {r.mesaj}")


def construieste_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="app.cli", description="Conturi eGov4Schools")
    subcomenzi = parser.add_subparsers(dest="comanda", required=True)

    creeaza = subcomenzi.add_parser("creeaza-utilizator", help="creează un cont")
    creeaza.add_argument("--email", required=True)
    creeaza.add_argument("--nume", required=True)
    creeaza.add_argument("--rol", choices=[r.value for r in Rol], default=Rol.OPERATOR.value)
    creeaza.set_defaults(functie=comanda_creeaza)

    listeaza = subcomenzi.add_parser("listeaza-utilizatori", help="arată conturile")
    listeaza.set_defaults(functie=comanda_listeaza)

    dezactiveaza = subcomenzi.add_parser("dezactiveaza-utilizator", help="oprește autentificarea")
    dezactiveaza.add_argument("--email", required=True)
    dezactiveaza.set_defaults(functie=comanda_dezactiveaza)

    parola = subcomenzi.add_parser("schimba-parola", help="pune o parolă nouă")
    parola.add_argument("--email", required=True)
    parola.set_defaults(functie=comanda_schimba_parola)

    initiale = subcomenzi.add_parser(
        "date-initiale", help="încarcă rapoartele ANCE din data/ (prima sesiune întemeiază registrul)"
    )
    initiale.add_argument("--email", required=True, help="contul de administrator în numele căruia se încarcă")
    initiale.add_argument("--date", default=str(_DATE_IMPLICIT), help="folderul cu surse.json și raw/")
    initiale.set_defaults(functie=comanda_date_initiale)

    return parser


def main(argumente: list[str] | None = None) -> int:
    parsate = construieste_parser().parse_args(argumente)
    try:
        parsate.functie(parsate)
    except (ContExistent, ContNecunoscut, ParolaSlaba, PermissionError) as eroare:
        print(f"Eroare: {eroare}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
