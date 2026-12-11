"""Extraction in a child process: a report that hangs or kills its reader leaves an error, not a stuck import."""
import sys
from contextlib import nullcontext

from app.importuri import extrage_izolat, porneste_extragerea
from app.models import StareImport
from tests.api.test_extragere import import_incarcat

__all__ = ["import_incarcat"]


def ruleaza(sesiune, importul, comanda, timp=5):
    porneste_extragerea(sesiune, importul.id)
    extrage_izolat(importul.id, deschide_sesiune=lambda: nullcontext(sesiune), timp=timp, memorie_mb=512, comanda=comanda)


def test_a_reader_that_overruns_its_time_is_stopped_and_reported(sesiune, import_incarcat):
    ruleaza(sesiune, import_incarcat, [sys.executable, "-c", "import time; time.sleep(30)"], timp=1)

    assert import_incarcat.stare is StareImport.EROARE
    assert "1 s" in import_incarcat.mesaj_eroare


def test_a_reader_that_dies_is_reported(sesiune, import_incarcat):
    ruleaza(sesiune, import_incarcat, [sys.executable, "-c", "raise SystemExit(9)"])

    assert import_incarcat.stare is StareImport.EROARE
    assert "s-a oprit" in import_incarcat.mesaj_eroare


def test_a_reader_that_finished_its_work_is_left_alone(sesiune, import_incarcat):
    # The child recorded its own outcome; the parent must not overwrite it.
    porneste_extragerea(sesiune, import_incarcat.id)
    import_incarcat.stare = StareImport.REVIZUIRE
    sesiune.flush()

    extrage_izolat(import_incarcat.id, deschide_sesiune=lambda: nullcontext(sesiune), timp=5, memorie_mb=512,
                   comanda=[sys.executable, "-c", "pass"])

    assert import_incarcat.stare is StareImport.REVIZUIRE
