# Backend eGov4Schools — design

Data: 2026-09-16 · Stare: aprobat (secțiunea 1 explicit; secțiunile 2–6 delegate agentului)

## Context și scop

Proiectul nu a fost încă prezentat MEC. Ținta: un sistem complet, demonstrabil, pe care
MEC îl poate prelua. Scenariul de demonstrat:

> Un operator încarcă raportul ANCE (PDF). Sistemul extrage tabelul, validează rândurile,
> potrivește instituțiile cu registrul, trimite cazurile nesigure la revizuire umană,
> calculează statisticile, iar după aprobare publică datele pe site-ul public.

Asta redeschide decizia „panou admin abia după aprobarea MEC”. Riscul pe care îl semnala
decizia — să ghicim fluxul MEC — îl ocolim așa:

- fluxul construit e al **datelor** (import → validare → revizuire → publicare), nu al MEC;
- rolurile și aprobările rămân minime și ușor de schimbat;
- integrările care cer statut de instituție publică (MPass, MCloud) stau în spatele unor
  adaptoare și nu se implementează acum.

## Decizii

| Subiect | Decizie | Motiv |
|---|---|---|
| Limbaj | Python 3.13, FastAPI, gestionat cu uv | pipeline-ul e deja Python |
| Bază de date | PostgreSQL 17, SQLAlchemy 2, Alembic | relațional: registru, alias-uri, audit |
| Arhitectură | API doar pentru admin; site-ul public rămâne static, regenerat la publicare | datele se schimbă anual; site-ul public nu depinde de DB |
| Procesare PDF | în proces, în fundal, starea în DB | un raport = câteva secunde; o coadă nu aduce nimic |
| Găzduire demo | Docker Compose local (db · api · web/nginx) | fără cost, fără dependență de rețea; portabil pe MCloud |
| Autentificare | conturi locale pentru operatori, adaptor pentru MPass | MPass cere instituție publică |
| Public | fără conturi, fără date personale — neschimbat | decizie existentă |

## 1. Componente

```
backend/
  pyproject.toml, uv.lock, .python-version
  app/
    main.py          aplicația FastAPI
    config.py        setări din mediu
    db.py            motor și sesiuni SQLAlchemy
    models.py        tabelele
    pipeline/        extract · normalize · match — bibliotecă pură, fără I/O de consolă
    importuri/       fluxul de import
    statistici/      calcule pe sesiune
    publicare/       snapshot-uri JSON versionate
    auth/            parole, sesiuni, roluri, IdentityProvider
    audit/           jurnalul de acțiuni
    api/             rutele /api/admin/*
    cli.py           comenzi de administrare (creare cont etc.)
  migrations/        Alembic
  tests/
scripts/*.py         CLI subțiri peste backend/app/pipeline
src/                 site-ul public
src/admin/, admin.html   panoul admin, intrare Vite separată
docker-compose.yml
```

Dependențe aprobate — backend: `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`,
`psycopg[binary]`, `pydantic-settings`, `pdfplumber`, `argon2-cffi`, `python-multipart`;
dev: `pytest`, `httpx`. Frontend: niciuna nouă. Fiecare etapă adaugă doar ce folosește.

## 2. Modelul de date

Identificatorii de domeniu rămân în română, ca în restul proiectului.

- **utilizatori** — id, email (unic), nume, parola_hash (argon2id), rol
  (`operator` | `administrator`), activ, esecuri_autentificare, blocat_pana_la, creat_la.
- **sesiuni_autentificare** — token_hash (PK, SHA-256 al tokenului), utilizator_id,
  creat_la, expira_la.
- **institutii** (registrul) — id (slug stabil, ex. `lt-chisinau-spiru-haret`), cheie,
  denumire, raion, localitate, localitate_cheie, tip, profiluri text[], limbi text[],
  creat_la, actualizat_la. Unic: (localitate_cheie, cheie).
- **aliasuri** — id, institutie_id, text_brut, import_id (sursa), creat_la.
  Unic: (institutie_id, text_brut).
- **documente** — id (uuid), nume_fisier, sha256 (unic), dimensiune, cale_stocare,
  url_sursa, descarcat_la, incarcat_de, incarcat_la.
- **importuri** — id (uuid), document_id, sesiune_an, stare, mesaj_eroare, creat_de,
  creat_la, actualizat_la. Index unic parțial: un singur import `publicat` pe sesiune.
