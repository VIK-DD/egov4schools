"""Alembic environment. The database URL comes from app settings (or the caller), never from alembic.ini."""
from alembic import context
from sqlalchemy import pool

from app.config import setari
from app.db import creeaza_motor
from app.models import Base

optiuni = {"target_metadata": Base.metadata, "compare_type": True}

if context.is_offline_mode():
    context.configure(dialect_name="postgresql", literal_binds=True, **optiuni)
    with context.begin_transaction():
        context.run_migrations()
else:
    url = context.config.attributes.get("url") or setari().database_url
    motor = creeaza_motor(url, poolclass=pool.NullPool)
    try:
        with motor.connect() as conexiune:
            context.configure(connection=conexiune, **optiuni)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        motor.dispose()
