"""Child-process entry for one extraction: `python -m app.extragere <id_import>`.

Run by the API under memory and time limits, so a hostile or broken PDF takes down only
this process. It opens its own database connection and records the outcome itself.
"""
from __future__ import annotations

import sys
import uuid

from sqlalchemy.orm import Session

from app.config import setari
from app.db import creeaza_motor
from app.importuri import extrage_import


def main(argumente: list[str]) -> int:
    id_import = uuid.UUID(argumente[0])
    motor = creeaza_motor(setari().database_url)
    try:
        with Session(motor) as sesiune:
            extrage_import(sesiune, id_import, director=setari().director_documente)
    finally:
        motor.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
