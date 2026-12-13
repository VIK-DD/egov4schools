"""Publishing: a ready import goes live as a versioned snapshot; a retraction puts the previous one back."""
import hashlib
import json

import pytest
from sqlalchemy import select

from app.importuri import StareNepotrivita, marcheaza_pregatit
from app.models import DecizieRand, Import, InregistrareAudit, Publicare, RandImport, StareImport
from app.publicare import FISIERE, NimicDeRetras, activeaza, publica, retrage, ultima_versiune_activa
from app.revizuire import corecteaza_rand, decide_rand
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import METADATE


def incarca_an(client, randuri, an: int) -> str:
    raspuns = client.post(
        "/api/importuri",
        files={"fisier": ("raport.pdf", pdf_cu_tabel(randuri), "application/pdf")},
        data=METADATE | {"sesiune_an": str(an)},
    )
    assert raspuns.status_code == 201, raspuns.text
    return raspuns.json()["id"]


def pregatit(client, sesiune, cont, randuri, an=2025, exclus=()) -> Import:
    id_import = incarca_an(client, randuri, an)
    for rand in sesiune.scalars(select(RandImport).where(RandImport.import_id == id_import)).all():
        if rand.denumire_bruta in exclus:
            decide_rand(sesiune, rand.import_id, rand.id, decizie=DecizieRand.EXCLUS, motiv="total", actor=cont)
        elif rand.decizie is None:
            decide_rand(sesiune, rand.import_id, rand.id, decizie=DecizieRand.NOUA, actor=cont)
    return marcheaza_pregatit(sesiune, id_import, actor=cont)


@pytest.fixture
def director(tmp_path):
    return tmp_path / "publicat"


def publica_si_activeaza(sesiune, importul, cont, director) -> Publicare:
    pub = publica(sesiune, importul.id, actor=cont, director=director)
    sesiune.flush()
    activeaza(director, ultima_versiune_activa(sesiune))
    return pub


def curent(director, nume="licee.json") -> dict:
    return json.loads((director / "curent" / nume).read_text(encoding="utf-8"))


def test_a_ready_import_goes_live_as_a_versioned_snapshot(operator_autentificat, sesiune, cont, director):
    importul = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')])

    pub = publica_si_activeaza(sesiune, importul, cont, director)

    assert importul.stare is StareImport.PUBLICAT and pub.import_id == importul.id
    assert sorted(p.name for p in (director / "versiuni" / f"v{pub.versiune}").iterdir()) == sorted(FISIERE)
    date = curent(director)
    assert (date["provenienta"], date["versiune"], date["sesiuni"]) == ("ance", pub.versiune, [2025])
    [liceu] = date["licee"]
    assert (liceu["id"], liceu["profiluri"], liceu["limbi"]) == ("lt-chisinau-alfa", [], [])
    assert liceu["sesiuni"] == [{
        "an": 2025, "candidati": 50, "promovati": 40, "respinsi": 10, "rataPromovare": 80.0,
        "mediaExamen": 7.5, "mediaLiceu": 8.0, "diferenta": -0.5,
    }]
    assert [a.actiune for a in sesiune.scalars(select(InregistrareAudit))][-1] == "publicare"


def test_the_snapshot_hash_covers_every_file(operator_autentificat, sesiune, cont, director):
    importul = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')])
    pub = publica_si_activeaza(sesiune, importul, cont, director)

    amprenta = hashlib.sha256()
    for nume in FISIERE:
        amprenta.update(nume.encode() + b"\0" + (director / "curent" / nume).read_bytes())
    assert pub.sha256_snapshot == amprenta.digest()


def test_excluded_rows_stay_out_and_statistics_come_with_the_snapshot(operator_autentificat, sesiune, cont, director):
    importul = pregatit(
        operator_autentificat, sesiune, cont,
        [rand_raport(1, 'Liceul Teoretic "Alfa"'), rand_raport(2, "TOTAL", candidati=100, promovati=80)],
        exclus=("TOTAL",),
    )
    publica_si_activeaza(sesiune, importul, cont, director)

    assert [l["id"] for l in curent(director)["licee"]] == ["lt-chisinau-alfa"]
    statistici = curent(director, "statistici.json")
    assert statistici["sesiuni"]["2025"]["candidati"] == 50
    assert statistici["pozitii"]["2025"]["lt-chisinau-alfa"] == {"diferenta": -0.5, "pozitie": "apropiat"}


