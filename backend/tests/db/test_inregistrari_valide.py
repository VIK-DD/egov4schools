"""Guards against constraints that are stricter than the domain."""
from datetime import timedelta
from decimal import Decimal

from app.models import Corectie, DecizieRand, InregistrareAudit, Publicare, SesiuneAutentificare
from tests.db.fabrici import ACUM, adauga, institutie, rand


def test_valid_records_are_accepted(sesiune, operator, imp):
    inst = adauga(sesiune, institutie(profiluri=["real", "umanist"], limbi=["romana"]))
    potrivit = adauga(
        sesiune, rand(imp, decizie=DecizieRand.EXISTENTA, institutie_id=inst.id, decis_la=ACUM)
    )
    adauga(
        sesiune,
        rand(imp, pozitie=2, decizie=DecizieRand.EXCLUS, motiv_decizie="rând de total",
             decis_la=ACUM, decis_de=operator.id),
    )
    adauga(
        sesiune,
        Corectie(rand_id=potrivit.id, camp="candidati", valoare_originala=Decimal("6.2"),
                 valoare_noua=Decimal("62"), motiv="virgulă citită greșit", autor=operator.id),
    )
    adauga(
        sesiune,
        SesiuneAutentificare(token_hash=bytes(32), utilizator_id=operator.id,
                             expira_la=ACUM + timedelta(hours=8)),
    )
    adauga(sesiune, Publicare(import_id=imp.id, creat_de=operator.id, sha256_snapshot=bytes(32)))
    adauga(
        sesiune,
        InregistrareAudit(utilizator_id=operator.id, actiune="import.creat",
                          entitate="import", entitate_id=str(imp.id)),
    )
