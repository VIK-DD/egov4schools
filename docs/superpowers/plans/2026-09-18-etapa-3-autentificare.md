# Etapa 3 — Autentificare și roluri: plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended)
> or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax
> for tracking.

Tabelele există din Etapa 2 (`utilizatori`, `sesiuni_autentificare`, `jurnal_audit`). Etapa asta
adaugă stratul care le folosește: parole, sesiuni, blocare, roluri, audit și CLI-ul de conturi.

## Global Constraints

- Teste întâi: fiecare task începe cu un test care pică, abia apoi vine implementarea.
- Testele DB rulează pe PostgreSQL real, bază temporară, migrații la pornire (ca în Etapa 2).
- Fără HTTP în etapa asta. Cookie-urile, CSRF-ul și rutele intră în Etapa 4, odată cu API-ul.
- Comentarii în engleză, puține. Identificatorii de domeniu și textele pentru oameni, în română.
- Fără dependențe noi, cu o excepție cerută de spec: `argon2-cffi` (parolele trebuie argon2id).

## Rafinări față de spec (se reflectă în spec)

- **Blocarea se citește din ceas, nu dintr-un job.** `blocat_pana_la` în viitor înseamnă blocat;
  nu există sarcină care deblochează conturi. Prima autentificare reușită după expirare curăță
  contorul.
- **Numărătoarea eșecurilor nu spune atacatorului nimic.** Parolă greșită, cont inexistent, cont
  blocat sau dezactivat — toate întorc aceeași eroare pentru apelant; motivul intră doar în audit.
- **Verificarea parolei rulează și pentru conturi inexistente**, pe un hash fals, ca timpul de
  răspuns să nu trădeze existența contului.
- **Sesiunea păstrează doar `sha256(token)`**, iar tokenul în clar se întoarce o singură dată,
  la creare. Nu există cale de a-l recupera ulterior.
- **Audit în aceeași tranzacție:** funcțiile care schimbă ceva primesc sesiunea deschisă și scriu
  intrarea de jurnal în ea. Dacă tranzacția cade, cade și urma — nu rămân jurnale orfane.

## Structura fișierelor

| Fișier | Rol |
|---|---|
| `backend/app/securitate.py` | argon2id: `hash_parola`, `verifica_parola`, `parola_valida` |
| `backend/app/audit.py` | `scrie_audit(sesiune, actor, actiune, tinta, detalii)` |
| `backend/app/conturi.py` | creare/dezactivare cont, schimbare parolă, roluri |
| `backend/app/autentificare.py` | `autentifica`, `creeaza_sesiune`, `sesiune_valida`, `inchide_sesiune` |
| `backend/app/cli.py` | `creeaza-utilizator`, `listeaza-utilizatori`, `dezactiveaza-utilizator` |
| `backend/tests/auth/` | testele etapei |
| `README.md`, spec | comenzile CLI; Etapa 3 bifată |

---

### Task 1: Parole

**Interfaces — Produces:**
- `hash_parola(parola: str) -> str` — argon2id.
- `verifica_parola(hash: str, parola: str) -> bool` — fără excepții către apelant.
- `parola_valida(parola: str) -> bool` — minimum 12 caractere.
- `HASH_FALS` — hash constant, pentru verificarea în gol la conturi inexistente.

- [ ] **Step 1:** `tests/auth/test_securitate.py`: hash-ul diferă la aceeași parolă (sare),
      verificarea trece pentru parola corectă și pică pentru cea greșită, hash-ul stricat nu aruncă,
      parolele sub 12 caractere sunt respinse.
- [ ] **Step 2:** Rulează → FAIL (`No module named 'app.securitate'`).
- [ ] **Step 3:** `argon2-cffi` în `pyproject.toml`; `app/securitate.py`.
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(auth): argon2id password hashing`.

### Task 2: Conturi și CLI

**Interfaces — Produces:**
- `creeaza_cont(sesiune, email, nume, parola, rol, *, actor=None) -> Utilizator`
- `dezactiveaza_cont(sesiune, email, *, actor) -> None`
- `schimba_parola(sesiune, email, parola_noua, *, actor) -> None`
- CLI: `python -m app.cli creeaza-utilizator --email … --nume … --rol operator`

- [ ] **Step 1:** `tests/auth/test_conturi.py`: emailul se normalizează la litere mici; email dublat
      → eroare; parolă scurtă → eroare; contul creat primește rolul cerut și e activ; dezactivarea
      lasă contul, dar oprește autentificarea; fiecare operație scrie în jurnal.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `app/audit.py`, `app/conturi.py`, `app/cli.py` (argparse, fără dependență nouă;
      parola se citește cu `getpass`, niciodată din argumente).
- [ ] **Step 4:** Rulează → PASS.
- [ ] **Step 5:** Commit: `feat(auth): accounts, audit trail and account CLI`.

### Task 3: Autentificare, blocare, sesiuni

**Interfaces — Produces:**
- `autentifica(sesiune, email, parola) -> Utilizator` — ridică `AutentificareEsuata` pentru orice
  motiv; motivul real intră în audit.
- `creeaza_sesiune(sesiune, utilizator) -> str` — întoarce tokenul în clar, o singură dată.
- `sesiune_valida(sesiune, token) -> Utilizator | None` — expirate și necunoscute → `None`.
- `inchide_sesiune(sesiune, token) -> None`.
- Constante: `MAX_ESECURI = 5`, `DURATA_BLOCARE = 15 min`, `DURATA_SESIUNE = 8 ore`.

- [ ] **Step 1:** `tests/auth/test_autentificare.py`: parolă corectă → utilizatorul, contor zerouit;
      parolă greșită → eroare și contor +1; al cincilea eșec blochează 15 minute; în blocaj, chiar
      și parola corectă e respinsă; după expirarea blocajului merge din nou; cont dezactivat →
      eroare; tokenul se păstrează doar ca hash; sesiunea expirată nu validează; închiderea o șterge.
- [ ] **Step 2:** Rulează → FAIL.
- [ ] **Step 3:** `app/autentificare.py`.
- [ ] **Step 4:** Rulează toată suita → PASS.
- [ ] **Step 5:** Commit: `feat(auth): login, lockout and session lifetime`.

### Task 4: Documentație

- [ ] **Step 1:** `README.md`: cum se creează primul cont, ce face blocarea, unde stau sesiunile.
- [ ] **Step 2:** Spec: Etapa 3 bifată, rafinările de mai sus.
- [ ] **Step 3:** Commit: `docs: accounts and sign-in notes`.