def test_corrected_values_are_published_and_the_correction_is_disclosed(operator_autentificat, sesiune, cont, director):
    gresit = rand_raport(1, 'Liceul Teoretic "Alfa"')
    gresit[6] = "9"
    id_import = incarca_an(operator_autentificat, [gresit], 2025)
    rand = sesiune.scalars(select(RandImport).where(RandImport.import_id == id_import)).one()
    corecteaza_rand(sesiune, rand.import_id, rand.id, camp="respinsi", valoare=__import__("decimal").Decimal("10"),
                    motiv="cifră citită greșit", actor=cont)
    decide_rand(sesiune, rand.import_id, rand.id, decizie=DecizieRand.NOUA, actor=cont)
    importul = marcheaza_pregatit(sesiune, id_import, actor=cont)

    publica_si_activeaza(sesiune, importul, cont, director)

    assert curent(director)["licee"][0]["sesiuni"][0]["respinsi"] == 10
    [corectie] = curent(director, "corectii.json")
    assert (corectie["institutie_id"], corectie["camp"], corectie["valoare_originala"], corectie["valoare_noua"]) == (
        "lt-chisinau-alfa", "respinsi", 9.0, 10.0
    )


def test_a_session_without_an_exam_average_is_published_with_none_not_invented(operator_autentificat, sesiune, cont, director):
    nimeni = rand_raport(1, 'Liceul Teoretic "Alfa"', promovati=0)
    nimeni[8] = nimeni[10] = ""
    importul = pregatit(operator_autentificat, sesiune, cont, [nimeni, rand_raport(2, 'Liceul "Beta"')])

    publica_si_activeaza(sesiune, importul, cont, director)

    alfa = next(l for l in curent(director)["licee"] if l["id"] == "lt-chisinau-alfa")
    assert alfa["sesiuni"][0] | {"rataPromovare": None} == {
        "an": 2025, "candidati": 50, "promovati": 0, "respinsi": 50, "rataPromovare": None,
        "mediaExamen": None, "mediaLiceu": 8.0, "diferenta": None,
    }
    assert curent(director, "statistici.json")["fara_medie_examen"] == [{"institutie_id": "lt-chisinau-alfa", "an": 2025}]
    assert curent(director, "statistici.json")["sesiuni"]["2025"]["candidati"] == 100


def test_publishing_a_session_again_replaces_the_earlier_import(operator_autentificat, sesiune, cont, director):
    primul = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')])
    publica_si_activeaza(sesiune, primul, cont, director)
    al_doilea = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"', candidati=60)])

    pub = publica_si_activeaza(sesiune, al_doilea, cont, director)

    assert (primul.stare, al_doilea.stare, pub.import_inlocuit_id) == (StareImport.INLOCUIT, StareImport.PUBLICAT, primul.id)
    assert curent(director)["licee"][0]["sesiuni"][0]["candidati"] == 60


def test_sessions_published_separately_are_both_in_the_snapshot(operator_autentificat, sesiune, cont, director):
    publica_si_activeaza(sesiune, pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')], an=2024), cont, director)
    publica_si_activeaza(sesiune, pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"', candidati=60)], an=2025), cont, director)

    assert curent(director)["sesiuni"] == [2024, 2025]
    assert [s["an"] for s in curent(director)["licee"][0]["sesiuni"]] == [2024, 2025]
    assert [e["an"] for e in curent(director, "statistici.json")["evolutie"]] == [2024, 2025]


def test_only_a_ready_import_can_be_published(operator_autentificat, sesiune, cont, director):
    id_import = incarca_an(operator_autentificat, [rand_raport(1, 'Liceul Teoretic "Alfa"')], 2025)

    with pytest.raises(StareNepotrivita):
        publica(sesiune, id_import, actor=cont, director=director)


def test_a_retraction_restores_the_previous_version_and_imports(operator_autentificat, sesiune, cont, director):
    primul = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')])
    v1 = publica_si_activeaza(sesiune, primul, cont, director)
    al_doilea = pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"', candidati=60)])
    v2 = publica_si_activeaza(sesiune, al_doilea, cont, director)

    retrasa = retrage(sesiune, actor=cont, motiv="cifre greșite în raport")
    sesiune.flush()
    activeaza(director, ultima_versiune_activa(sesiune))

    assert (retrasa.versiune, retrasa.retrasa) == (v2.versiune, True)
    assert (primul.stare, al_doilea.stare) == (StareImport.PUBLICAT, StareImport.RETRAS)
    assert curent(director)["versiune"] == v1.versiune


def test_retracting_the_only_version_takes_the_data_down(operator_autentificat, sesiune, cont, director):
    publica_si_activeaza(sesiune, pregatit(operator_autentificat, sesiune, cont, [rand_raport(1, 'Liceul Teoretic "Alfa"')]), cont, director)

    retrage(sesiune, actor=cont, motiv="publicat din greșeală")
    sesiune.flush()
    activeaza(director, ultima_versiune_activa(sesiune))

    assert not (director / "curent").exists()
    with pytest.raises(NimicDeRetras):
        retrage(sesiune, actor=cont, motiv="din nou")
