# backend/ — API și prelucrarea datelor

Python 3.13 + FastAPI + PostgreSQL 17, gestionat cu [uv](https://docs.astral.sh/uv/).
Primește rapoartele ANCE, le citește, lasă un om să decidă ce nu e sigur și publică
setul de date pe care îl citește site-ul.

← [Înapoi la README](../README.md) · [Backend în detaliu](../docs/backend.md) · [API](../docs/api.md)

## Pornire

```bash
cp ../.env.example ../.env      # o singură dată; pune o parolă
npm run db:up                   # PostgreSQL în Docker, pe 127.0.0.1:5433
npm run db:migrate              # schema la zi
npm run api:dev                 # http://localhost:8000/api/docs
npm run backend:test            # testele
```

Comenzile `npm run` se dau din rădăcina repo-ului.

## Cum curge un raport

```mermaid
flowchart LR
    U["api/importuri.py<br/>încărcare"] --> S["stocare.py<br/>PDF după SHA-256"]
    S --> X["extragere.py<br/>proces separat"]
    X --> P["pipeline/<br/>extract → normalize → match"]
    P --> V["validare.py"]
    V --> R["revizuire.py<br/>decizii și corecții"]
    R --> PB["publicare.py<br/>versiuni/vN/*.json"]
```

## Fișierele

### `app/` — logica

| Fișier | Ce face |
|---|---|
| `config.py` | setările, din `.env` (același fișier ca la Compose) |
| `db.py` | conexiunea la PostgreSQL |
| `models.py` | schema bazei de date, cu nume românești |
| `securitate.py` | parolele, cu argon2id |
| `autentificare.py` | conectarea, blocarea după încercări greșite, sesiunile |
| `conturi.py` | conturile; nu există înregistrare publică |
| `cli.py` | administrarea conturilor și datele inițiale, din terminal |
| `audit.py` | jurnalul de audit, în care doar se adaugă |
| `stocare.py` | rapoartele pe disc, numite după amprentă, în afara a ce servește web-ul |
| `importuri.py` | un import pe raport și stările prin care trece |
| `extragere.py` | extragerea unui raport, într-un proces cu limite de memorie și timp |
| `validare.py` | ce oprește publicarea și ce doar atrage atenția |
| `potrivire.py` | potrivirea rândurilor cu registrul din bază |
| `revizuire.py` | deciziile operatorului și corecțiile |
| `registru.py` | editarea registrului de instituții (identitatea nu se schimbă) |
| `statistici.py` | statisticile, calculate în `Decimal`, niciodată scrise de mână |
| `publicare.py` | scrie versiunea nouă de date și o pune live atomic |
| `date_initiale.py` | importul rapoartelor din `data/surse.json` pe o instalare nouă |

### `app/pipeline/` — bibliotecă pură

Fără bază de date, fără `print`, fără argumente. Scripturile din [`scripts/`](../scripts/) sunt doar comenzi peste ea.

| Fișier | Ce face |
|---|---|
| `extract.py` | tabelul de rezultate din PDF; recunoaște antetele vechi (9 coloane) și noi (11) |
| `normalize.py` | reduce o denumire la o cheie stabilă (diacritice, forme juridice, ghilimele) |
| `match.py` | compară cheia cu registrul, doar în aceeași localitate, și dă un scor |

### `app/api/` — rutele HTTP

| Fișier | Rute |
|---|---|
| `autentificare.py` | `/api/autentificare` |
| `importuri.py` | `/api/importuri` |
| `revizuire.py` | rândurile unui import, decizii, corecții |
| `institutii.py` | `/api/institutii` |
| `publicari.py` | publicare, retragere, previzualizarea statisticilor |
| `panou.py` | `/api/panou`, `/api/jurnal` |
| `conturi.py` | `/api/conturi` (administrator) |
| `dependinte.py`, `erori.py`, `limite.py` | sesiunea, rolul minim, erorile `problem+json`, limita corpului cererii |

Lista completă a rutelor: [`docs/api.md`](../docs/api.md#rutele).

### Restul

| Ce | Ce face |
|---|---|
| `migrations/versions/` | migrațiile Alembic, `0001`…`0007`; se adaugă, nu se rescriu |
| `tests/pipeline/` | extragerea, normalizarea și potrivirea, inclusiv pe rapoartele reale când sunt în `data/raw/` |
| `tests/db/` | invarianții impuși de bază, provocați unul câte unul |
| `tests/auth/` | parole, sesiuni, blocare |
| `tests/api/` | fiecare rută, de la încărcare la publicare |
| `Dockerfile` | imaginea serviciului `api` din Compose |
| `pyproject.toml`, `uv.lock` | dependențele, blocate |

## Reguli

- Fiecare etapă: întâi testele, apoi codul.
- Comentariile în engleză, puține. Numele din domeniu și textele pentru oameni, în română.
- `npm run backend:test` trece înainte de orice commit.
