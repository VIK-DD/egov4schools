# Etapa 1 — Fundația backend: plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Proiectul Python al backend-ului există, iar pipeline-ul de date (normalizare, potrivire, extragere) trăiește ca bibliotecă testată în `backend/app/pipeline`, cu defectele de potrivire reparate.

**Architecture:** `backend/` e un proiect uv (Python 3.13). `app/pipeline/` conține doar logică pură — fără consolă, fără DB. `scripts/*.py` rămân punctele de intrare din linia de comandă și importă biblioteca. Parsarea PDF e separată de I/O: `randuri_din_tabele()` primește tabele brute, deci se testează fără PDF-uri.

**Tech Stack:** Python 3.13, uv, pdfplumber, pytest.

**Spec:** `docs/superpowers/specs/2026-09-16-backend-design.md`

## Global Constraints

- Python `>=3.13`; mediul se gestionează doar cu uv.
- Dependențe în etapa asta: `pdfplumber` (runtime), `pytest` (dev). Nimic altceva.
- Comentarii și docstring-uri în engleză, puține. Identificatorii de domeniu rămân în română (`normalizeaza`, `potriveste`, `extrage`). Textele pentru oameni (avertismente, mesaje CLI) rămân în română.
- `app/pipeline/` nu face `print`, nu citește argumente, nu atinge DB.
- Praguri: `PRAG_AUTO = 0.95`, `PRAG_REVIZUIRE = 0.80`. Nu se ghicește nicio potrivire.
- Rapoartele ANCE nu intră în repo; testul pe PDF real rulează doar dacă `data/raw/*.pdf` există.
- `python3 scripts/normalize.py` trebuie să producă exact aceeași ieșire ca înainte.
- Commit doar cu acordul utilizatorului.

## Defecte reparate (reproduse pe codul vechi)

1. `scripts/match.py:61` compară localitatea cu `.upper()` → `CHIŞINĂU` (sedilă) ≠ `Chișinău`.
   Reprodus: rândul ANCE „SPIRU HARET / CHIŞINĂU”, cu instituția în registru, iese `noi: 1`.
2. `scripts/extract_ance.py` nu recunoaște antete pe mai multe rânduri („Total\ncandidați”)
   și poate atribui aceeași celulă la două câmpuri („Rata de promovare” → `promovati`).

Întăriri în același spirit („nu ghici”):
- chei cu numere diferite (`…NUMARUL1` vs `…NUMARUL2`) nu ajung niciodată la potrivire automată;
- două candidate peste pragul automat → revizuire, nu alegere arbitrară;
- cheie goală → niciun candidat, avertisment explicit;
- decizia se ia pe scorul nerotunjit (0,9496 nu mai devine 0,95);
- ghilimele englezești (“ ”) recunoscute; text Unicode descompus (NFD) tratat corect.

## Structura fișierelor

| Fișier | Responsabilitate |
|---|---|
| `backend/pyproject.toml`, `backend/.python-version`, `backend/uv.lock` | proiectul și dependențele |
| `backend/app/__init__.py`, `backend/app/pipeline/__init__.py` | pachete |
| `backend/app/pipeline/normalize.py` | denumire → cheie stabilă; localitate normalizată |
| `backend/app/pipeline/match.py` | registru indexat pe localitate; scor; decizie |
| `backend/app/pipeline/extract.py` | antet → coloane; tabele → rânduri; PDF → tabele |
| `backend/tests/pipeline/test_*.py` | teste pentru cele trei module |
| `scripts/normalize.py`, `scripts/match.py`, `scripts/extract_ance.py` | CLI subțiri |
| `package.json`, `.gitignore`, `README.md`, `CLAUDE.md` | comenzi, ignorări, documentație |

Codul complet al fiecărui fișier e cel din repo după execuție; mai jos sunt interfețele,
testele și pașii. (Implementarea s-a scris exact după aceste teste, în aceeași sesiune.)

---

### Task 1: Proiectul backend + normalizarea

**Files:**
- Create: `backend/pyproject.toml`, `backend/.python-version`, `backend/app/__init__.py`, `backend/app/pipeline/__init__.py`
- Create: `backend/app/pipeline/normalize.py`
- Test: `backend/tests/pipeline/test_normalize.py`
- Modify: `.gitignore` (`__pycache__/`, `.venv/`, `.pytest_cache/`)

