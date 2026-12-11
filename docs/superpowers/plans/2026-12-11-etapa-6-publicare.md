# Etapa 6 — Statistici și publicare

Spec: `docs/superpowers/specs/2026-09-16-backend-design.md`, secțiunile 3 (pasul 7) și 4.
Branch: `feat/etapa-6-publicare`, pornit din `feat/etapa-5-potrivire` (PR #15 încă deschis).

## Decizii de design

- **Ce se publică:** rândurile decise `existenta`/`noua` ale importurilor `publicat`, cu valorile
  efective (corecțiile aplicate). Rândurile excluse nu intră.
- **Statistici** calculate, niciodată introduse: pe sesiune — candidați, promovați, rata, media
  la examen ponderată cu candidații, mediana, numărul de instituții, distribuția pe raioane,
  diferența națională (examen − liceu, ponderată); poziția fiecărei instituții față de ea,
  descriptiv, cu toleranță de 0,10 puncte; evoluția pe sesiuni.
- **`diferenta` în `licee.json`** se calculează din cele două medii (cu semn), nu se ia din raport.
- **Media la examen lipsă** (nimeni n-a promovat): `Sesiune.mediaExamen` e obligatoriu în
  frontend, deci sesiunea nu intră în `licee.json`; rezultatul intră în statistici și instituția
  e listată în `statistici.json` → `fara_medie_examen`. Limitare declarată; frontend-ul o va trata.
- **Snapshot:** `publicat/versiuni/v{N}/` scris într-un director temporar și redenumit;
  `publicat/curent` e un symlink către versiune, înlocuit atomic (`os.replace`) abia după commit.
- **Publicare** (rol `administrator`): `pregatit → publicat`; importul publicat anterior pentru
  aceeași sesiune devine `inlocuit`. Migrația `0007` leagă publicarea de importul publicat și de
  cel înlocuit, ca retragerea să le poată restaura.
- **Retragere:** doar ultima publicare activă; importul ei → `retras`, cel înlocuit → `publicat`,
  `curent` → versiunea activă anterioară (sau dispare, dacă nu există).

## Task-uri

1. Migrația `0007` + `DIRECTOR_PUBLICARE`.
2. `app/statistici.py` — calcule pe sesiune, poziție, evoluție.
3. `app/publicare.py` — snapshot (4 fișiere JSON deterministe), scriere atomică.
4. Publicare și retragere, cu audit.
5. Rute: `POST /api/importuri/{id}/publicare`, `GET /api/publicari`,
   `POST /api/publicari/retragere`, `GET /api/importuri/{id}/statistici` (previzualizare).
6. Documentație, PR.
