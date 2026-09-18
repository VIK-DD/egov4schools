# Etapa 4 — API și import: plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended)
> or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax
> for tracking.

Prima etapă cu HTTP. Aduce stratul de API peste ce există deja (conturi, sesiuni, audit din Etapa 3)
și primii trei pași din fluxul de import: încărcare, extragere în fundal, validare. Potrivirea și
corecțiile rămân pentru Etapa 5.

## Global Constraints

- Teste întâi, ca la etapele 2 și 3. Testele de API rulează pe baza temporară, cu `TestClient`.
- Erorile ies ca `application/problem+json` (RFC 9457), cu `detail` în română. Nicio excepție înghițită.
- Fișierele încărcate nu ating directorul servit. Se stochează după amprentă, în `DIRECTOR_DOCUMENTE`.
- Comentarii în engleză, puține. Identificatorii de domeniu și textele pentru oameni, în română.
- Dependențe noi, cerute de spec: `fastapi`, `uvicorn`, `python-multipart` (încărcare de fișiere).

## Rafinări față de spec (se reflectă în spec)

- **PDF-ul se recunoaște după conținut, nu după nume.** Se citesc primii octeți și se cere `%PDF-`;
  extensia nu contează. Un fișier redenumit nu trece.
- **Mărimea se verifică în timp ce se citește, nu după.** Cele 20 MB se numără pe măsură ce vine
  fluxul, ca un fișier uriaș să nu ajungă niciodată întreg în memorie sau pe disc.
- **Amprenta se calculează o singură dată**, în timpul citirii, și decide și numele fișierului, și
  dacă documentul există deja. Duplicatul întoarce 409 cu importul existent, nu o eroare seacă.
- **Extragerea rulează în fundal, dar nu se pierde.** Importul trece prin `extragere`; dacă procesul
  moare la mijloc, importul rămâne vizibil în starea aceea, cu momentul pornirii — nu dispare într-o
  coadă invizibilă.
- **Validarea separă ce oprește de ce doar atrage atenția.** Blocantele se numără în `pregatit`;
  avertismentele se arată operatorului, dar nu împiedică publicarea.
- **Sesiunea vine din cookie, dar verificarea `Origin` cade doar pe cererile care schimbă ceva.**
  O citire cu `GET` nu are nevoie de ea; un `POST` fără `Origin` potrivit e respins.

## Structura fișierelor

| Fișier | Rol |
|---|---|
| `backend/app/api/__init__.py` | aplicația FastAPI, erorile `problem+json` |
| `backend/app/api/dependinte.py` | sesiunea DB, utilizatorul curent din cookie, cerința de rol |
| `backend/app/api/autentificare.py` | `POST /api/autentificare`, `DELETE /api/autentificare` |
| `backend/app/api/importuri.py` | `POST /api/importuri`, `GET /api/importuri`, `GET /api/importuri/{id}` |
| `backend/app/stocare.py` | scrierea fișierului după amprentă, în afara directorului servit |
| `backend/app/importuri.py` | crearea importului, deduplicarea, tranzițiile de stare |
| `backend/app/validare.py` | verificările pe rând: blocante și avertismente |
| `backend/tests/api/` | testele etapei |

---

### Task 1: Scheletul API și autentificarea prin cookie

**Interfaces — Produces:**
- `creeaza_aplicatie() -> FastAPI` — cu handler de erori `problem+json`.
- `utilizator_curent(...)` — dependență care citește cookie-ul `sesiune` și întoarce contul.
- `cere_rol(rol)` — dependență care refuză cu 403 dacă rolul nu ajunge.
- `POST /api/autentificare` (email, parolă) → cookie `HttpOnly; Secure; SameSite=Strict; Path=/api`.
- `DELETE /api/autentificare` → șterge sesiunea și cookie-ul.

- [ ] **Step 1:** `tests/api/test_autentificare.py`: parolă corectă → 204 și cookie; parolă greșită
      → 401 `problem+json`, fără cookie; cookie-ul e `HttpOnly` și `SameSite=Strict`; o cerere fără
      cookie la o rută protejată → 401; sesiunea închisă nu mai deschide nimic; `POST` fără `Origin`
      potrivit → 403; `GET` fără `Origin` → merge.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `fastapi`, `uvicorn`, `python-multipart`; `app/api/`.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(api): sign-in over HTTP with session cookies`.

### Task 2: Încărcarea documentului

**Interfaces — Produces:**
- `stocheaza_document(flux, *, director) -> (amprenta: bytes, cale: Path, octeti: int)` — citește în
  bucăți, numără octeții, calculează SHA-256, refuză peste limită.
- `creeaza_import(sesiune, document, *, sesiune_an, url_sursa, descarcat_la, actor) -> Import`
- `POST /api/importuri` (multipart) → 201 cu importul; 409 dacă amprenta există; 413 peste 20 MB;
  415 dacă nu e PDF; 422 dacă lipsesc metadatele.

- [ ] **Step 1:** `tests/api/test_incarcare.py`: un PDF minimal trece; un fișier text redenumit
      `.pdf` → 415; peste limită → 413 și nimic scris pe disc; al doilea fișier identic → 409 cu
      id-ul importului existent; fișierul ajunge în `DIRECTOR_DOCUMENTE`, numit după amprentă;
      metadatele lipsă → 422; fiecare încărcare scrie în audit.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `app/stocare.py`, `app/importuri.py`, ruta.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(import): upload, deduplicate and store reports`.

### Task 3: Extragerea în fundal

**Interfaces — Produces:**
- `extrage_import(id_import)` — rulează pipeline-ul existent din `app/pipeline/extract.py`, scrie
  rândurile, trece importul în `revizuire` sau `eroare`.
- Pornirea prin `BackgroundTasks`; starea se citește din `GET /api/importuri/{id}`.

- [ ] **Step 1:** `tests/api/test_extragere.py`: un raport de test dă rânduri și duce importul în
      `revizuire`; peste 300 de pagini → `eroare` cu mesaj; un PDF ilizibil → `eroare`, nu excepție
      scăpată; importul în `extragere` se vede ca atare; fiecare tranziție intră în audit.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** Implementarea, peste `app/pipeline/extract.py`.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(import): background extraction and import states`.

### Task 4: Validarea rândurilor

**Interfaces — Produces:**
- `valideaza_rand(rand) -> list[Problema]` — `Problema(cod, mesaj, blocant: bool)`.
- Blocante: denumire lipsă; candidați ≠ promovați + respinși; medii în afara [1, 10]; numere
  necitibile.
- Avertismente: rata de promovare diferă cu peste 0,1 p.p. de cea calculată; diferența ≠ media
  examen − media liceu.

- [ ] **Step 1:** `tests/api/test_validare.py`: fiecare regulă, cu un rând care o încalcă și unul
      care trece; problemele se salvează pe rând; importul cu blocante nu poate deveni `pregatit`.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `app/validare.py`, legat în extragere.
- [ ] **Step 4:** Rulează toată suita → PASS.
- [ ] **Step 5:** Commit: `feat(import): per-row validation with blocking and advisory problems`.

### Task 5: Documentație

- [ ] **Step 1:** `README.md`: cum se pornește API-ul, ce cere o încărcare, unde ajung fișierele.
- [ ] **Step 2:** Spec: Etapa 4 bifată, rafinările de mai sus.
- [ ] **Step 3:** Commit: `docs: API and import notes`.
