"""Deciding rows: which institution a row belongs to, a new one, or none at all."""
import uuid

import pytest
from sqlalchemy import select

from app.importuri import StareNepotrivita
from app.models import DecizieRand, Import, InregistrareAudit, Institutie, RandImport, StareImport
from app.revizuire import DecizieInvalida, InstitutieNoua, decide_rand, id_institutie
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import incarca
from tests.db.fabrici import adauga, institutie

ALFA = dict(id="lt-chisinau-alfa", cheie="ALFA", denumire='Liceul Teoretic "Alfa"', localitate_cheie="CHISINAU")


@pytest.fixture
def rand(operator_autentificat, sesiune) -> RandImport:
    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"')]))
    return sesiune.scalars(select(RandImport)).one()


def decide(sesiune, rand, cont, decizie, **campuri) -> RandImport:
    return decide_rand(sesiune, rand.import_id, rand.id, decizie=decizie, actor=cont, **campuri)


def audit(sesiune, actiune: str) -> list[InregistrareAudit]:
    return list(sesiune.scalars(select(InregistrareAudit).where(InregistrareAudit.actiune == actiune)))


def test_a_row_can_be_given_an_existing_institution(sesiune, cont, rand):
    adauga(sesiune, institutie(**ALFA | dict(id="lt-chisinau-alfa-veche", cheie="ALFAVECHE")))

    decide(sesiune, rand, cont, DecizieRand.EXISTENTA, institutie_id="lt-chisinau-alfa-veche")

    assert (rand.decizie, rand.institutie_id, rand.decis_de) == (
        DecizieRand.EXISTENTA, "lt-chisinau-alfa-veche", cont.id
    )
    [intrare] = audit(sesiune, "rand_decis")
    assert intrare.entitate_id == str(rand.id) and intrare.utilizator_id == cont.id
    assert intrare.detalii["institutie_id"] == "lt-chisinau-alfa-veche"


def test_an_institution_missing_from_the_registry_is_refused(sesiune, cont, rand):
    with pytest.raises(DecizieInvalida, match="nu există"):
        decide(sesiune, rand, cont, DecizieRand.EXISTENTA, institutie_id="nimic")


def test_excluding_a_row_needs_a_reason(sesiune, cont, rand):
    with pytest.raises(DecizieInvalida, match="motiv"):
        decide(sesiune, rand, cont, DecizieRand.EXCLUS, motiv="  ")

    decide(sesiune, rand, cont, DecizieRand.EXCLUS, motiv="rând de total")

    assert (rand.decizie, rand.institutie_id, rand.motiv_decizie) == (DecizieRand.EXCLUS, None, "rând de total")


def test_a_new_institution_is_created_with_a_stable_id(sesiune, cont, rand):
    decide(sesiune, rand, cont, DecizieRand.NOUA)

    inst = sesiune.get(Institutie, "lt-chisinau-alfa")
    assert rand.institutie_id == inst.id
    assert (inst.cheie, inst.localitate_cheie, inst.tip) == ("ALFA", "CHISINAU", "liceu_teoretic")
    assert [i.entitate_id for i in audit(sesiune, "institutie_creata")] == [inst.id]


def test_the_new_institution_takes_the_names_the_operator_gives(sesiune, cont, rand):
    decide(
        sesiune, rand, cont, DecizieRand.NOUA,
        noua=InstitutieNoua(denumire="Liceul Teoretic „Alfa”", raion="Chișinău", localitate="Chișinău"),
    )

    inst = sesiune.get(Institutie, rand.institutie_id)
    assert (inst.denumire, inst.raion, inst.localitate) == ("Liceul Teoretic „Alfa”", "Chișinău", "Chișinău")


def test_a_taken_id_gets_a_suffix(sesiune, cont, rand):
    adauga(sesiune, institutie(**ALFA | dict(cheie="ALTCEVA")))

    decide(sesiune, rand, cont, DecizieRand.NOUA)

    assert rand.institutie_id == "lt-chisinau-alfa-2"


def test_a_new_institution_cannot_duplicate_one_in_the_same_locality(sesiune, cont, rand):
    adauga(sesiune, institutie(**ALFA | dict(id="lt-chisinau-alfa-veche")))

    with pytest.raises(DecizieInvalida, match="lt-chisinau-alfa-veche"):
        decide(sesiune, rand, cont, DecizieRand.NOUA)