**Interfaces:**
- Produces:
  - `normalizeaza(brut: str, localitate: str = "") -> Denumire`
  - `Denumire(brut, cheie, nume_propriu, tip: str | None, rest, avertismente: tuple[str, ...])` — frozen
  - `normalizeaza_localitate(localitate: str) -> str` — fără diacritice, majuscule, spații comprimate
  - `separa_localitatea(localitate: str, denumire: str) -> tuple[str, bool]` — NFC înainte de tăiere
  - `fara_diacritice(text: str) -> str`
  - constante `AVERT_LOCALITATE_LIPITA`, `AVERT_FARA_GHILIMELE`, `AVERT_INITIALA`, `AVERT_FARA_NUME`

- [x] **Step 1:** `pyproject.toml` (requires-python `>=3.13`, pytest cu `testpaths=["tests"]`, `pythonpath=["."]`), `.python-version` = `3.13`, pachetele goale, ignorările Python.
  Run: `cd backend && uv add pdfplumber && uv add --dev pytest` → `uv.lock` creat.
  Abatere: pe macOS 12 Intel, `pypdfium2` 5.x și `cryptography` ≥ 49 nu au wheel-uri →
  `[tool.uv] constraint-dependencies` le limitează doar pentru `darwin`/`x86_64`.
- [x] **Step 2:** Scrie `tests/pipeline/test_normalize.py` — cazuri:
  cele trei scrieri Spiru Haret → cheia `SPIRUHARET`; localitate lipită → separată, `rest == ""`,
  avertisment; aceeași în Unicode NFD → `rest == ""`; `REPUBLICAN` → `liceu_teoretic_republican`;
  `M.EMINESCU` → `MEMINESCU` + `AVERT_INITIALA`; „Mihai Eminescu” → fără avertismente;
  `“Ion Creangă”` → `IONCREANGA` fără avertismente; fără ghilimele → `AVERT_FARA_GHILIMELE`;
  doar tip + formă juridică → cheie goală + `AVERT_FARA_NUME`; patru scrieri ale Chișinăului → `CHISINAU`;
  `"Anenii  Noi"` → `ANENII NOI`.
- [x] **Step 3:** `uv run pytest tests/pipeline/test_normalize.py -q` → FAIL (`No module named 'app.pipeline.normalize'`).
- [x] **Step 4:** Implementează `app/pipeline/normalize.py` (logica din `scripts/normalize.py`, plus: ghilimele
  “ ”, NFC în `separa_localitatea`, `normalizeaza_localitate`, `AVERT_FARA_NUME`; tabelul sedilă→virgulă
  dispare fiindcă `fara_diacritice` le pliază deja pe amândouă).
- [x] **Step 5:** Rulează din nou → `14 passed`.
- [ ] **Step 6:** Commit (cu acordul utilizatorului): `feat(backend): uv project and tested name normalisation`.

---

### Task 2: Potrivirea cu registrul

**Files:**
- Create: `backend/app/pipeline/match.py`
- Test: `backend/tests/pipeline/test_match.py`

**Interfaces:**
- Consumes: `normalizeaza`, `normalizeaza_localitate` (Task 1)
- Produces:
  - `InstitutieRegistru(id: str, cheie: str, localitate: str)` — frozen
  - `Registru(institutii: Iterable[InstitutieRegistru])`, `.din_localitatea(localitate) -> Sequence[InstitutieRegistru]`
  - `Candidat(id: str, scor: float, motiv: str)` — frozen, scor nerotunjit
  - `Decizie(StrEnum)`: `AUTO="auto"`, `REVIZUIRE="revizuire"`, `NOUA="noua"`
  - `Potrivire(decizie, cheie, tip, candidati: tuple[Candidat, ...], avertismente)`, `.institutie_id -> str | None`
  - `scor(a, b) -> tuple[float, str]`, `potriveste(cheie, localitate, registru) -> list[Candidat]`,
    `clasifica(denumire, localitate, registru) -> Potrivire`
  - `PRAG_AUTO = 0.95`, `PRAG_REVIZUIRE = 0.80`, `MAX_SUGESTII = 3`

- [x] **Step 1:** Scrie `tests/pipeline/test_match.py` — cazuri: identic → `(1.0, "identic")`;
  inițială → `(0.90, "inițială expandată")`; `…NUMARUL1`/`…NUMARUL2` (raport 0,96) → sub `PRAG_AUTO`,
  motiv „numere diferite”; altă localitate → `[]`; `CHIŞINĂU`/`CHIȘINĂU`/`chisinau` → găsește Spiru Haret;
  rând ANCE exact → `AUTO` cu id; `M.EMINESCU` → `REVIZUIRE` cu sugestie; localitate lipită (scor 1.0)
  → `REVIZUIRE`; instituție necunoscută → `NOUA`, fără candidați; două intrări identice → `REVIZUIRE`;
  cheie goală vs intrare cu cheie goală → `NOUA`, fără candidați; cinci similare → primele 3, în ordine.
