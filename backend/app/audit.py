"""The audit trail.

Every change writes its entry through the caller's own session, so the trail lands in
the same transaction as the change itself: if one rolls back, so does the other. The
journal is append-only — the database refuses updates and deletes on it.
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import InregistrareAudit, Utilizator


def scrie_audit(
    sesiune: Session,
    actiune: str,
    entitate: str,
    entitate_id: str | None = None,
    detalii: dict[str, Any] | None = None,
    *,
    actor: Utilizator | None = None,
) -> InregistrareAudit:
    """`actor` is None only for what the CLI does before any account exists."""
    intrare = InregistrareAudit(
        utilizator_id=actor.id if actor else None,
        actiune=actiune,
        entitate=entitate,
        entitate_id=entitate_id,
        detalii=detalii or {},
    )
    sesiune.add(intrare)
    sesiune.flush()
    return intrare