- **randuri_import** — id, import_id, pagina, pozitie, raion, localitate, denumire_bruta,
  cheie, valorile numerice (candidati … diferenta), probleme (jsonb), decizie, scor,
  motiv, sugestii (jsonb), institutie_id, decis_de, decis_la.
- **corectii** — id, rand_id, camp, valoare_originala, valoare_noua, motiv, autor, creat_la.
- **publicari** — versiune (serial), creat_de, creat_la, sha256_snapshot, nota, retrasa.
- **jurnal_audit** — id, utilizator_id, actiune, entitate, entitate_id, detalii (jsonb),
  creat_la. **Doar adăugare**: un trigger respinge UPDATE și DELETE.

`profiluri` și `limbi` nu există în rapoartele ANCE. Le completează operatorul în
registru; necompletate, interfața afișează „nespecificat”, nu o valoare inventată.

## 3. Fluxul de import

Stări: `incarcat → extragere → (eroare | revizuire) → pregatit → publicat → (inlocuit | retras)`,
plus `anulat` din orice stare nepublicată.

1. **Încărcare.** Doar PDF (verificare pe semnătura `%PDF-`, nu pe extensie), maximum
   20 MB. Metadate obligatorii: sesiune, URL sursă, data descărcării. SHA-256 identic cu
   un document existent → 409 cu trimitere la importul existent. Fișierul se stochează
   în afara directorului servit, numit după amprentă.
2. **Extragere** în fundal, cel mult 300 de pagini. Eșecul trece importul în `eroare`,
   cu mesaj pentru operator.
3. **Validare** pe fiecare rând. Blocante: denumire lipsă, candidați ≠ promovați + respinși,
   medii în afara [1, 10], valori numerice necitibile. Avertismente: rata de promovare
   diferă cu peste 0,1 p.p. de cea calculată, diferența ≠ |media examen − media liceu|
   (ANCE tipărește diferența fără semn; sensul se ia din cele două medii).
4. **Potrivire**, doar în aceeași localitate normalizată:
   ≥ 0,95 și fără avertismente de normalizare → `auto`;
   ≥ 0,80 → `revizuire`, cu cel mult 3 sugestii;
   altfel → `noua`, care cere confirmare explicită.
   Operatorul poate schimba orice decizie, inclusiv una automată.
5. **Corecții** doar pentru erori de extragere: valoarea originală rămâne, motivul e
   obligatoriu, corecția intră în audit și se publică.
6. **Pregătit** = zero probleme blocante și fiecare rând decis.
7. **Publicare** (rol `administrator`): rezultatele sesiunii intră în snapshot; un import
   publicat anterior pentru aceeași sesiune devine `inlocuit`.

## 4. Statistici și publicare

Statisticile se calculează din rezultatele aprobate, niciodată introduse manual:

- pe sesiune: candidați, promovați, rata de promovare, media la examen ponderată cu
  numărul de candidați, mediana, numărul de instituții, distribuția pe raioane;
- diferența dintre medii la nivel național și poziția fiecărei instituții față de ea,
  formulată descriptiv („notează mai sever / mai indulgent decât media națională”);
- evoluția pe sesiuni.

Publicarea scrie, atomic (fișier temporar + rename):

```
publicat/versiuni/v{N}/licee.json · statistici.json · aliasuri.json · corectii.json
publicat/curent/  → aceleași fișiere, servite la /data/
```

`licee.json` păstrează schema `Dataset` din `src/lib/types.ts`, cu `provenienta: "ance"`
și un câmp nou `versiune`. Retragerea republică versiunea anterioară. Datele demo nu se
amestecă niciodată cu cele reale: publicarea scrie doar din DB.

## 5. Autentificare, roluri, audit, securitate

- Conturi create doar din CLI (`uv run python -m app.cli creeaza-utilizator`);
  fără înregistrare publică.
- Parole: argon2id, minimum 12 caractere.
- Sesiuni: token aleator de 32 de octeți în cookie `HttpOnly; Secure; SameSite=Strict;
  Path=/api`; în DB se păstrează doar hash-ul; expiră după 8 ore.
- CSRF: `SameSite=Strict` plus verificarea antetului `Origin` pe cererile care modifică.
- 5 autentificări eșuate → cont blocat 15 minute.
- Roluri: `operator` (încarcă, revizuiește, corectează, editează registrul);
  `administrator` (în plus: publică, retrage, gestionează conturi).
