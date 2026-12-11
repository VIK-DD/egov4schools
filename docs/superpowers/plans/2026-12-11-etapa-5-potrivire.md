# Etapa 5 — Potrivire și revizuire

Spec: `docs/superpowers/specs/2026-09-16-backend-design.md`, secțiunile 2 și 3 (pașii 4–6).
Branch: `feat/etapa-5-potrivire`. Fiecare task: teste întâi, apoi implementare,
`npm run backend:test` verde, commit + push.

## Decizii de design

- **Potrivirea rulează la extragere**, pe registrul din DB (instituții + aliasuri), doar în
  aceeași localitate normalizată. Un alias confirmat (text brut identic, aceeași localitate)
  e potrivire sigură.
- **`auto` e deja o decizie**: rândul primește `decizie = existenta`, instituția propusă,
  `decis_la` setat și `decis_de` gol (mașina). Operatorul o poate schimba ca pe oricare alta.
- **Decizii** doar cât importul e în `revizuire`:
  `existenta` (instituție din registru), `noua` (creează instituția acum — constrângerea
  `decizie_cu_institutie` o cere), `exclus` (motiv obligatoriu). O instituție creată ca
  `noua` și rămasă fără niciun rând după o redecizie se șterge.
- **Aliasurile se scriu la `pregatit`**, când deciziile sunt finale: fiecare rând decis
  `existenta`/`noua` adaugă (instituție, text brut, import) dacă nu există. Așa o redecizie
  nu lasă aliasuri greșite în urmă.
- **Corecții**: valoarea extrasă rămâne în rând; corecția (cea mai recentă pe câmp) dă
  valoarea efectivă. Problemele rândului se recalculează pe valorile efective.
- Fiecare decizie, corecție, instituție nouă sau editare de registru scrie în audit, în
  aceeași tranzacție.

## Task-uri

1. **Migrația 0006** — unic `(institutie_id, text_brut)` pe `aliasuri`, cum cere spec-ul.
2. **Potrivire la extragere** — `app/potrivire.py`: registrul din DB, aliasuri, propunere,
   scor, motiv, cel mult 3 sugestii; `auto` → decizie automată.
3. **Decizii** — `decide_rand`: existenta / noua (slug stabil, coliziuni) / exclus; curățarea
   instituției orfane; audit.
4. **Corecții** — `corecteaza_rand`: câmp numeric, valoare, motiv; probleme recalculate; audit.
5. **`pregatit` scrie aliasurile.**
6. **API revizuire** — `GET /api/importuri/{id}/randuri` (filtre, paginare),
   `POST …/randuri/{rand}/decizie`, `POST …/randuri/{rand}/corectii`, `POST …/{id}/pregatit`.
7. **API registru** — `GET /api/institutii` (localitate, căutare), `GET /api/institutii/{id}`
   (cu aliasuri), `PATCH /api/institutii/{id}` (denumire, raion, tip, profiluri, limbi).
8. **Documentație** — spec (etapa 5 gata + rafinări), README (rute), PR.
