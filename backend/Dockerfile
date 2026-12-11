# API eGov4Schools: FastAPI + uvicorn, dependencies exactly as in uv.lock.
FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

WORKDIR /app
# Dependencies first, so a code change does not reinstall them.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY . .
RUN uv sync --frozen --no-dev

# Uploaded reports and published snapshots live in volumes, outside anything nginx serves
# except the publication volume, which nginx mounts read-only.
RUN useradd --system --uid 10001 egov \
 && mkdir -p /srv/documente /srv/publicat \
 && chown egov /srv/documente /srv/publicat
USER egov
ENV DIRECTOR_DOCUMENTE=/srv/documente \
    DIRECTOR_PUBLICARE=/srv/publicat

EXPOSE 8000
# Migrations at every start: they are idempotent, and the API never runs on an older schema.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.api:creeaza_aplicatie --factory --host 0.0.0.0 --port 8000"]
