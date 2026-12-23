"""Per-row checks: what stops an import from being published, and what only draws attention."""
import dataclasses
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import select

from app.importuri import ImportNepregatit, marcheaza_pregatit
from app.models import DecizieRand, Import, InregistrareAudit, RandImport, StareImport
from app.pipeline.extract import RandExtras, extrage
from app.validare import Problema, valideaza_rand
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import detaliu, incarca

RADACINA = Path(__file__).resolve().parents[3]

BUN = RandExtras(
    pagina=1,
    raion="CHISINAU",
    localitate="CHISINAU",
    denumire="Liceul Teoretic Alfa",
    candidati=50.0,
    promovati=40.0,
    respinsi=10.0,
    rata_promovare=80.0,
    media_examen=7.35,
    media_liceu=8.12,
    diferenta=0.77,
)


def cu(**campuri) -> RandExtras:
    return dataclasses.replace(BUN, **campuri)


def coduri(probleme: list[Problema]) -> list[tuple[str, bool]]:
    return [(p.cod, p.blocant) for p in probleme]


def test_a_coherent_row_has_no_problems():
    assert valideaza_rand(BUN) == []


# --- blocking ----------------------------------------------------------------


@pytest.mark.parametrize("denumire", ["", "   "])
def test_a_missing_name_blocks(denumire):
    assert coduri(valideaza_rand(cu(denumire=denumire))) == [("denumire_lipsa", True)]


def test_candidates_that_are_not_passed_plus_failed_block():
    probleme = valideaza_rand(cu(respinsi=11.0, rata_promovare=80.0))

    assert ("candidati_incoerenti", True) in coduri(probleme)


@pytest.mark.parametrize("camp", ["media_examen", "media_liceu"])
@pytest.mark.parametrize("valoare", [0.99, 10.01, 84.5])
def test_an_average_outside_one_to_ten_blocks(camp, valoare):
    probleme = valideaza_rand(cu(**{camp: valoare}))

    assert ("medie_in_afara_scalei", True) in coduri(probleme)


@pytest.mark.parametrize("valoare", [1.0, 10.0])
def test_the_ends_of_the_scale_are_allowed(valoare):
    assert valideaza_rand(cu(media_examen=valoare, media_liceu=valoare, diferenta=0.0)) == []


@pytest.mark.parametrize("camp", ["candidati", "promovati", "respinsi", "rata_promovare"])
def test_an_unreadable_count_or_rate_blocks(camp):
    probleme = valideaza_rand(cu(**{camp: None}))

    assert ("numar_necitibil", True) in coduri(probleme)
    assert any(camp in p.mesaj for p in probleme)


@pytest.mark.parametrize("camp", ["candidati", "promovati", "respinsi"])
def test_a_negative_count_blocks(camp):
    rand = cu(candidati=-5.0, promovati=-5.0, respinsi=0.0, rata_promovare=0.0)

    assert ("numar_negativ", True) in coduri(valideaza_rand(dataclasses.replace(rand, **{camp: -5.0})))


@pytest.mark.parametrize("camp", ["candidati", "promovati", "respinsi"])
def test_a_fractional_count_blocks(camp):
    assert ("numar_fractionar", True) in coduri(valideaza_rand(cu(**{camp: getattr(BUN, camp) + 0.5})))


def test_a_whole_count_written_as_a_float_is_fine():
    assert valideaza_rand(cu(candidati=50.0, promovati=40.0, respinsi=10.0)) == []


def test_an_unreadable_exam_average_blocks_when_someone_passed():
    assert ("numar_necitibil", True) in coduri(valideaza_rand(cu(media_examen=None)))


def test_no_exam_average_is_expected_when_nobody_passed():
    # ANCE leaves the cell empty when every candidate failed: 39 such rows in the real reports.
    rand = cu(promovati=0.0, respinsi=50.0, rata_promovare=0.0, media_examen=None, diferenta=None)

    assert valideaza_rand(rand) == []


def test_reports_before_2022_have_no_school_average_and_that_is_fine():
    assert valideaza_rand(cu(media_liceu=None, diferenta=None)) == []


# --- advisory ----------------------------------------------------------------


def test_a_pass_rate_more_than_a_tenth_of_a_point_off_is_advisory():
    probleme = valideaza_rand(cu(rata_promovare=80.2))

    assert coduri(probleme) == [("rata_diferita", False)]


@pytest.mark.parametrize("rata", [-1.0, 100.5, 735.0])
def test_a_pass_rate_outside_zero_to_hundred_blocks(rata):
    assert ("rata_in_afara_scalei", True) in coduri(valideaza_rand(cu(rata_promovare=rata)))


def test_a_pass_rate_within_rounding_is_accepted():
    # 41 / 51 = 80.392…: printed as 80.39.
    assert valideaza_rand(cu(candidati=51.0, promovati=41.0, respinsi=10.0, rata_promovare=80.39)) == []


def test_a_difference_that_is_not_the_gap_between_the_averages_is_advisory():
    assert coduri(valideaza_rand(cu(diferenta=0.5))) == [("diferenta_diferita", False)]


def test_the_difference_is_printed_without_a_sign_and_is_compared_as_such():
    # Exam 7.35 below school 8.12: ANCE prints 0.77, not -0.77.
    assert valideaza_rand(cu(diferenta=0.77)) == []
    assert valideaza_rand(cu(media_examen=8.12, media_liceu=7.35, diferenta=0.77)) == []


