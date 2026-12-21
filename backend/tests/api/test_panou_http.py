"""The dashboard summary and the activity journal the admin panel opens on."""
from app.audit import scrie_audit
from tests.api.pdfuri import pdf_cu_tabel, rand_raport
from tests.api.test_extragere import incarca
from tests.db.fabrici import adauga, institutie

ALFA = dict(id="lt-chisinau-alfa", cheie="ALFA", denumire='Liceul Teoretic "Alfa"', localitate_cheie="CHISINAU")


def test_the_dashboard_counts_what_waits_for_a_human(operator_autentificat, sesiune):
    adauga(sesiune, institutie(**ALFA))
    importul = incarca(
        operator_autentificat,
        pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"'), rand_raport(2, 'Liceul Teoretic "Beta"')]),
    )

    raspuns = operator_autentificat.get("/api/panou")

    assert raspuns.status_code == 200, raspuns.text
    corp = raspuns.json()
    assert (corp["institutii"], corp["sesiuni_publicate"], corp["versiune_live"]) == (1, [], None)
    assert (corp["importuri_in_revizuire"], corp["randuri_nedecise"]) == (1, 1)
    assert corp["ultimul_import"]["id"] == importul["id"]
    assert (corp["ultimul_import"]["automate"], corp["ultimul_import"]["nedecise"], corp["ultimul_import"]["excluse"]) == (1, 1, 0)


def test_the_journal_names_who_did_what_newest_first(operator_autentificat, cont):
    incarca(operator_autentificat, pdf_cu_tabel([rand_raport(1, 'Liceul Teoretic "Alfa"')]))

    raspuns = operator_autentificat.get("/api/jurnal", params={"limita": 3})

    assert raspuns.status_code == 200, raspuns.text
    intrari = raspuns.json()
    assert len(intrari) == 3
    assert intrari[0]["actiune"] == "extragere_incheiata"
    assert {i["autor"] for i in intrari} == {cont.nume}


def test_older_journal_entries_come_page_by_page_before_a_given_entry(operator_autentificat, sesiune):
    for i in range(5):
        scrie_audit(sesiune, f"actiune_{i}", "test")
    sesiune.commit()

    prima = operator_autentificat.get("/api/jurnal", params={"limita": 2}).json()
    a_doua = operator_autentificat.get("/api/jurnal", params={"limita": 2, "inainte_de": prima[-1]["id"]}).json()

    assert [i["actiune"] for i in prima] == ["actiune_4", "actiune_3"]
    assert [i["actiune"] for i in a_doua] == ["actiune_2", "actiune_1"]


def test_both_need_a_signed_in_operator(client):
    assert (client.get("/api/panou").status_code, client.get("/api/jurnal").status_code) == (401, 401)
