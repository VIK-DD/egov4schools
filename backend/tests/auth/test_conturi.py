"""Creating, disabling and re-keying accounts — and the audit trail each leaves."""
import pytest
from sqlalchemy import select

from app.conturi import ContExistent, ParolaSlaba, creeaza_cont, dezactiveaza_cont, schimba_parola
from app.models import InregistrareAudit, Rol, Utilizator
from app.securitate import verifica_parola

PAROLA = "parolă-lungă-de-test"


def jurnal(sesiune) -> list[InregistrareAudit]:
    return list(sesiune.scalars(select(InregistrareAudit).order_by(InregistrareAudit.id)))


def test_a_new_account_keeps_the_role_it_was_given(sesiune):
    cont = creeaza_cont(sesiune, "nou@example.md", "Nume Nou", PAROLA, Rol.ADMINISTRATOR)
    assert cont.rol is Rol.ADMINISTRATOR
    assert cont.activ


def test_the_password_is_stored_hashed_not_in_the_clear(sesiune):
    cont = creeaza_cont(sesiune, "nou@example.md", "Nume Nou", PAROLA, Rol.OPERATOR)
    assert PAROLA not in cont.parola_hash
    assert verifica_parola(cont.parola_hash, PAROLA)


def test_the_address_is_stored_in_lower_case(sesiune):
    cont = creeaza_cont(sesiune, "  Nume.Nou@Example.MD ", "Nume Nou", PAROLA, Rol.OPERATOR)
    assert cont.email == "nume.nou@example.md"


def test_the_same_address_cannot_be_used_twice(sesiune):
    creeaza_cont(sesiune, "nou@example.md", "Nume Nou", PAROLA, Rol.OPERATOR)
    with pytest.raises(ContExistent):
        creeaza_cont(sesiune, "NOU@example.md", "Altcineva", PAROLA, Rol.OPERATOR)


def test_a_short_password_is_refused(sesiune):
    with pytest.raises(ParolaSlaba):
        creeaza_cont(sesiune, "nou@example.md", "Nume Nou", "scurtă", Rol.OPERATOR)


def test_disabling_keeps_the_account_but_marks_it_inactive(sesiune, operator):
    dezactiveaza_cont(sesiune, operator.email, actor=operator)
    assert sesiune.get(Utilizator, operator.id) is not None
    assert not operator.activ


def test_changing_the_password_replaces_the_hash(sesiune, operator):
    vechi = operator.parola_hash
    schimba_parola(sesiune, operator.email, "altă-parolă-lungă", actor=operator)
    assert operator.parola_hash != vechi
    assert verifica_parola(operator.parola_hash, "altă-parolă-lungă")


def test_every_change_leaves_an_audit_entry(sesiune, operator):
    creeaza_cont(sesiune, "nou@example.md", "Nume Nou", PAROLA, Rol.OPERATOR, actor=operator)
    schimba_parola(sesiune, "nou@example.md", "altă-parolă-lungă", actor=operator)
    dezactiveaza_cont(sesiune, "nou@example.md", actor=operator)

    intrari = jurnal(sesiune)
    assert [i.actiune for i in intrari] == ["cont_creat", "parola_schimbata", "cont_dezactivat"]
    assert all(i.entitate == "utilizator" for i in intrari)


def test_the_audit_entry_never_carries_the_password(sesiune, operator):
    creeaza_cont(sesiune, "nou@example.md", "Nume Nou", PAROLA, Rol.OPERATOR, actor=operator)
    intrare = jurnal(sesiune)[-1]
    assert PAROLA not in str(intrare.detalii)
    assert intrare.detalii["email"] == "nou@example.md"


def test_the_first_account_can_be_created_without_an_actor(sesiune):
    creeaza_cont(sesiune, "primul@example.md", "Primul", PAROLA, Rol.ADMINISTRATOR)
    assert jurnal(sesiune)[-1].utilizator_id is None
