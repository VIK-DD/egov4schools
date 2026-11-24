from __future__ import annotations

from typing import Any

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL


def creeaza_motor(url: URL, **optiuni: Any) -> Engine:
    return create_engine(url, pool_pre_ping=True, **optiuni)
