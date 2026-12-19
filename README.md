# eGov4Schools

Platformă publică prin care părinții pot compara liceele din Republica Moldova pe baza
rezultatelor oficiale la bacalaureat.

**Proiect civic independent. Nu reprezintă MEC, ANCE sau AGE.**

Interfața este construită pe [Modelul Unitar de Design](https://mud.egov.md) (MUD),
sistemul de design al statului, publicat de Agenția de Guvernare Electronică.

---

## Pornire rapidă

```bash
npm install          # instalează și copiază MUD în public/mud/
npm run data:build   # generează public/data/licee.json
npm run dev          # http://localhost:5173
```

Aplicația pornește cu **date demonstrative** și afișează o bandă galbenă care spune asta.
Cifrele sunt generate determinist, denumirile sunt generice („Liceul Teoretic nr. 12").
Nimic din ce se vede înainte de pasul următor nu reprezintă rezultate reale.

Panoul de administrare (`/admin`) există în `npm run dev` și într-un build făcut cu
`VITE_ADMIN=1 npm run build` (demo local). În build-ul public, adresele `/admin` dau 404.
Asta nu este control de acces: autentificarea o face API-ul, pe server.

## Date reale

1. Descarcă rapoartele finale de la ANCE — de exemplu
   `bac2023_rezultate_finale_licee.pdf` de pe [ance.gov.md](https://ance.gov.md).
2. Pune-le în `data/raw/`.
3. Extrage tabelele și construiește setul:

```bash
uv run --project backend python scripts/extract_ance.py data/raw/bac2025_rezultate_finale_licee.pdf -o data/randuri.json
python3 scripts/match.py --randuri data/randuri.json --report
npm run data:build
```

Banda de avertisment dispare singură când `provenienta` devine `"ance"`.

---

## De ce există pipeline-ul

Rapoartele ANCE sunt PDF-uri, iar aceeași instituție apare scrisă diferit de la o sesiune
la alta. Nicăieri nu există un cod de instituție — doar o numerotare care se schimbă anual.
Identitatea trebuie reconstruită din denumire plus localitate.

Diferențe reale, observate în rapoartele publicate:

| Problemă | Exemplu |
|---|---|
| Diacritice cu sedilă în loc de virgulă | `CHIŞINĂU` vs `CHIȘINĂU` |
| Forma juridică prezentă sau absentă | `INSTITUŢIA PUBLICĂ LICEUL TEORETIC "SPIRU HARET"` vs `Liceul Teoretic „Spiru Haret"` |
| Ghilimele duplicate din export CSV | `""Spiru Haret""` |
| Localitatea lipită de denumire | `CHIŞINĂULICEUL DE CREATIVITATE…` |
| Prenume abreviat | `"M.EMINESCU"` vs `„Mihai Eminescu"` |

`backend/app/pipeline/normalize.py` reduce fiecare denumire la o cheie stabilă.
`backend/app/pipeline/match.py` o compară cu registrul, **doar în aceeași localitate**, și clasifică:

- **≥ 0,95** — potrivire automată
- **≥ 0,80** — trimisă la revizuire umană, cu sugestie și motiv
- **< 0,80** — instituție nouă

Ce nu se poate decide mecanic ajunge la un om. Nu se ghicește niciodată.

Verifică normalizatorul pe exemplele reale:

```bash
npm run data:normalize
```

---

## MUD: o notă importantă

Pachetul `@egov-moldova/mud@1.1.9` **declara în `exports` patru intrări care lipseau din
arhiva publicată pe npm**:

| Declarat | Există în 1.1.9 |
|---|---|
| `dist/index.js` (intrarea principală) | nu |
| `dist/index.cjs.js` | nu |
| `dist/esm/loader.js` (ținta lui `@egov-moldova/mud/loader`) | nu |
| `dist/components/index.js` | nu |
| `dist/mud/**` | **da** |

Concret: `import { defineCustomElements } from '@egov-moldova/mud/loader'` — varianta din
README-ul pachetului — nu se putea rezolva, iar build-ul eșua.

Ce livrează pachetul este exact ce documentează `INTEGRATION.md`: folderul `dist/mud/`,
încărcat din `<head>` ca fișiere statice. Așa îl folosim și noi.
`scripts/sync-mud.mjs` copiază folderul în `public/mud/` la fiecare `install`, `dev` și `build`,
iar `index.html` îl încarcă în trei linii.

Folderul se copiază **întreg**: încărcătorul Stencil își găsește chunk-urile și SVG-urile
prin `import.meta.url`, relativ la `mud.esm.js`. Mutarea fișierelor individuale strică
rezolvarea la runtime.

Era un bug de împachetare, nu de utilizare. **Din versiunea 1.2.5** (cea instalată acum),
toate cele patru intrări există în arhivă și `@egov-moldova/mud/loader` se rezolvă.
Încărcarea statică de mai sus rămâne, pentru că funcționează; trecerea la importul din
pachet ar fi o schimbare separată.

### Tema închisă

MUD livrează tema închisă ca suprascriere de tokens sub `[data-theme='dark']`.
`src/lib/useTema.ts` pune atributul pe `<html>` și atât — nu există o a doua foaie de stil
de întreținut. Preferința se salvează în `localStorage`, cu revenire la setarea sistemului.

---

## Structura

```
src/
  pages/            ecranele publice: Acasa, LiceeList (listare, filtre, sortare),
                    Comparatie, FisaLiceu, Situatia (națională), Metodologie, Negasit
  pages/admin/      panoul: Panou, Import, Revizuire, Institutii, Documente,
                    Publicari, Jurnal
  components/       Antet, Subsol, BandaDemo, Grafice, TavaComparatie, ButonCompara, …
  components/admin/ Cadru (meniul lateral) și Poarta (conectarea)
  lib/              tipuri, încărcarea datelor, router, statistici, formatare
                    românească, hook-ul de temă
  lib/admin/        clientul API-ului și etichetele românești pentru coduri
  styles/           app.css — doar tokens MUD, nicio valoare scrisă de mână
backend/
  app/pipeline/     normalizare, potrivire, extragere PDF — bibliotecă pură, testată
  app/api/          rutele FastAPI: autentificare, importuri, revizuire, instituții,
                    publicări, panou
  app/              logica fiecărei etape: conturi, importuri, validare, potrivire,
                    revizuire, publicare, statistici, audit
  migrations/       migrațiile Alembic
  tests/            pytest: pipeline, bază de date, autentificare, API
scripts/
  normalize.py      exemple de normalizare (peste backend/app/pipeline)
  match.py          potrivirea cu registrul (peste backend/app/pipeline)
  extract_ance.py   PDF ANCE → rânduri (peste backend/app/pipeline)
  build_dataset.py  construiește public/data/licee.json
  sync-mud.mjs      copiază MUD în public/
deploy/nginx.conf   site-ul static, /admin, /data/ și proxy spre /api
docs/superpowers/   design și planuri de implementare, pe etape
docs/qa/            ghidul testerului și rapoartele de test
data/raw/           aici pui rapoartele ANCE (ignorat de git)
public/data/        setul generat, servit de aplicație
```

## Backend

În construcție, pe etape — designul complet e în
[`docs/superpowers/specs/2026-09-16-backend-design.md`](docs/superpowers/specs/2026-09-16-backend-design.md).
Python 3.13, gestionat cu [uv](https://docs.astral.sh/uv/).

```bash
npm run backend:test   # testele backend-ului
```

Etapa 1 (gata): pipeline-ul de date e bibliotecă în `backend/app/pipeline`, cu teste.
Scripturile din `scripts/` sunt doar comenzi peste ea.

### Baza de date

Etapa 2 (gata): PostgreSQL 17 în Compose, modelele și migrațiile Alembic, cu invarianții
impuși de bază, nu doar de cod.

```bash
cp .env.example .env   # pune o parolă în POSTGRES_PASSWORD
npm run db:up          # pornește Postgres pe 127.0.0.1:5433
npm run db:migrate     # aduce schema la zi
```

Baza ascultă doar pe interfața locală și nu e expusă în afara acestei mașini.
Parola stă în `.env`, care nu intră în repo.

Ce impune baza, dincolo de coloane: rândurile unui import au poziții unice; un rând
potrivit trebuie să numească instituția; o excludere cere motiv; orice decizie e datată;
corecțiile ating doar câmpuri numerice și au explicație; jurnalul de audit se poate doar
completa, nu modifica. Testele din `backend/tests/db/` le verifică una câte una,
provocând eroarea și citind numele constrângerii.

Migrațiile se adaugă, nu se rescriu: constrângerile noi intră într-un fișier nou din
`backend/migrations/versions/`, ca în `0003` și `0005`.

### Conturi

Etapa 3 (gata): parole argon2id, sesiuni, blocare după încercări eșuate, două roluri
(`operator`, `administrator`) și audit. Nu există înregistrare publică — primul cont se
creează din terminal:

```bash
uv run --directory backend python -m app.cli creeaza-utilizator \
    --email nume@example.md --nume "Nume Complet" --rol administrator
```

Parola se cere interactiv, niciodată ca argument: un argument ar rămâne în istoricul
shell-ului și s-ar vedea în lista de procese. Mai există `listeaza-utilizatori`,
`dezactiveaza-utilizator` și `schimba-parola`.

Ce ține sistemul de la sine:

- Orice autentificare eșuată întoarce același mesaj — parolă greșită, cont inexistent,
  blocat sau dezactivat, totuna. Motivul real intră doar în jurnalul de audit.
- O adresă necunoscută e verificată contra unui hash-momeală, ca timpul de răspuns să nu
  spună dacă adresa există.
- Cinci eșecuri blochează contul 15 minute; blocarea se citește din ceas, nu dintr-un job.
- Sesiunile țin 8 ore, iar în bază stă doar `sha256(token)`. Tokenul se întoarce o
  singură dată, la creare.
- Contul dezactivat rămâne în bază — jurnalul trimite la el — dar nu se mai autentifică,
  iar sesiunile lui încetează să mai fie valide.
- Încercările făcute în paralel se numără toate: contul e blocat pe rând în timpul verificării.

### API și import

Etapa 4 (gata). Pornire locală, cu baza deja migrată:

```bash
uv run --directory backend uvicorn app.api:creeaza_aplicatie --factory --port 8000
```

Documentația interactivă e la `http://localhost:8000/api/docs`. Rutele:

| Rută | Ce face |
|---|---|
| `POST /api/autentificare` | email + parolă → cookie `sesiune` (HttpOnly, Secure, SameSite=Strict, Path=/api) |
| `GET /api/autentificare` | contul autentificat |
| `DELETE /api/autentificare` | închide sesiunea pe server și șterge cookie-ul |
| `POST /api/importuri` | încarcă un raport (multipart) |
| `GET /api/importuri` | importurile, cele mai noi întâi (`limita` ≤ 200, implicit 50; `deplasare`) |
| `GET /api/importuri/{id}` | starea, numărul de rânduri și de probleme |
| `POST /api/importuri/{id}/reluare` | reia extragerea unui import rămas în `incarcat`, în `eroare` sau blocat în `extragere` de peste 10 minute |
| `GET /api/importuri/{id}/randuri` | coada de revizuire: `filtru` = `toate` / `nedecise` / `probleme`; `limita` ≤ 500, `deplasare` |
| `POST /api/importuri/{id}/randuri/{rand}/decizie` | `existenta` (+ `institutie_id`), `noua` (opțional `institutie_noua`), `exclus` (+ `motiv`) |
| `POST /api/importuri/{id}/randuri/{rand}/corectii` | corectează o valoare citită greșit: `camp`, `valoare`, `motiv` |
| `POST /api/importuri/{id}/anulare` | anulează un import nepublicat (`motiv`); instituțiile create doar de el și aliasurile învățate din el se șterg |
| `POST /api/importuri/{id}/pregatit` | `revizuire → pregatit`; 409 cu ce lipsește |
| `GET /api/institutii` | registrul: `localitate` (orice grafie), `cautare` (denumire sau cheie) |
| `GET /api/institutii/{id}` | instituția, cu aliasurile ei |
| `PATCH /api/institutii/{id}` | `denumire`, `raion`, `tip`, `profiluri`, `limbi`; identitatea nu se editează |
| `GET /api/importuri/{id}/statistici` | previzualizarea statisticilor sesiunii, din rândurile decise ale importului |
| `POST /api/importuri/{id}/publicare` | *administrator*: `pregatit → publicat`, scrie o versiune nouă și o pune live |
| `GET /api/publicari` | versiunile publicate, cele mai noi întâi, cu sesiunea, raportul și care e live |
| `GET /api/panou` | sumarul de pe prima pagină a panoului: registru, sesiuni publicate, coada de revizuire, ultimul import |
| `GET /api/jurnal` | ultimele acțiuni din jurnalul de audit, cu numele autorului (`limita` ≤ 100) |
| `GET /api/conturi` | *administrator*: conturile, cu rol, stare și blocare |
| `POST /api/conturi/{email}/dezactivare` · `/activare` · `/deblocare` | *administrator*: oprește (închide și sesiunile), repornește, ridică blocarea după parole greșite |
| `PATCH /api/conturi/{email}` | *administrator*: schimbă rolul (`operator` / `administrator`); nu pe propriul cont |
| `POST /api/publicari/retragere` | *administrator*: retrage ultima versiune activă (`motiv` obligatoriu); cea anterioară revine live |

**Ce cere o încărcare:** câmpul `fisier` (PDF) și metadatele `sesiune_an` (2000–2100),
`url_sursa` (adresa http(s) de unde s-a descărcat) și `descarcat_la` (data, nu în viitor).
Fișierul e recunoscut după conținut (`%PDF-`), nu după nume, și are cel mult 20 MB. Același
fișier a doua oară întoarce 409 cu `import_id` al importului existent.

**Unde ajung fișierele:** în `DIRECTOR_DOCUMENTE` (implicit `var/documente/`, ignorat de git),
numite după amprenta SHA-256. Directorul nu trebuie să fie servit de serverul web.

**Ce urmează după încărcare:** răspunsul vine imediat, cu starea `incarcat`; extragerea rulează
în fundal: `incarcat → extragere → revizuire` sau `eroare`, cu mesaj pentru operator (peste 300
de pagini, PDF ilizibil, niciun tabel de rezultate). Un import rămas în `extragere` înseamnă că
procesul s-a oprit la mijloc; `actualizat_la` spune când a început.

**Validarea** fiecărui rând separă ce oprește publicarea de ce doar atrage atenția:

- blocante: denumire lipsă, valori necitibile, candidați ≠ promovați + respinși, medii în
  afara [1, 10], media la examen lipsă deși cineva a promovat;
- avertismente: rata de promovare diferă cu peste 0,1 p.p. de cea calculată, diferența
  tipărită nu e distanța dintre cele două medii (ANCE o tipărește fără semn).

**Potrivirea** rulează la extragere, doar în aceeași localitate normalizată. Un nume identic
(fără avertismente de normalizare) sau un alias confirmat acolo e decis de mașină — rândul apare
cu `decis_automat: true` și poate fi schimbat. Restul așteaptă un om, cu cel mult 3 sugestii.

**Revizuirea**, cât importul e în `revizuire`: fiecare rând primește o instituție existentă, una
nouă (id stabil, de forma `lt-chisinau-spiru-haret`) sau e exclus cu motiv. Corecțiile păstrează
valoarea din raport, cer motiv și recalculează problemele rândului. Totul intră în jurnal.

Un import devine `pregatit` doar cu zero rânduri blocante și fiecare rând decis. Atunci numele
decise devin aliasuri, ca următorul raport care le scrie la fel să se potrivească singur.

**Publicarea** scrie doar din baza de date, în `DIRECTOR_PUBLICARE` (implicit `var/publicat/`):
`versiuni/v{N}/` cu `licee.json` (schema `Dataset` a site-ului, `provenienta: "ance"`, `versiune`),
`statistici.json`, `aliasuri.json` și `corectii.json` — date deschise, cu fiecare corecție
dezvăluită. `curent` e un link către versiunea live, schimbat atomic; serverul web îl servește
la `/data/`. Un import publicat din nou pentru aceeași sesiune îl înlocuiește pe cel vechi.
Sesiunile fără medie la examen (nu a promovat nimeni) intră în `licee.json` cu `mediaExamen: null`
și sunt listate și în `statistici.json` → `fara_medie_examen`; site-ul le arată cu „—” și explicația,
fără să le pună în clasamentul după medie.

**Panoul admin** (`/admin`, în dezvoltare sau într-un build cu `VITE_ADMIN=1`) lucrează doar cu
API-ul: conectare, panou, încărcare cu urmărirea extragerii, coada de revizuire (decizii,
excluderi, corecții, „pregătit”, publicare pentru administrator), registrul de instituții
(profiluri, limbi, denumirea publică), publicările (cu retragerea versiunii live) și lista
rapoartelor încărcate; un import nepublicat se poate anula din coadă.
În dezvoltare pornește API-ul cu `npm run api:dev` (portul 8000) și site-ul cu `npm run dev`; Vite trimite `/api` mai departe,
deci cookie-ul de sesiune și verificarea `Origin` funcționează ca în producție.

**Sistemul complet în Compose:** `docker compose up -d --build` pornește `db`, `api` (migrațiile
rulează la pornire; fiecare raport se citește într-un proces separat, cu limite de memorie și
timp) și `web` (nginx pe <http://localhost:8080>: site-ul, `/admin`, `/data/` din volumul de
publicare, proxy `/api`). Datele inițiale: `docker compose exec api python -m app.cli
date-initiale --email <administrator>`. Scenariul de prezentare: [`docs/prezentare.md`](docs/prezentare.md).

Toate erorile vin ca `application/problem+json`, cu `detail` în română. Cererile care modifică
ceva trebuie să poarte antetul `Origin` egal cu `ORIGINE_PERMISA`; corpul cererii e limitat
înainte de a fi citit, chiar și fără autentificare.

Regula pentru CSS: fiecare culoare, spațiere și rază vine dintr-un token MUD.
Dacă un token lipsește, se adaugă în MUD — nu se scrie o valoare locală.

---

## Ce urmează

- [ ] `extract_ance.py` testat pe rapoartele reale, toate sesiunile
- [x] Registru de instituții cu identificatori stabili + tabel de alias-uri
- [ ] Ecran de comparație (până la 3 instituții)
- [ ] Fișa instituției, cu evoluția pe sesiuni
- [ ] Situația națională
- [ ] Pagina de date și metodologie, cu limitările declarate
- [x] Panou de administrare — întâi coada de revizuire, abia apoi încărcarea documentelor

Machetele tuturor acestor ecrane există în Figma, în fișierul „eGov4Schools — MUD",
în temă deschisă și închisă.

---

## Limitări declarate

Se afișează și în interfață, pe pagina de metodologie:

- Datele acoperă **doar liceele**, clasele X–XII. Gimnaziile și școlile primare nu au un
  examen național comparabil.
- Media la bacalaureat **nu măsoară calitatea predării** — depinde și de elevii pe care
  instituția îi primește.
- O instituție care trimite la examen doar elevii pregătiți poate avea o medie mare și
  puțini candidați. Numărul de absolvenți se citește împreună cu media.
- O singură sesiune nu este o tendință.
- Dotarea, cadrele didactice și atmosfera școlii nu se văd în aceste date.

---

## Echipa

| Rol | Cine | Ce face |
|---|---|---|
| Coordonare, back-end, front-end | inițiatorul proiectului | arhitectura, codul, datele, relația cu MEC |
| QA — testare | voluntari | testează site-ul și panoul după scenarii și raportează problemele |

**Vrei să testezi?** Testerii voluntari semnează un acord de colaborare neremunerată (cu
clauză de confidențialitate), primesc un cont pe mediul de test și lucrează după
[ghidul testerului](docs/qa/ghid-tester.md). Problemele se raportează ca issue, cu formularul
„Problemă găsită la testare”. Testerii care vor apar aici, cu numele.

## Licențe

- Codul acestui proiect: MIT.
- MUD (cod): MIT, © 2026 e-Governance Agency of Moldova —
  [github.com/egov-moldova/design-system](https://github.com/egov-moldova/design-system)
- MUD (documentație și materiale vizuale de pe egov.md): CC BY-NC-ND 4.0
- Datele: rapoarte publice MEC și ANCE, reutilizate cu menționarea sursei.

---

<p align="center">
  <strong>Calm, capable and yours</strong> · Made in Moldova 🇲🇩
</p>
