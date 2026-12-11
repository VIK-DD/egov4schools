"""Corrections fix what extraction misread: the original stays, the reason is required."""
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.importuri import StareNepotrivita
from app.models import Corectie, Import, InregistrareAudit, RandImport, StareImport
from app.revizuire import CorectieInvalida, corecteaza_rand, valori_efective
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import incarca


@pytest.fixture
def gresit(operator_autentificat, sesiune) -> RandImport:
    rand = rand_raport(1, 'Liceul Teoretic "Alfa"')
    rand[6] = "9"  # respinsi: 40 + 9 ≠ 50
    incarca(operator_autentificat, pdf_cu_tabel([rand]))
    return sesiune.scalars(select(RandImport)).one()


def corecteaza(sesiune, rand, cont, camp="respinsi", valoare="10", motiv="cifră citită greșit") -> RandImport:
    return corecteaza_rand(
        sesiune, rand.import_id, rand.id, camp=camp, valoare=Decimal(valoare), motiv=motiv, actor=cont
    )


def test_a_correction_keeps_the_extracted_value_and_is_audited(sesiune, cont, gresit):
    corecteaza(sesiune, gresit, cont)

    assert gresit.respinsi == Decimal("9")
    corectie = sesiune.scalars(select(Corectie)).one()
    assert (corectie.camp, corectie.valoare_originala, corectie.valoare_noua, corectie.autor) == (
        "respinsi", Decimal("9"), Decimal("10"), cont.id
    )
    intrare = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "rand_corectat"))
    assert intrare.entitate_id == str(gresit.id)
    assert intrare.detalii == {
        "import_id": str(gresit.import_id), "camp": "respinsi", "original": "9.00", "nou": "10", "motiv": "cifră citită greșit"
    }


def test_problems_are_checked_again_on_the_corrected_values(sesiune, cont, gresit):
    assert [p["cod"] for p in gresit.probleme] == ["candidati_incoerenti"]

    corecteaza(sesiune, gresit, cont)

    assert gresit.probleme == []
    assert valori_efective(sesiune, gresit)["respinsi"] == Decimal("10")


def test_the_latest_correction_of_a_field_wins(sesiune, cont, gresit):
    corecteaza(sesiune, gresit, cont, valoare="10")
    corecteaza(sesiune, gresit, cont, valoare="11")

    assert valori_efective(sesiune, gresit)["respinsi"] == Decimal("11")
    assert [p["cod"] for p in gresit.probleme] == ["candidati_incoerenti"]
    # Every correction remembers what the report said, not what the previous correction said.
    assert {c.valoare_originala for c in sesiune.scalars(select(Corectie))} == {Decimal("9")}


@pytest.mark.parametrize(
    ("campuri", "mesaj"),
    [
        (dict(camp="denumire"), "câmp"),
        (dict(motiv="   "), "motiv"),
        (dict(valoare="100000000"), "valoare"),
        (dict(valoare="7.355"), "două zecimale"),
    ],
)
def test_invalid_corrections_are_refused(sesiune, cont, gresit, campuri, mesaj):
    with pytest.raises(CorectieInvalida, match=mesaj):
        corecteaza(sesiune, gresit, cont, **campuri)


def test_rows_are_corrected_only_while_the_import_is_under_review(sesiune, cont, gresit):
    sesiune.get(Import, gresit.import_id).stare = StareImport.PREGATIT
    sesiune.flush()

    with pytest.raises(StareNepotrivita):
        corecteaza(sesiune, gresit, cont)
