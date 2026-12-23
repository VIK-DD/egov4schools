# API, import și publicare

Etapa 4 (gata). Pornire locală, cu baza deja migrată:

```bash
uv run --directory backend uvicorn app.api:creeaza_aplicatie --factory --port 8000
```

Documentația interactivă e la `http://localhost:8000/api/docs`.

## Rutele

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
| `PATCH /api/institutii/{id}` | `denumire`, `raion`, `tip` (unul dintre tipurile cunoscute de potrivire, gol = nespecificat), `profiluri`, `limbi`; identitatea nu se editează |
| `GET /api/importuri/{id}/statistici` | previzualizarea statisticilor sesiunii, din rândurile decise ale importului |
| `POST /api/importuri/{id}/publicare` | *administrator*: `pregatit → publicat`, scrie o versiune nouă și o pune live |
| `GET /api/publicari` | versiunile publicate, cele mai noi întâi, cu sesiunea, raportul și care e live |
| `GET /api/panou` | sumarul de pe prima pagină a panoului: registru, sesiuni publicate, coada de revizuire, ultimul import |
| `GET /api/jurnal` | ultimele acțiuni din jurnalul de audit, cu numele autorului (`limita` ≤ 100); `inainte_de` = id-ul ultimei intrări văzute, pentru pagina următoare |
| `GET /api/conturi` | *administrator*: conturile, cu rol, stare și blocare |
| `POST /api/conturi/{email}/dezactivare` · `/activare` · `/deblocare` | *administrator*: oprește (închide și sesiunile), repornește, ridică blocarea după parole greșite |
| `PATCH /api/conturi/{email}` | *administrator*: schimbă rolul (`operator` / `administrator`); nu pe propriul cont |
| `POST /api/publicari/retragere` | *administrator*: retrage ultima versiune activă (`motiv` obligatoriu); cea anterioară revine live |

## Viața unui raport, de la încărcare la publicare

**Ce cere o încărcare:** câmpul `fisier` (PDF) și metadatele `sesiune_an` (2000–2100),
`url_sursa` (adresa http(s) de unde s-a descărcat, cu domeniu, fără spații, cel mult 2000 de
caractere) și `descarcat_la` (data, nu în viitor și nu dintr-un an dinaintea sesiunii). Numele
fișierului se păstrează doar ca text, tăiat la 255 de caractere.
Fișierul e recunoscut după conținut (`%PDF-`), nu după nume, și are cel mult 20 MB. Același
fișier a doua oară întoarce 409 cu `import_id` al importului existent.

**Unde ajung fișierele:** în `DIRECTOR_DOCUMENTE` (implicit `var/documente/`, ignorat de git),
numite după amprenta SHA-256. Directorul nu trebuie să fie servit de serverul web.

**Ce urmează după încărcare:** răspunsul vine imediat, cu starea `incarcat`; extragerea rulează
în fundal: `incarcat → extragere → revizuire` sau `eroare`, cu mesaj pentru operator (peste 300
de pagini, PDF ilizibil, niciun tabel de rezultate). Un import rămas în `extragere` înseamnă că
procesul s-a oprit la mijloc; `actualizat_la` spune când a început.

**Validarea** fiecărui rând separă ce oprește publicarea de ce doar atrage atenția:

- blocante: denumire lipsă, valori necitibile, numere de candidați negative sau fracționare,
  candidați ≠ promovați + respinși, medii în afara [1, 10], rata de promovare în afara
  [0, 100], media la examen lipsă deși cineva a promovat;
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

## Panoul admin

**Panoul admin** (`/admin`, în dezvoltare sau într-un build cu `VITE_ADMIN=1`) lucrează doar cu
API-ul: conectare, panou, încărcare cu urmărirea extragerii, coada de revizuire (decizii,
excluderi, corecții, „pregătit”, publicare pentru administrator), registrul de instituții
(profiluri, limbi, denumirea publică), publicările (cu retragerea versiunii live) și lista
rapoartelor încărcate; un import nepublicat se poate anula din coadă.
În dezvoltare pornește API-ul cu `npm run api:dev` (portul 8000) și site-ul cu `npm run dev`; Vite trimite `/api` mai departe,
deci cookie-ul de sesiune și verificarea `Origin` funcționează ca în producție.

## Sistemul complet în Compose

**Sistemul complet în Compose:** `docker compose up -d --build` pornește `db`, `api` (migrațiile
rulează la pornire; fiecare raport se citește într-un proces separat, cu limite de memorie și
timp) și `web` (nginx pe <http://localhost:8080>: site-ul, `/admin`, `/data/` din volumul de
publicare, proxy `/api`). Datele inițiale: `docker compose exec api python -m app.cli
date-initiale --email <administrator>`. Scenariul de prezentare: [`prezentare.md`](prezentare.md).

## Erori și protecții

Toate erorile vin ca `application/problem+json`, cu `detail` în română. Cererile care modifică
ceva trebuie să poarte antetul `Origin` egal cu `ORIGINE_PERMISA`; corpul cererii e limitat
înainte de a fi citit, chiar și fără autentificare.

Textele scrise de operator au o lungime maximă, verificată pe server: motivele și nota publicării
1000 de caractere, denumirea, raionul și localitatea unei instituții 200, emailul la autentificare
320, parola 1024 (o parolă nouă are între 12 și 1024 de caractere). Peste limită, răspunsul e 422.