def test_changing_a_new_institution_decision_removes_the_orphan(sesiune, cont, rand):
    decide(sesiune, rand, cont, DecizieRand.NOUA)
    adauga(sesiune, institutie(**ALFA | dict(id="lt-chisinau-alfa-veche", cheie="ALFAVECHE")))

    decide(sesiune, rand, cont, DecizieRand.EXISTENTA, institutie_id="lt-chisinau-alfa-veche")

    assert sesiune.get(Institutie, "lt-chisinau-alfa") is None
    assert [i.entitate_id for i in audit(sesiune, "institutie_stearsa")] == ["lt-chisinau-alfa"]


def test_deciding_new_twice_does_not_collide_with_itself(sesiune, cont, rand):
    decide(sesiune, rand, cont, DecizieRand.NOUA)
    decide(sesiune, rand, cont, DecizieRand.NOUA)

    assert rand.institutie_id == "lt-chisinau-alfa"


def test_a_name_without_a_proper_name_cannot_found_an_institution(operator_autentificat, sesiune, cont):
    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "Institutia Publica Liceul Teoretic")]))
    fara_nume = sesiune.scalars(select(RandImport)).one()

    with pytest.raises(DecizieInvalida, match="nume propriu"):
        decide(sesiune, fara_nume, cont, DecizieRand.NOUA)


def test_the_operator_can_override_a_machine_decision(operator_autentificat, sesiune, cont):
    adauga(sesiune, institutie(**ALFA))
    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"')]))
    automat = sesiune.scalars(select(RandImport)).one()
    assert automat.decizie is DecizieRand.EXISTENTA and automat.decis_de is None

    decide(sesiune, automat, cont, DecizieRand.EXCLUS, motiv="filială raportată separat")

    assert (automat.decizie, automat.decis_de) == (DecizieRand.EXCLUS, cont.id)
    assert audit(sesiune, "rand_decis")[0].detalii["anterior"] == {
        "decizie": "existenta", "institutie_id": "lt-chisinau-alfa"
    }


def test_rows_are_decided_only_while_the_import_is_under_review(sesiune, cont, rand):
    sesiune.get(Import, rand.import_id).stare = StareImport.PREGATIT
    sesiune.flush()

    with pytest.raises(StareNepotrivita):
        decide(sesiune, rand, cont, DecizieRand.EXCLUS, motiv="x")


def test_a_row_is_looked_up_within_its_import(sesiune, cont, rand):
    with pytest.raises(LookupError):
        decide_rand(sesiune, uuid.uuid4(), rand.id, decizie=DecizieRand.EXCLUS, motiv="x", actor=cont)


@pytest.mark.parametrize(
    ("tip", "localitate", "nume", "asteptat"),
    [
        ("liceu_teoretic", "Chișinău", "SPIRU HARET", "lt-chisinau-spiru-haret"),
        ("colegiu", "BĂLŢI", "MIHAI EMINESCU", "col-balti-mihai-eminescu"),
        (None, "Cricova", "NR. 1", "inst-cricova-nr-1"),
    ],
)
def test_institution_ids_are_slugs_of_type_locality_and_name(tip, localitate, nume, asteptat):
    assert id_institutie(tip, localitate, nume) == asteptat


# --- what a ready import teaches the registry --------------------------------


def test_a_ready_import_records_its_decided_names_as_aliases(operator_autentificat, sesiune, cont):
    from app.importuri import marcheaza_pregatit
    from app.models import Alias, DecizieRand as D

    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "LT ALFA"), rand_raport(2, "TOTAL")]))
    alfa, total = sesiune.scalars(select(RandImport).order_by(RandImport.pozitie)).all()
    decide(sesiune, alfa, cont, D.NOUA)
    decide(sesiune, total, cont, D.EXCLUS, motiv="rând de total")

    marcheaza_pregatit(sesiune, alfa.import_id, actor=cont)

    aliasuri = sesiune.execute(select(Alias.institutie_id, Alias.text_brut, Alias.import_id)).all()
    assert aliasuri == [(alfa.institutie_id, "LT ALFA", alfa.import_id)]


def test_the_next_report_with_the_same_name_matches_by_itself(operator_autentificat, sesiune, cont):
    from app.importuri import marcheaza_pregatit

    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "LT ALFA")]))
    primul = sesiune.scalars(select(RandImport)).one()
    decide(sesiune, primul, cont, DecizieRand.NOUA)
    marcheaza_pregatit(sesiune, primul.import_id, actor=cont)

    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, "LT ALFA", candidati=60)]))
    al_doilea = sesiune.scalars(select(RandImport).where(RandImport.import_id != primul.import_id)).one()

    assert (al_doilea.decizie, al_doilea.institutie_id) == (DecizieRand.EXISTENTA, primul.institutie_id)