def test_a_negative_printed_difference_is_also_accepted():
    assert valideaza_rand(cu(diferenta=-0.77)) == []


# --- real reports ------------------------------------------------------------


SURSE = json.loads((RADACINA / "data" / "surse.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("sursa", SURSE, ids=lambda s: s["fisier"])
def test_published_ance_reports_have_no_blocking_problems(sursa):
    cale = RADACINA / "data" / "raw" / sursa["fisier"]
    if not cale.is_file():
        pytest.skip("raportul nu e descărcat în data/raw/")

    blocante = [(r.denumire, p.mesaj) for r in extrage(cale) for p in valideaza_rand(r) if p.blocant]

    assert blocante == []


# --- wired into extraction ---------------------------------------------------


def test_problems_are_saved_on_the_row(operator_autentificat, sesiune):
    gresit = rand_raport(2, "Liceul Teoretic Beta")
    gresit[6] = "9"  # respinsi: 40 + 9 ≠ 50

    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "Liceul Teoretic Alfa"), gresit]))

    randuri = list(sesiune.scalars(select(RandImport).order_by(RandImport.pozitie)))
    assert randuri[0].probleme == []
    assert [(p["cod"], p["blocant"]) for p in randuri[1].probleme] == [("candidati_incoerenti", True)]
    assert randuri[1].probleme[0]["mesaj"]


def test_the_import_reports_how_many_problems_it_has(operator_autentificat):
    gresit = rand_raport(2, "Liceul Teoretic Beta")
    gresit[6] = "9"
    abatere = rand_raport(3, "Liceul Teoretic Gama")
    abatere[7] = "85,00"  # 40 / 50 is 80 %

    importul = incarca(
        operator_autentificat, pdf_cu_tabel([rand_raport(1, "Liceul Teoretic Alfa"), gresit, abatere])
    )

    dupa = detaliu(operator_autentificat, importul["id"])
    assert (dupa["probleme_blocante"], dupa["avertismente"]) == (1, 1)


# --- the gate to `pregatit` --------------------------------------------------


def decide_toate(sesiune, importul: Import, actor) -> None:
    id_actor = actor.id
    randuri = list(sesiune.scalars(select(RandImport).where(RandImport.import_id == importul.id)))
    # A query between the assignments would autoflush a half-decided row past its check constraint.
    with sesiune.no_autoflush:
        for rand in randuri:
            rand.decizie = DecizieRand.EXCLUS
            rand.motiv_decizie = "test"
            rand.decis_de = id_actor
            rand.decis_la = datetime.now(UTC)
    sesiune.flush()


def import_cu(operator_autentificat, sesiune, randuri) -> Import:
    corp = incarca(operator_autentificat, pdf_cu_tabel(randuri))
    return sesiune.get(Import, corp["id"])


def test_an_import_with_blocking_problems_cannot_become_ready(operator_autentificat, sesiune, cont):
    gresit = rand_raport(1, "Liceul Teoretic Alfa")
    gresit[6] = "9"
    importul = import_cu(operator_autentificat, sesiune, [gresit])
    decide_toate(sesiune, importul, cont)

    with pytest.raises(ImportNepregatit, match="1 rând cu probleme blocante"):
        marcheaza_pregatit(sesiune, importul.id, actor=cont)

    assert importul.stare is StareImport.REVIZUIRE


def test_an_import_with_undecided_rows_cannot_become_ready(operator_autentificat, sesiune, cont):
    importul = import_cu(operator_autentificat, sesiune, [rand_raport(1, "Liceul Teoretic Alfa")])

    with pytest.raises(ImportNepregatit, match="1 rând fără decizie"):
        marcheaza_pregatit(sesiune, importul.id, actor=cont)


def test_a_clean_import_with_every_row_decided_becomes_ready_and_is_audited(
    operator_autentificat, sesiune, cont
):
    importul = import_cu(operator_autentificat, sesiune, [rand_raport(1, "Liceul Teoretic Alfa")])
    decide_toate(sesiune, importul, cont)

    marcheaza_pregatit(sesiune, importul.id, actor=cont)

    assert importul.stare is StareImport.PREGATIT
    intrare = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "import_pregatit"))
    assert intrare.entitate_id == str(importul.id)
    assert intrare.utilizator_id == cont.id


def test_advisories_alone_do_not_stop_an_import_from_becoming_ready(operator_autentificat, sesiune, cont):
    abatere = rand_raport(1, "Liceul Teoretic Alfa")
    abatere[7] = "85,00"
    importul = import_cu(operator_autentificat, sesiune, [abatere])
    decide_toate(sesiune, importul, cont)

    marcheaza_pregatit(sesiune, importul.id, actor=cont)

    assert importul.stare is StareImport.PREGATIT


def test_only_an_import_under_review_can_become_ready(operator_autentificat, sesiune, cont):
    corp = incarca(operator_autentificat, b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n")
    importul = sesiune.get(Import, corp["id"])
    assert importul.stare is StareImport.EROARE

    with pytest.raises(ImportNepregatit, match="eroare"):
        marcheaza_pregatit(sesiune, importul.id, actor=cont)
