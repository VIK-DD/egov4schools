# docs/ — documentația

Tot ce nu încape în [README](../README.md), pe teme.

## Pentru oricine

| Document | Despre |
|---|---|
| [`date.md`](date.md) | cum ajunge un PDF ANCE pe site și de ce e nevoie de potrivire |
| [`prezentare.md`](prezentare.md) | sistemul complet pe un calculator, în 15 minute, și ce spui despre limite |

## Pentru dezvoltatori

| Document | Despre |
|---|---|
| [`backend.md`](backend.md) | baza de date, conturile, CLI-ul, testele |
| [`api.md`](api.md) | toate rutele, viața unui raport, publicarea, erorile |
| [`mud.md`](mud.md) | cum e încărcat sistemul de design, tema închisă, regula de stilizare |

## Pentru testeri

| Document | Despre |
|---|---|
| [`qa/ghid-tester.md`](qa/ghid-tester.md) | scenariile pentru site și panou, cum raportezi o problemă |
| [`qa/raport-test-import.pdf`](qa/raport-test-import.pdf) | raportul de test pentru panou: 9 rânduri inventate, nu date reale |
| [`../bot-telegram/`](../bot-telegram/README.md) | botul pentru open beta: pornire, lansare, comenzi, texte pentru canal |

## Design și planuri

Cum a fost gândit backend-ul și în ce ordine s-a construit. Toate cele opt etape sunt gata.

| Document | Despre |
|---|---|
| [`superpowers/specs/2026-09-16-backend-design.md`](superpowers/specs/2026-09-16-backend-design.md) | deciziile, componentele, modelul de date, etapele |
| [Etapa 1 — Fundația backend](superpowers/plans/2026-09-16-etapa-1-fundatia-backend.md) | pipeline-ul mutat în bibliotecă, cu teste |
| [Etapa 2 — Baza de date](superpowers/plans/2026-09-16-etapa-2-baza-de-date.md) | PostgreSQL, modele, migrații, invarianți |
| [Etapa 3 — Autentificare și roluri](superpowers/plans/2026-09-18-etapa-3-autentificare.md) | conturi, sesiuni, blocare, audit |
| [Etapa 4 — API și import](superpowers/plans/2026-09-18-etapa-4-import.md) | încărcare, extragere în fundal, validare |
| [Etapa 5 — Potrivire și revizuire](superpowers/plans/2026-12-11-etapa-5-potrivire.md) | decizii, corecții, registru |
| [Etapa 6 — Statistici și publicare](superpowers/plans/2026-12-11-etapa-6-publicare.md) | versiuni, retragere, date deschise |
| [Etapa 7 — Panoul admin](superpowers/plans/2026-12-11-etapa-7-panou-admin.md) | panoul pe API-ul real |
| [Etapa 8 — Compose complet](superpowers/plans/2026-12-11-etapa-8-compose.md) | nginx, date inițiale, prezentare |
