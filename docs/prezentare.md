# Scenariul de prezentare

Sistemul complet pe un singur calculator: site public, panou admin, API și bază de date.
Durează în jur de 15 minute, plus primul build al imaginilor.

## Pregătire (o singură dată)

1. Docker pornit, `.env` creat din `.env.example` (cel puțin `POSTGRES_PASSWORD`).
2. Rapoartele ANCE în `data/raw/`, cu numele din `data/surse.json` (vezi `data/README.md`).
3. Pornește totul:

   ```bash
   docker compose up -d --build
   ```

4. Creează contul de administrator (parola se cere la tastatură, nu apare în istoric):

   ```bash
   docker compose exec api python -m app.cli creeaza-utilizator --email admin@exemplu.md --nume "Administrator" --rol administrator
   ```

5. Încarcă datele inițiale:

   ```bash
   docker compose exec api python -m app.cli date-initiale --email admin@exemplu.md
   ```

   Sesiunea cea mai veche (2016) întemeiază registrul și se publică. Celelalte opt se
   potrivesc cu el: cam 55–70 % din rânduri automat, restul așteaptă un om.

Totul e la <http://localhost:8080>. De la zero: `docker compose down -v` șterge baza,
documentele și publicările.

## Ce arăți

1. **Site-ul public** (`/`): datele reale publicate, fără banda „date demonstrative”.
   Fișa unui liceu, comparația, situația națională.
2. **Panoul** (`/admin`): conectarea; panoul arată registrul, sesiunea publicată, coada.
3. **Coada de revizuire**: un nume abreviat („M.EMINESCU”) cu sugestii și scoruri; motivul
   pentru care mașina nu a decis singură. Confirmă una (Enter), creează o instituție nouă (N),
   exclude un rând de total cu motiv.
4. **Jurnalul**: fiecare decizie apare cu autorul ei — nimic nu se schimbă fără urmă.
5. **Import**: încarcă un raport de colegii din `data/raw/`; extragerea rulează într-un proces
   separat, cu limite, iar ecranul îi urmărește starea până la coada de revizuire.
6. **Publicarea** (după ce o sesiune nu mai are rânduri nedecise): „Marchează pregătit”, apoi
   „Publică”. Site-ul public citește noua versiune la următoarea încărcare; `GET /api/publicari`
   arată versiunile, iar retragerea o readuce pe cea anterioară.

## Ce spui despre limite

- Media BAC nu măsoară predarea; depinde și de elevii admiși. O sesiune nu e o tendință.
- Diferența dintre media de la examen și cea din liceu e descriptivă, nu o acuzație.
- Rapoartele ANCE nu au cod de instituție: identitatea se reconstruiește din nume și
  localitate, iar ce nu e sigur ajunge la un om.
- MPass și MCloud nu sunt integrate încă; autentificarea e locală, în spatele unei interfețe
  care le poate primi.
