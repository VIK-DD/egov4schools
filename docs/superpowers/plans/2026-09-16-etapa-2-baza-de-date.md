# Etapa 2 — Baza de date: plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** PostgreSQL rulează local în Docker Compose, schema din spec (secțiunea 2) există prin migrații Alembic, iar invarianții importanți — inclusiv jurnalul de audit doar-adăugare — sunt impuși de baza de date și testați pe PostgreSQL real.

**Architecture:** `docker-compose.yml` la rădăcină, doar serviciul `db` deocamdată. Setările vin din mediu (`.env` la rădăcină, citit și de Compose, și de backend), deci parola există într-un singur loc. Modelele SQLAlchemy 2 sunt sursa schemei; migrația inițială e generată din ele, revizuită, și completată cu trigger-ul de audit. Testele DB rulează pe o bază creată la pornirea sesiunii; fiecare test rulează într-o tranzacție anulată la final.

**Tech Stack:** PostgreSQL 17, SQLAlchemy 2.0, Alembic 1.20, psycopg 3, pydantic-settings 2.

**Spec:** `docs/superpowers/specs/2026-09-16-backend-design.md`

## Global Constraints

- Dependențe noi, toate aprobate în spec: `sqlalchemy`, `alembic`, `psycopg[binary]`, `pydantic-settings`.
- PostgreSQL ascultă doar pe `127.0.0.1`. Parola nu intră în git: `.env` ignorat, `.env.example` publicat.
- Enum-urile se stochează ca text + `CHECK` (nu enum nativ), ca să se poată extinde cu o migrație simplă.
- Timpul: `timestamptz`, completat de server (`now()`).
- Utilizatorii nu se șterg (auditul îi referă); se dezactivează.
- `app/pipeline` rămâne neatins.
- Commit doar cu acordul utilizatorului.

## Rafinări față de spec (se reflectă în spec)

- Configurarea DB: `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
  în loc de `DATABASE_URL` — aceleași variabile servesc Compose și backend-ul.
- `randuri_import`: propunerea mașinii (`propunere`: auto/revizuire/noua, `motiv_potrivire`)
  e separată de decizia finală (`decizie`: existenta/noua/exclus, `motiv_decizie`).

## Structura fișierelor

| Fișier | Responsabilitate |
|---|---|
| `docker-compose.yml` | serviciul `db` (postgres:17-alpine, volum, healthcheck) |
| `.env.example`, `.gitignore` | variabilele locale; `.env` ignorat |
| `backend/app/config.py` | `Setari` din mediu; `database_url` construit, nu scris de mână |
| `backend/app/db.py` | `creeaza_motor(url)` |
| `backend/app/models.py` | tabelele și enum-urile |
| `backend/alembic.ini`, `backend/migrations/` | migrații; URL-ul vine din setări |
| `backend/tests/test_config.py` | setări fără DB |
| `backend/tests/db/baze.py`, `backend/tests/db/conftest.py` | baze temporare, migrare, sesiune în tranzacție |
| `backend/tests/db/test_migrari.py` | tabele, sincronizare modele↔migrații, dus-întors |
| `backend/tests/db/test_invarianti.py` | constrângeri și audit doar-adăugare |
| `package.json`, `README.md`, `CLAUDE.md`, spec | comenzi `db:up`, `db:migrate`; documentație |

---

### Task 1: Compose + setări

**Interfaces — Produces:**
- `Setari` (pydantic-settings): `postgres_host="localhost"`, `postgres_port=5433`, `postgres_db="egov4schools"`,
  `postgres_user="egov"`, `postgres_password: SecretStr` (obligatoriu); proprietatea `database_url -> sqlalchemy.engine.URL`
  (`postgresql+psycopg`).
- `setari() -> Setari` (cache).
- `creeaza_motor(url: URL) -> Engine`.

- [ ] **Step 1:** Test `tests/test_config.py`: cu variabilele de mediu setate (monkeypatch), `database_url`
  are driverul, gazda, portul, baza și parola corecte; `repr(Setari)` nu conține parola; fără parolă → `ValidationError`
  (cu `_env_file=None`, ca să nu citească `.env`).
- [ ] **Step 2:** Rulează → FAIL (`No module named 'app.config'`).
- [ ] **Step 3:** `app/config.py`, `app/db.py`.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** `docker-compose.yml`, `.env.example`, `.env` local cu parolă aleatoare, `.env` în `.gitignore`;
  `npm run db:up` (`docker compose up -d --wait db`) → serviciul `healthy`.
- [ ] **Step 6:** Commit: `feat(db): local PostgreSQL service and settings`.

### Task 2: Modele, Alembic, migrația inițială

**Interfaces — Produces:**
- `Base` (naming convention pentru constrângeri), enum-uri `Rol`, `StareImport`, `DecizieRand`; `propunere` refolosește
  `app.pipeline.match.Decizie`; `CAMPURI_NUMERICE`.
- Modele: `Utilizator`, `SesiuneAutentificare`, `Institutie`, `Alias`, `Document`, `Import`, `RandImport`,
  `Corectie`, `Publicare`, `InregistrareAudit`.
- `tests/db/baze.py`: `url_test(sufix) -> URL`, `baza_temporara(url)` (context manager: DROP/CREATE, apoi DROP;
  mesaj clar dacă PostgreSQL nu răspunde), `migreaza(url, tinta="head")`, `coboara(url, tinta="base")`.
- Fixture-uri: `motor` (sesiune pytest; bază `<db>_test` migrată), `sesiune` (tranzacție anulată la final).
- `migrations/env.py` ia URL-ul din `config.attributes["url"]`, altfel din `setari()`.

- [ ] **Step 1:** `tests/db/test_migrari.py`: toate cele 10 tabele există după migrare; `compare_metadata` între
  modele și baza migrată nu găsește diferențe; upgrade → downgrade base → upgrade pe o bază separată reușește.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `app/models.py` (coloane, chei, indecși — fără constrângerile din Task 3), `alembic.ini`,
  `migrations/env.py`, `migrations/script.py.mako`; generează `0001` cu `alembic revision --autogenerate`, revizuiește-l.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(db): schema models and initial migration`.