- [x] **Step 2:** Rulează → FAIL (`No module named 'app.pipeline.match'`).
- [x] **Step 3:** Implementează `app/pipeline/match.py`. Regula de decizie:
  niciun candidat ≥ 0,80 → `NOUA`; exact un candidat ≥ 0,95 și zero avertismente → `AUTO`; altfel `REVIZUIRE`.
- [x] **Step 4:** Rulează → `14 passed`.
- [ ] **Step 5:** Commit (cu acordul utilizatorului): `feat(backend): registry matching by normalised locality`.

---

### Task 3: Extragerea din PDF

**Files:**
- Create: `backend/app/pipeline/extract.py`
- Test: `backend/tests/pipeline/test_extract.py`

**Interfaces:**
- Produces:
  - `RandExtras(pagina, raion, localitate, denumire, candidati, promovati, respinsi, rata_promovare, media_examen, media_liceu, diferenta)` — frozen; numerice `float | None`
  - `mapeaza_coloane(antet: Sequence[str | None]) -> dict[str, int]` — o celulă = un câmp; ordinea verifică `rata_promovare` înaintea `promovati`
  - `numar(celula: str | None) -> float | None`
  - `randuri_din_tabele(tabele: Iterable[tuple[int, Tabel]]) -> Iterator[RandExtras]`
  - `extrage(cale_pdf: Path) -> list[RandExtras]`

- [x] **Step 1:** Scrie `tests/pipeline/test_extract.py` — cazuri: antet cu 11 coloane → toate cele 10 câmpuri;
  antet cu 9 → fără `media_liceu`/`diferenta`; antet cu celule pe două rânduri → aceeași mapare;
  „Rata de promovare” înaintea „Candidați promovați” → indici corecți; `numar` pe
  `7,35 · 66.1 % · -0,11 · 1 234 · "" · None · —`; antet repetat pe pagina 2 → rânduri cu pagina corectă
  și valori exacte; rânduri înainte de antet → ignorate; rând cu 9 coloane → medii de liceu `None`;
  denumire lipsă, „—”, rând gol → sărite; spații și `\n` în celule → comprimate;
  pentru fiecare `data/raw/*.pdf` → rânduri nevide, toate cu denumire și candidați.
- [x] **Step 2:** Rulează → FAIL (`No module named 'app.pipeline.extract'`).
- [x] **Step 3:** Implementează `app/pipeline/extract.py`; `pdfplumber` importat direct (e dependență),
  fără `SystemExit` în bibliotecă.
- [x] **Step 4:** Rulează → `16 passed, 1 skipped` (PDF real absent).
- [ ] **Step 5:** Commit (cu acordul utilizatorului): `feat(backend): header-mapped PDF table extraction`.

---

### Task 4: CLI subțiri, comenzi, documentație

**Files:**
- Modify (rescriere): `scripts/normalize.py`, `scripts/match.py`, `scripts/extract_ance.py`
- Modify: `package.json`, `README.md`, `CLAUDE.md`

**Interfaces:**
- Consumes: Task 1–3.
- Produces: `npm run backend:test` (`uv run --directory backend pytest`);
  `python3 scripts/match.py [--randuri data/randuri.json] [--registru data/registru.json] [--report]`;
  `uv run --project backend python scripts/extract_ance.py <pdf> [-o data/randuri.json]`.

- [x] **Step 1:** Scripturile adaugă `backend/` în `sys.path`, importă biblioteca și păstrează doar
  argparse + afișare. `extract_ance.py` oprește cu mesaj clar dacă lipsește `pdfplumber`.
  `match.py` citește `registru.json` (`{id: {cheie, localitate, …}}`) într-un `Registru`.
- [x] **Step 2:** Verificări:
  - `python3 scripts/normalize.py` → identic cu ieșirea salvată înainte de schimbare;
  - rândul ANCE „SPIRU HARET / CHIŞINĂU” + registru sintetic → `potrivite automat : 1 (100.0%)`;
  - `python3 scripts/extract_ance.py x.pdf` → mesajul despre pdfplumber;
    prin `uv run --project backend` → „Nu găsesc x.pdf.”;
  - `npm run backend:test` → `44 passed, 1 skipped`.
- [x] **Step 3:** `README.md` — comanda de extragere prin uv, `backend/` și `docs/` în structură,
  secțiune „Backend”. `CLAUDE.md` — decizia „Sistem complet înainte de MEC”, stack-ul backend,
  calea pipeline-ului, regula comentariilor.
- [ ] **Step 4:** Commit (cu acordul utilizatorului): `refactor(scripts): thin CLIs over the backend pipeline`.