- Audit: fiecare acțiune care modifică scrie în jurnal în **aceeași tranzacție**.
- `IdentityProvider` — interfață cu o singură implementare acum (parolă locală);
  MPass (SAML) se adaugă ca a doua implementare.
- Secrete doar din mediu; `.env.example` în repo, `.env` ignorat.
- Nu se păstrează IP-uri sau alte date despre vizitatori.

## 6. Panou admin, erori, teste, configurare

**Panou admin** (React + MUD, după machetele din Figma „eGov4Schools — MUD”, ambele teme):
autentificare · importuri · import nou · detaliu import (probleme, coadă de revizuire,
previzualizare statistici) · registru · publicări · jurnal · conturi.

**Erori:** API-ul răspunde cu `application/problem+json` (RFC 9457), `detail` în română.
Nicio excepție înghițită; erorile de extragere se salvează pe import.

**Teste:** pytest. Pipeline-ul — teste unitare pe date sintetice. Rapoartele reale nu
intră în repo (aparțin ANCE); testul pe PDF real rulează doar dacă fișierul există în
`data/raw/`. Stratul DB și API — teste pe PostgreSQL real, bază separată, migrații rulate
la pornire.

**Configurare** (variabile de mediu): `DATABASE_URL`, `DIRECTOR_DOCUMENTE`,
`DIRECTOR_PUBLICARE`, `ORIGINE_PERMISA`, `COOKIE_SECURE`.

**Compose:** `db` (postgres:17-alpine, volum persistent) · `api` (python:3.13-slim + uv) ·
`web` (nginx: site public static, `/admin`, `/data/` din volumul de publicare, proxy `/api`).

## Etape

Fiecare etapă: plan → teste întâi → implementare → verificare → review → commit.

1. **Fundația backend** *(gata)* — proiect uv; pipeline-ul mutat în `app/pipeline` cu teste;
   `scripts/` devin CLI subțiri; bug-ul de potrivire pe localitate reparat.
2. **Baza de date** *(gata)* — Postgres în Compose, modele, migrații, invarianți impuși de
   bază și jurnal de audit doar-adăugare; comenzile `db:up` și `db:migrate`.
3. **Autentificare și roluri** *(gata)* — conturi, sesiuni, CLI, blocare, audit. Cookie-urile
   și verificarea `Origin` rămân pentru etapa 4, odată cu API-ul.
4. **Import** *(gata)* — încărcare, deduplicare, extragere în fundal, validare.
5. **Potrivire și revizuire** *(gata)* — decizii, corecții, instituții noi, registru.
6. **Statistici și publicare** *(gata)* — calcule, snapshot versionat, retragere, date deschise.
7. **Panoul admin** *(gata)* — după Figma, MUD, ambele teme.
8. **Compose complet** *(gata)* — nginx, date inițiale, scenariul de prezentare.
9. **Ecranele publice rămase** *(gata, înaintea rândului)* — comparație, fișă, situație
   națională, metodologie.

Rafinare la etapa 2: constrângerile nu se pliază peste migrația inițială, ci intră într-una
nouă (`0005`), cum s-a procedat și la registru (`0003`) — migrațiile deja aplicate nu se
rescriu.

Rafinări la etapa 4:

- PDF-ul se recunoaște după primii octeți (`%PDF-`), nu după nume.
- Corpul cererii e limitat înainte de parsare și de autentificare (20 MB + 1 MB pentru
  formular); fișierul e numărat, semnat cu SHA-256 și scris într-o singură trecere.
- `extragere` se salvează înainte de lucru, ca un proces oprit la mijloc să lase importul
  vizibil în starea aceea. Orice eșec, inclusiv o eroare internă, duce importul în `eroare`
  fără rânduri scrise pe jumătate.
- Limita de 300 de pagini se verifică parcurgând leneș arborele de pagini, fără a construi
  paginile.
- Rândurile stau cu propunerea `noua` până la potrivirea din etapa 5.
- Media la examen lipsă e normală când nimeni n-a promovat (ANCE lasă celula goală);
  media pe anii de liceu lipsește din rapoartele de până în 2019.
- `pregatit` cere zero rânduri blocante și fiecare rând decis; ruta HTTP vine cu deciziile,
  în etapa 5.
- Rămâne pentru etapa 8: extragerea într-un proces separat, cu limite de memorie și timp,
  și `client_max_body_size` în nginx.