### Task 3: Invarianți impuși de bază

- [ ] **Step 1:** `tests/db/test_invarianti.py` — fiecare încălcare → eroare de la PostgreSQL:
  email cu majuscule; id de instituție care nu e slug; cheie goală; aceeași cheie în aceeași localitate;
  profil necunoscut; sha256 de altă lungime; document duplicat; `stare` necunoscută; două importuri `publicat`
  pe aceeași sesiune (dar `publicat` + `inlocuit` e permis); `decizie='existenta'` fără instituție;
  `exclus` fără motiv; decizie fără dată; corecție cu motiv gol; corecție pe câmp nenumeric;
  `UPDATE`, `DELETE`, `TRUNCATE` pe `jurnal_audit`; ștergerea unui utilizator care apare în audit.
- [ ] **Step 2:** Rulează → FAIL (constrângerile lipsesc).
- [ ] **Step 3:** Constrângerile în `models.py`; `0001` regenerat (nimic nu e încă publicat) și completat cu
  funcția + trigger-ele de audit (`BEFORE UPDATE OR DELETE`, `BEFORE TRUNCATE`), cu `downgrade` simetric.
- [ ] **Step 4:** Rulează toată suita → PASS.
- [ ] **Step 5:** Commit: `feat(db): database-enforced invariants and append-only audit`.

### Task 4: Comenzi și documentație

- [ ] **Step 1:** `package.json`: `db:up`, `db:migrate` (`uv run --directory backend alembic upgrade head`).
- [ ] **Step 2:** `npm run db:migrate` pe baza de dezvoltare → la zi; `npm run backend:test` → tot verde.
- [ ] **Step 3:** `README.md` (pornirea bazei), `CLAUDE.md` (reguli DB), spec (rafinările de mai sus, Etapa 2 bifată).
- [ ] **Step 4:** Commit: `docs: database setup and stage 2 notes`.
