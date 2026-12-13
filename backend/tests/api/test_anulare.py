"""Cancelling an import: it leaves the queue, and what it alone put in the registry goes with it."""
import pytest
from sqlalchemy import select

from app.importuri import StareNepotrivita, marcheaza_pregatit
from app.models import Alias, DecizieRand, Import, InregistrareAudit, Institutie, RandImport, StareImport
from app.revizuire import AnulareInvalida, anuleaza_import, decide_rand
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import PROBLEMA, incarca


def nou(client, sesiune, cont, *denumiri, candidati=50) -> Import:
    corp = incarca(client, pdf_cu_tabel([rand_raport(i, d, candidati=candidati) for i, d in enumerate(denumiri, 1)]))
    for rand in sesiune.scalars(select(RandImport).where(RandImport.import_id == corp["id"])).all():
        if rand.decizie is None:
            decide_rand(sesiune, rand.import_id, rand.id, decizie=DecizieRand.NOUA, actor=cont)
    return sesiune.get(Import, corp["id"])


def test_a_cancelled_import_takes_its_new_institutions_with_it(operator_autentificat, sesiune, cont):
    importul = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"')

    anuleaza_import(sesiune, importul.id, actor=cont, motiv="raport de test")

    assert importul.stare is StareImport.ANULAT
    assert sesiune.get(Institutie, "lt-chisinau-alfa") is None
    rand = sesiune.scalars(select(RandImport).where(RandImport.import_id == importul.id)).one()
    assert (rand.decizie, rand.institutie_id) == (None, None)
    intrare = sesiune.scalar(select(InregistrareAudit).where(InregistrareAudit.actiune == "import_anulat"))
    assert intrare.detalii == {"motiv": "raport de test", "din_starea": "revizuire", "institutii_sterse": ["lt-chisinau-alfa"]}


def test_an_institution_another_import_relies_on_stays(operator_autentificat, sesiune, cont):
    primul = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"')
    al_doilea = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"', candidati=60)
    rand = sesiune.scalars(select(RandImport).where(RandImport.import_id == al_doilea.id)).one()
    decide_rand(sesiune, al_doilea.id, rand.id, decizie=DecizieRand.EXISTENTA, institutie_id="lt-chisinau-alfa", actor=cont)

    anuleaza_import(sesiune, primul.id, actor=cont, motiv="dublură")

    assert sesiune.get(Institutie, "lt-chisinau-alfa") is not None


def test_a_ready_import_also_forgets_the_aliases_it_taught(operator_autentificat, sesiune, cont):
    importul = nou(operator_autentificat, sesiune, cont, "LT ALFA")
    marcheaza_pregatit(sesiune, importul.id, actor=cont)
    assert sesiune.scalars(select(Alias)).all()

    anuleaza_import(sesiune, importul.id, actor=cont, motiv="raport de test")

    assert sesiune.scalars(select(Alias)).all() == []
    assert sesiune.scalars(select(Institutie)).all() == []


def test_a_published_import_is_retracted_not_cancelled(operator_autentificat, sesiune, cont):
    importul = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"')
    importul.stare = StareImport.PUBLICAT
    sesiune.flush()

    with pytest.raises(StareNepotrivita):
        anuleaza_import(sesiune, importul.id, actor=cont, motiv="x")


def test_cancelling_needs_a_reason(operator_autentificat, sesiune, cont):
    importul = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"')

    with pytest.raises(AnulareInvalida):
        anuleaza_import(sesiune, importul.id, actor=cont, motiv="  ")


def test_cancelling_over_http(operator_autentificat, sesiune, cont):
    importul = nou(operator_autentificat, sesiune, cont, 'Liceul Teoretic "Alfa"')
    url = f"/api/importuri/{importul.id}/anulare"

    assert operator_autentificat.post(url, json={"motiv": ""}).headers["content-type"] == PROBLEMA
    raspuns = operator_autentificat.post(url, json={"motiv": "raport de test"})
    assert (raspuns.status_code, raspuns.json()["stare"]) == (200, "anulat")
    assert operator_autentificat.post(url, json={"motiv": "din nou"}).status_code == 409
