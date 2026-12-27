<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="eGov4Schools — compară liceele din Republica Moldova după rezultatele oficiale la bacalaureat">
</picture>

<br><br>

[![CI](https://github.com/VIK-DD/egov4schools/actions/workflows/ci.yml/badge.svg)](https://github.com/VIK-DD/egov4schools/actions/workflows/ci.yml)
[![Licență MIT](https://img.shields.io/badge/licen%C8%9B%C4%83-MIT-3DA639?style=flat-square)](LICENSE)
[![Ultimul commit](https://img.shields.io/github/last-commit/VIK-DD/egov4schools?style=flat-square&label=ultimul%20commit)](https://github.com/VIK-DD/egov4schools/commits/main)
[![Date](https://img.shields.io/badge/date-ANCE%202015%E2%80%932026-0058D2?style=flat-square)](data/README.md)
[![Fără conturi publice](https://img.shields.io/badge/date%20personale-niciuna-6E7781?style=flat-square)](#despre)

[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](src/)
[![React 19](https://img.shields.io/badge/React%2019-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](src/)
[![Vite](https://img.shields.io/badge/Vite-9135FF?style=for-the-badge&logo=vite&logoColor=white)](vite.config.ts)
[![MUD](https://img.shields.io/badge/MUD-design%20system-0058D2?style=for-the-badge)](docs/mud.md)
[![Python 3.13](https://img.shields.io/badge/Python%203.13-3776AB?style=for-the-badge&logo=python&logoColor=white)](backend/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](docs/api.md)
[![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL%2017-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](docs/backend.md#baza-de-date)
[![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)](docker-compose.yml)

<a href="mailto:breabin.victor@usm.md"><img src=".github/assets/email.svg" height="40" alt="Scrie pe breabin.victor@usm.md"></a>

**[Despre](#despre)** · **[Ce poți face](#ce-poți-face)** · **[Pornire rapidă](#pornire-rapidă)** · **[Structura](#structura-proiectului)** · **[Documentație](#documentație)** · **[Contribuie](#contribuie)**

</div>

> [!IMPORTANT]
> **Proiect civic independent.** Nu reprezintă Ministerul Educației și Cercetării (MEC),
> Agenția Națională pentru Curriculum și Evaluare (ANCE) sau Agenția de Guvernare Electronică (AGE).
> Fără rapoarte oficiale încărcate, aplicația arată **date demonstrative** și o bandă galbenă care spune asta.

---

## Despre

Părinții aleg un liceu după vorbe și după clasamente care circulă pe rețele.
**eGov4Schools** pune într-un singur loc rezultatele oficiale la bacalaureat, pe fiecare liceu
și pe fiecare sesiune, ca să poată fi comparate liniștit.

- **Doar date publice.** Rapoartele ANCE, 2015–2026, citite automat din PDF. Fiecare cifră păstrează
  legătura cu documentul de la sursă.
- **Un indicator pe care nu-l publică nimeni:** diferența dintre media pe anii de liceu și media
  la examen. Răspunde la „pot avea încredere în notele pe care școala le dă copilului meu?”.
  Se arată descriptiv („notează mai sever / mai indulgent decât media națională”), niciodată ca acuzație.
- **Fără conturi, fără date personale.** Site-ul public e static și se regenerează la fiecare publicare.
- **Construit pe [MUD](https://mud.egov.md)**, sistemul de design al statului, în temă deschisă și închisă.

## Ce poți face

### Pe site-ul public

| Ecran | Adresă | Ce vezi |
|---|---|---|
| 🏠 **Acasă** | `/` | liceele cu cele mai bune rezultate în ultima sesiune, raioanele, cifrele naționale |
| 🔎 **Licee** | `/licee` | toate liceele, cu căutare, filtre (raion, profil, limbă, prag) și sortare |
| ⚖️ **Comparație** | `/comparatie` | până la 3 licee unul lângă altul |
| 🏫 **Fișa liceului** | `/liceu/<id>` | evoluția pe sesiuni, disciplinele, diferența dintre note |
| 🇲🇩 **Situația națională** | `/national` | promovarea și distribuția mediilor pe toată țara |
| 📚 **Date și metodologie** | `/metodologie` | de unde vin datele, cum sunt prelucrate și ce nu pot spune |

### În panoul de administrare

Panoul (`/admin`) e pentru cei care încarcă datele, nu pentru public. Urmează drumul datelor:

```mermaid
flowchart LR
    A["📄 PDF ANCE"] --> B["Import<br/>extragere automată"]
    B --> C["Validare<br/>erori și avertismente"]
    C --> D["Revizuire<br/>un om decide ce nu e sigur"]
    D --> E["Publicare<br/>versiune nouă, datată"]
    E --> F["🌐 Site public<br/>licee.json + date deschise"]
```

Ecrane: Panou · Import · Coadă de revizuire · Instituții · Documente · Publicări · Jurnal · Conturi.
Două roluri (`operator`, `administrator`), audit pentru fiecare acțiune, nicio înregistrare publică.

### Cum se potrivesc instituțiile

Rapoartele ANCE nu au cod de instituție, iar același liceu e scris diferit de la an la an
(`CHIŞINĂU` / `CHIȘINĂU`, `"M.EMINESCU"` / „Mihai Eminescu”). Identitatea se reconstruiește
din denumire și localitate:

| Scor | Ce se întâmplă |
|---|---|
| **≥ 0,95** | potrivire automată |
| **≥ 0,80** | merge la un om, cu sugestie și motiv |
| **< 0,80** | instituție nouă |

Nu se ghicește niciodată o potrivire. Detaliile: [`docs/date.md`](docs/date.md).

## Stack

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/stack-dark.svg">
  <img src=".github/assets/stack-light.svg" width="100%" alt="Stack: React, TypeScript, Vite, MUD; Python, FastAPI, SQLAlchemy, pytest, uv; PostgreSQL, Docker, nginx, GitHub Actions">
</picture>

## Pornire rapidă

**Doar site-ul, cu date demonstrative** (Node 22):

```bash
npm install          # instalează și copiază MUD în public/mud/
npm run data:build   # generează public/data/licee.json
npm run dev          # http://localhost:5173
```

**Sistemul complet** (site, panou, API, bază de date), cu Docker:

```bash
cp .env.example .env              # pune o parolă în POSTGRES_PASSWORD
docker compose up -d --build      # http://localhost:8080
```

Primul cont de administrator și datele inițiale se creează din terminal, pașii sunt în
[`docs/prezentare.md`](docs/prezentare.md). Backend-ul pentru dezvoltare: [`docs/backend.md`](docs/backend.md).

<details>
<summary><b>Toate comenzile <code>npm run</code></b></summary>

| Comandă | Ce face |
|---|---|
| `dev` | site-ul și panoul, cu reîncărcare la salvare |
| `build` | verificare TypeScript + build de producție în `dist/` |
| `preview` | servește build-ul local |
| `typecheck` | doar verificarea TypeScript |
| `data:build` | construiește `public/data/licee.json` |
| `data:normalize` | arată normalizarea pe exemplele reale |
| `docs:links` | verifică linkurile din documentație |
| `db:up` | pornește PostgreSQL în Docker (`127.0.0.1:5433`) |
| `db:migrate` | aduce schema bazei la zi (Alembic) |
| `api:dev` | API-ul pe portul 8000, cu reîncărcare |
| `backend:test` | testele backend-ului (pytest) |

</details>

## Structura proiectului

```text
egov4schools/
├── src/                 site-ul public și panoul admin (React + TypeScript)
│   ├── pages/           un fișier pe ecran; pages/admin/ pentru panou
│   ├── components/      bucăți refolosite: antet, subsol, grafice, comparație
│   ├── lib/             date, router, statistici, formatare în română, tema
│   └── styles/          app.css, doar cu tokens MUD
├── backend/             API-ul și prelucrarea datelor (Python + FastAPI)
│   ├── app/pipeline/    PDF → rânduri → chei → potriviri, bibliotecă pură
│   ├── app/api/         rutele HTTP
│   ├── migrations/      schema bazei, pas cu pas (Alembic)
│   └── tests/           pytest: pipeline, bază, autentificare, API
├── scripts/             comenzi mici peste backend și pentru build
├── data/                lista rapoartelor ANCE; PDF-urile stau local în data/raw/
├── public/data/         setul de date servit de site
├── deploy/              configurația nginx
├── bot-telegram/        botul pentru testerii open beta (Telegram Serverless)
├── docs/                documentația, ghidul testerului, planurile pe etape
└── .github/             CI, Dependabot, șabloane, imaginile din README
```

| Folder | Ce face | Unde citești mai mult |
|---|---|---|
| [`src/`](src/) | interfața: ecranele publice, panoul admin, logica din browser | [`src/README.md`](src/README.md) |
| [`backend/`](backend/) | importul rapoartelor, revizuirea, conturile, publicarea | [`backend/README.md`](backend/README.md) |
| [`scripts/`](scripts/) | extragere, normalizare, potrivire din terminal; copierea MUD | [`scripts/README.md`](scripts/README.md) |
| [`data/`](data/) | sursele oficiale, cu amprentă SHA-256 pentru fiecare PDF | [`data/README.md`](data/README.md) |
| [`docs/`](docs/) | tot ce nu încape aici | [`docs/README.md`](docs/README.md) |
| [`deploy/`](deploy/) | cum servește nginx site-ul, `/admin`, `/data/` și `/api` | [`deploy/README.md`](deploy/README.md) |
| [`bot-telegram/`](bot-telegram/) | înscrierea testerilor, misiunile, rapoartele | [`bot-telegram/README.md`](bot-telegram/README.md) |

## Documentație

| Document | Despre |
|---|---|
| [Datele](docs/date.md) | cum ajunge un PDF ANCE pe site și de ce e nevoie de potrivire |
| [Backend](docs/backend.md) | baza de date, conturile, testele |
| [API](docs/api.md) | rutele, viața unui raport, publicarea |
| [MUD](docs/mud.md) | cum e încărcat sistemul de design, tema închisă, regula de stilizare |
| [Prezentarea](docs/prezentare.md) | sistemul complet pe un calculator, în 15 minute |
| [Ghidul testerului](docs/qa/ghid-tester.md) | scenariile de testare și cum raportezi o problemă |
| [Designul backend-ului](docs/superpowers/specs/2026-09-16-backend-design.md) | deciziile și etapele, în detaliu |

## Stadiul proiectului

- [x] Extragerea din PDF, testată pe toate cele 22 de rapoarte ANCE (2015–2026)
- [x] Registrul de instituții, cu identificatori stabili și tabel de alias-uri
- [x] Bază de date, conturi, import, revizuire, publicare versionată
- [x] Panoul de administrare complet
- [x] Ecranele publice: acasă, listă, comparație, fișă, situația națională, metodologie
- [x] Sistemul complet în Docker Compose
- [ ] Prima publicare cu date oficiale pe un site găzduit public
- [ ] Prezentarea proiectului la MEC

Ce s-a schimbat de la o versiune la alta: [`CHANGELOG.md`](CHANGELOG.md).

## Limitări declarate

Apar și pe site, pe pagina de metodologie:

- Media la bacalaureat **nu măsoară calitatea predării**: depinde și de elevii admiși.
- Un liceu care trimite la examen doar elevii pregătiți poate avea medie mare și puțini candidați.
- O singură sesiune nu este o tendință.
- Dotarea, profesorii și atmosfera școlii nu se văd în aceste date.
- Gimnaziile și școlile primare nu apar: nu au un examen național comparabil.

## Contribuie

- 🧪 **Vrei să testezi?** Citește [ghidul testerului](docs/qa/ghid-tester.md) și raportează cu formularul
  „Problemă găsită la testare” din [Issues](https://github.com/VIK-DD/egov4schools/issues/new/choose).
- 🛠️ **Vrei să scrii cod?** Regulile sunt în [`CONTRIBUTING.md`](CONTRIBUTING.md).
- 🔒 **Ai găsit o problemă de securitate?** Nu deschide issue public, vezi [`SECURITY.md`](SECURITY.md).

| Rol | Cine |
|---|---|
| Coordonare, back-end, front-end, date | [@VIK-DD](https://github.com/VIK-DD) |
| QA — testare | voluntari, care apar aici cu numele, dacă vor |

## Licențe

- **Codul:** [MIT](LICENSE).
- **MUD:** cod MIT, © 2026 e-Governance Agency of Moldova, [egov-moldova/design-system](https://github.com/egov-moldova/design-system);
  documentația și materialele vizuale de pe egov.md: CC BY-NC-ND 4.0.
- **Datele:** rapoarte publice MEC și ANCE, reutilizate cu menționarea sursei.

Dacă folosești proiectul într-o lucrare, [`CITATION.cff`](CITATION.cff) îți dă citarea gata făcută.

<details>
<summary><b>🇬🇧 In English</b></summary>
<br>

**eGov4Schools** is an independent civic project that lets parents in the Republic of Moldova compare
high schools (*licee*) using the official baccalaureate results published by ANCE, 2015–2026.
It reads the official PDF reports, rebuilds each school's identity across years (the reports carry no
institution code), sends uncertain matches to a human reviewer, and publishes a static site plus open data.
Its distinctive indicator is the gap between a school's own grades and the external exam grade.

Frontend: React 19, TypeScript, Vite, on MUD, Moldova's government design system.
Backend: Python 3.13, FastAPI, PostgreSQL 17. MIT licensed. Not affiliated with MEC, ANCE or AGE.

</details>

---

<div align="center">

<b>Calm, capable and yours</b> · Made in Moldova 🇲🇩

</div>