Rafinări la etapa 5:

- Potrivirea rulează la extragere, pe registrul din DB. Un alias confirmat (text brut identic,
  aceeași localitate, o singură instituție) e potrivire sigură.
- `auto` e deja o decizie: `decizie = existenta`, `decis_la` setat, `decis_de` gol (mașina).
- `noua` creează instituția la decizie (constrângerea `decizie_cu_institutie` o cere), cu id
  `{tip}-{localitate}-{nume}` și sufix la coliziune; refuzată dacă cheia există deja în
  localitate sau denumirea n-are nume propriu. Redecizia șterge instituția rămasă fără rânduri.
- Aliasurile se scriu la `pregatit`, când deciziile sunt finale; unic `(institutie_id, text_brut)`
  vine în migrația `0006`.
- Corecțiile nu ating coloana extrasă; ultima corecție pe câmp dă valoarea efectivă, iar
  problemele rândului se recalculează pe valorile efective.
- Deciziile și corecțiile țin lacătul importului, deci nu se pot intercala cu trecerea în
  `pregatit`; după `pregatit` rândurile nu se mai schimbă (409).
- Registrul: se editează doar câmpurile descriptive (`denumire`, `raion`, `tip`, `profiluri`,
  `limbi`); id-ul, cheia și localitatea rămân identitatea.

Rafinări la etapa 6:

- Migrația `0007` leagă fiecare publicare de importul publicat și de cel înlocuit, ca retragerea
  să-i poată restaura. Se retrage doar ultima versiune activă.
- `curent` e un symlink spre `versiuni/v{N}`, înlocuit cu `os.replace` după commit și calculat
  din DB (ultima versiune neretrasă); versiunea se scrie sub nume temporar și se redenumește.
- Publicările și retragerile se serializează cu un advisory lock în Postgres.
- `diferenta` din `licee.json` = media examen − media liceu, cu semn, din valorile efective.
- Două rânduri decise spre aceeași instituție în aceeași sesiune se combină (sume, medii
  ponderate cu candidații).
- Sesiunile fără medie la examen intră în `licee.json` cu `mediaExamen: null` (`Sesiune.mediaExamen`
  e `number | null` în frontend) și sunt listate și în `statistici.json` → `fara_medie_examen`. Ele
  nu intră în media națională și nici în clasamentul după medie.
- Poziția față de diferența națională: `mai_indulgent` / `apropiat` / `mai_sever`, toleranță
  0,10 puncte.

Rafinare la etapa 7: ecranele panoului admin sunt deja construite, pe un strat de date
demonstrative (`src/lib/admin/demo.ts`). Etapa înlocuiește stratul cu apeluri reale;
machetele nu se redesenează.

Rafinări la etapa 7 (făcute):

- `demo.ts` a dispărut; ecranele citesc doar din API, prin `src/lib/admin/api.ts`.
- Conectarea e o poartă în fața panoului, nu o rută: 401 arată formularul.
- Rute noi pentru panou: `GET /api/panou`, `GET /api/jurnal`; importurile raportează și rândurile
  decise automat, nedecise și excluse.
- Revizuirea: „Amână” rămâne în interfață; anularea a dispărut (API-ul nu readuce un rând la
  nedecis); excluderea cere motiv; rândurile blocante au formular de corecție.
- „Documente” listează rapoartele ANCE încărcate; ordinele MEC nu au model și rămân în afara
  scopului.
- Rămân „în curând”: ecranele Instituții (API-ul există), Jurnal complet, Publicări, Conturi.

Rafinări la etapa 8 (făcute):

- Extragerea rulează în `python -m app.extragere`, cu `RLIMIT_AS` și timeout (setări
  `EXTRAGERE_*`); un copil oprit lasă importul în `eroare`, nu în `extragere`.
- nginx: `client_max_body_size 22m`; `/data/` din `curent`, cu datele demo ale build-ului ca
  rezervă cât timp nu s-a publicat nimic.
- `date-initiale`: doar licee, populația `absolventi`; prima sesiune întemeiază registrul și se
  publică, celelalte rămân în revizuire.
- Raionul instituțiilor întemeiate vine din raport, cu majuscule; se corectează din registru.

## În afara scopului

MPass, MSign, MCloud, patru ochi la publicare, API public live, notificări, încărcare
de fișiere non-PDF. Toate depind de decizii MEC/AGE.
