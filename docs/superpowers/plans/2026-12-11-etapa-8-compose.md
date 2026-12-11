# Etapa 8 — Compose complet

Spec: secțiunile 1 și 6 („Compose”) și ce a rămas din etapa 4. Branch: `feat/etapa-8-compose`,
peste `feat/etapa-7-panou-admin`.

## Decizii

- **`api`**: `python:3.13-slim` + uv, dependențe din `uv.lock` (`--frozen --no-dev`); la pornire
  rulează migrațiile, apoi uvicorn. Rulează ca utilizator neprivilegiat.
- **Extragerea în proces separat**: fiecare raport se citește într-un subproces cu limită de
  memorie (`RLIMIT_AS`) și de timp; depășirea duce importul în `eroare`, cu mesaj. Testele
  păstrează extragerea în proces (`EXTRAGERE_IZOLATA=false`), ca să rămână în tranzacția testului.
- **`web`**: build Vite cu `VITE_ADMIN=1` (site public + `/admin`), servit de nginx. `/data/`
  vine din volumul de publicare (`curent`); fără nimic publicat, cade pe datele demo din build,
  care poartă banda de avertisment. Proxy `/api` → `api:8000`, `client_max_body_size` pe măsura
  limitei API-ului.
- **Date inițiale**: `python -m app.cli date-initiale` importă rapoartele de licee din
  `data/raw/` listate în `data/surse.json`. Prima sesiune întemeiază registrul (rândurile fără
  pereche devin instituții noi) și se publică; celelalte rămân în revizuire, cu potrivirile
  sigure deja făcute — exact coada pe care o arată prezentarea.
- **Scenariul de prezentare**: `docs/prezentare.md`, pas cu pas.

## Task-uri

1. Extragere izolată + setarea `EXTRAGERE_IZOLATA`.
2. `backend/Dockerfile`, `Dockerfile` (web), `deploy/nginx.conf`, `docker-compose.yml`.
3. `date-initiale` în CLI.
4. Pornire completă, verificare în browser; `docs/prezentare.md`, README, PR.
