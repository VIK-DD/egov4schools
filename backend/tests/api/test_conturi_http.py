"""Accounts in the admin panel: administrators see them, switch them off and on, change roles, lift locks."""
from datetime import UTC, datetime, timedelta

import pytest

from app.models import Rol
from tests.api.conftest import autentifica
from tests.api.test_extragere import PROBLEMA


@pytest.fixture
def admin(client, administrator):
    return autentifica(client, administrator)


def test_an_administrator_lists_the_accounts(admin, cont):
    raspuns = admin.get("/api/conturi")

    assert raspuns.status_code == 200, raspuns.text
    assert [(c["email"], c["rol"], c["activ"], c["blocat"]) for c in raspuns.json()] == [
        ("admin@example.md", "administrator", True, False),
        ("operator@example.md", "operator", True, False),
    ]


def test_an_operator_cannot_manage_accounts(client, cont):
    operator = autentifica(client, cont)

    assert operator.get("/api/conturi").status_code == 403


def test_an_account_is_switched_off_and_on(admin, cont, sesiune):
    oprit = admin.post(f"/api/conturi/{cont.email}/dezactivare")
    assert (oprit.status_code, oprit.json()["activ"]) == (200, False)

    pornit = admin.post(f"/api/conturi/{cont.email}/activare")
    assert (pornit.status_code, pornit.json()["activ"]) == (200, True)


def test_a_role_is_changed(admin, cont):
    raspuns = admin.patch(f"/api/conturi/{cont.email}", json={"rol": "administrator"})

    assert (raspuns.status_code, raspuns.json()["rol"]) == (200, "administrator")


def test_a_lock_is_lifted(admin, cont, sesiune):
    cont.esecuri_autentificare = 5
    cont.blocat_pana_la = datetime.now(UTC) + timedelta(minutes=15)
    sesiune.flush()
    assert next(c for c in admin.get("/api/conturi").json() if c["email"] == cont.email)["blocat"] is True

    raspuns = admin.post(f"/api/conturi/{cont.email}/deblocare")

    assert (raspuns.status_code, raspuns.json()["blocat"]) == (200, False)
    assert cont.esecuri_autentificare == 0


@pytest.mark.parametrize(
    ("cerere", "corp"),
    [("post", None), ("patch", {"rol": "operator"})],
    ids=["dezactivare", "retrogradare"],
)
def test_an_administrator_cannot_lock_themselves_out(admin, administrator, cerere, corp):
    url = f"/api/conturi/{administrator.email}" + ("/dezactivare" if cerere == "post" else "")
    raspuns = getattr(admin, cerere)(url, **({"json": corp} if corp else {}))

    assert (raspuns.status_code, raspuns.headers["content-type"]) == (409, PROBLEMA)


def test_another_administrator_can_be_switched_off_and_demoted(admin, administrator, sesiune):
    from app.conturi import creeaza_cont

    al_doilea = creeaza_cont(sesiune, "admin2@example.md", "Al doilea", "parolă-lungă-de-test", Rol.ADMINISTRATOR)
    assert admin.post(f"/api/conturi/{al_doilea.email}/dezactivare").status_code == 200

    # The acting administrator stays active, so the panel never ends up with none.
    assert admin.patch(f"/api/conturi/{al_doilea.email}", json={"rol": "operator"}).status_code == 200


def test_an_unknown_account_is_not_found(admin):
    assert admin.post("/api/conturi/nimeni@example.md/dezactivare").status_code == 404
