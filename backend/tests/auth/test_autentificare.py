"""Signing in: what the account remembers about failures, and how long a session lives."""
import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.autentificare import (
    DURATA_BLOCARE,
    DURATA_SESIUNE,
    MAX_ESECURI,
    AutentificareEsuata,
    autentifica,
    creeaza_sesiune,
    inchide_sesiune,
    sesiune_valida,
)
from app.conturi import creeaza_cont, dezactiveaza_cont
from app.models import InregistrareAudit, Rol, SesiuneAutentificare

PAROLA = "parolă-lungă-de-test"
GRESITA = "cu totul altă parolă"


@pytest.fixture
def cont(sesiune):
    return creeaza_cont(sesiune, "operator@example.md", "Operator", PAROLA, Rol.OPERATOR)


def esueaza(sesiune, cont, de_cate_ori: int) -> None:
    for _ in range(de_cate_ori):
        with pytest.raises(AutentificareEsuata):
            autentifica(sesiune, cont.email, GRESITA)


def test_the_right_password_returns_the_account(sesiune, cont):
    assert autentifica(sesiune, cont.email, PAROLA).id == cont.id


def test_the_address_is_matched_case_insensitively(sesiune, cont):
    assert autentifica(sesiune, "Operator@Example.MD", PAROLA).id == cont.id


def test_a_wrong_password_is_refused_and_counted(sesiune, cont):
    esueaza(sesiune, cont, 1)
    assert cont.esecuri_autentificare == 1


def test_an_unknown_address_fails_the_same_way(sesiune):
    with pytest.raises(AutentificareEsuata):
        autentifica(sesiune, "nimeni@example.md", PAROLA)


def test_a_successful_sign_in_clears_the_counter(sesiune, cont):
    esueaza(sesiune, cont, MAX_ESECURI - 1)
    autentifica(sesiune, cont.email, PAROLA)
    assert cont.esecuri_autentificare == 0
    assert cont.blocat_pana_la is None


def test_the_fifth_failure_locks_the_account(sesiune, cont):
    esueaza(sesiune, cont, MAX_ESECURI)
    assert cont.blocat_pana_la is not None
    ramas = cont.blocat_pana_la - datetime.now(UTC)
    assert timedelta() < ramas <= DURATA_BLOCARE


def test_while_locked_even_the_right_password_is_refused(sesiune, cont):
    esueaza(sesiune, cont, MAX_ESECURI)
    with pytest.raises(AutentificareEsuata):
        autentifica(sesiune, cont.email, PAROLA)


def test_after_the_lock_expires_the_right_password_works_again(sesiune, cont):
    esueaza(sesiune, cont, MAX_ESECURI)
    cont.blocat_pana_la = datetime.now(UTC) - timedelta(seconds=1)
    sesiune.flush()
    assert autentifica(sesiune, cont.email, PAROLA).id == cont.id


def test_a_disabled_account_cannot_sign_in(sesiune, cont):
    dezactiveaza_cont(sesiune, cont.email, actor=cont)
    with pytest.raises(AutentificareEsuata):
        autentifica(sesiune, cont.email, PAROLA)


def test_failures_and_sign_ins_both_reach_the_audit(sesiune, cont):
    esueaza(sesiune, cont, 1)
    autentifica(sesiune, cont.email, PAROLA)
    actiuni = [
        i.actiune for i in sesiune.scalars(select(InregistrareAudit).order_by(InregistrareAudit.id))
    ]
    assert actiuni[-2:] == ["autentificare_esuata", "autentificare"]


def test_the_session_stores_only_the_hash_of_its_token(sesiune, cont):
    token = creeaza_sesiune(sesiune, cont)
    stocate = list(sesiune.scalars(select(SesiuneAutentificare)))
    assert len(stocate) == 1
    assert stocate[0].token_hash == hashlib.sha256(token.encode()).digest()


def test_a_fresh_session_validates_to_its_owner(sesiune, cont):
    token = creeaza_sesiune(sesiune, cont)
    gasit = sesiune_valida(sesiune, token)
    assert gasit is not None and gasit.id == cont.id


def test_the_session_lasts_eight_hours(sesiune, cont):
    creeaza_sesiune(sesiune, cont)
    stocata = sesiune.scalars(select(SesiuneAutentificare)).one()
    assert stocata.expira_la - stocata.creat_la == DURATA_SESIUNE


def test_an_unknown_token_validates_to_nothing(sesiune, cont):
    creeaza_sesiune(sesiune, cont)
    assert sesiune_valida(sesiune, "token-inventat") is None


def test_an_expired_session_validates_to_nothing(sesiune, cont):
    token = creeaza_sesiune(sesiune, cont)
    stocata = sesiune.scalars(select(SesiuneAutentificare)).one()
    # Age the whole session: the database refuses an expiry earlier than the creation.
    stocata.creat_la = datetime.now(UTC) - DURATA_SESIUNE - timedelta(minutes=1)
    stocata.expira_la = datetime.now(UTC) - timedelta(minutes=1)
    sesiune.flush()
    assert sesiune_valida(sesiune, token) is None


def test_a_session_of_a_disabled_account_stops_validating(sesiune, cont):
    token = creeaza_sesiune(sesiune, cont)
    dezactiveaza_cont(sesiune, cont.email, actor=cont)
    assert sesiune_valida(sesiune, token) is None


def test_closing_a_session_removes_it(sesiune, cont):
    token = creeaza_sesiune(sesiune, cont)
    inchide_sesiune(sesiune, token)
    assert sesiune_valida(sesiune, token) is None
    assert list(sesiune.scalars(select(SesiuneAutentificare))) == []
