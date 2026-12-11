# Etapa 7 — Panoul admin pe date reale

Spec: secțiunea 6 și „Rafinare la etapa 7”: ecranele există pe `src/lib/admin/demo.ts`;
etapa înlocuiește stratul de date cu apeluri reale, fără să redeseneze machetele.
Branch: `feat/etapa-7-panou-admin`, peste `feat/etapa-6-publicare`.

## Decizii

- **Client API** (`src/lib/admin/api.ts`): `fetch` pe același origin, cookie-ul de sesiune merge
  singur; erorile `problem+json` devin `EroareApi` cu `detail` în română. În dezvoltare, Vite
  trimite `/api` la `localhost:8000` (proxy), deci cookie-ul și antetul `Origin` sunt cele reale.
- **Autentificare:** cadrul admin întreabă `GET /api/autentificare`; la 401 arată formularul de
  conectare (în ecranul admin, fără rută nouă). Ieșirea din cont e în blocul utilizatorului.
- **Panou:** `GET /api/panou` (nou) — instituții în registru, sesiuni publicate, rânduri
  nedecise, ultimul import cu împărțirea automate / de revizuit / excluse; `GET /api/jurnal`
  (nou) — ultimele acțiuni din audit, cu numele autorului.
- **Import:** formular real (fișier, sesiune, URL sursă, data descărcării); procesarea urmărește
  starea importului, nu un cronometru. Tabelul de coloane descrie maparea fixă a extractorului.
- **Revizuire:** coada importului în `revizuire` (cel mai recent, sau `?import=`); deciziile merg
  la API. „Amână” rămâne doar în interfață. Anularea (Ctrl+Z) dispare: API-ul nu readuce un rând
  la „nedecis”. Când coada e goală: „Marchează pregătit”, apoi „Publică” pentru administrator.
- **Documente:** rapoartele ANCE încărcate (`GET /api/importuri`). Ordinele MEC nu au model în
  spec; rămân în afara etapei.
- `demo.ts` dispare. Panoul rămâne în afara build-ului public fără `VITE_ADMIN=1`.

## Task-uri

1. Backend: `GET /api/panou`, `GET /api/jurnal`, împărțirea rândurilor pe import.
2. Client API, proxy Vite, autentificare și ieșire.
3. Panou.  4. Import.  5. Revizuire.  6. Documente; scoate `demo.ts`.
7. Verificare în browser, ambele teme; documentație; PR.
