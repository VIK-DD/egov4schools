# eGov4Schools — context pentru agent

Platformă publică prin care **părinții** compară liceele din Republica Moldova pe baza
rezultatelor la bacalaureat. Proiect civic independent, neoficial.

Răspunde în română.

---

## Decizii deja luate — nu le redeschide

- **Doar licee.** Bacalaureatul există doar pentru clasele X–XII. Gimnaziile și școlile
  primare nu au indicator național comparabil, deci nu apar în v1.
- **Fără conturi de utilizator.** Nu colectăm date personale. Nicio autentificare publică.
- **Fără glassmorphism.** MUD e un sistem construit pe contrast predictibil; suprafețele
  translucide nu pot garanta WCAG. Tema închisă da, sticla nu.
- **Stack: Vite + React 19 + TypeScript.** Nu Tailwind — stilizarea folosește tokens MUD.
  Backend: **Python 3.13 + FastAPI + PostgreSQL**, gestionat cu uv.
- **Sistem complet înainte de MEC** (schimbat 2026-09-16; înlocuiește „public înainte de
  admin”). Proiectul se prezintă MEC gata făcut, cu panou admin. Panoul urmează fluxul
  datelor (import → validare → revizuire → publicare), nu un flux MEC ghicit; rolurile rămân
  minime. MPass/MCloud doar în spatele unor adaptoare. Site-ul public rămâne static,
  regenerat la publicare. Design: `docs/superpowers/specs/2026-09-16-backend-design.md`.

## Regula de stilizare

Fiecare culoare, spațiere, rază și dimensiune de font vine dintr-un token MUD
(`var(--color-…)`, `var(--spacing-…)`, `var(--border-radius-…)`, `var(--font-size-…)`).

**Nicio valoare scrisă de mână în CSS.** Dacă un token lipsește, semnalează — nu inventa
o valoare locală.

Scala de spacing: 0, 2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 56, 64, 80, 96, 120.
Raze: 0, 4, 6, 8, 12, 16, 24, 32, full.

### Două capcane de contrast, prinse deja

1. Pe suprafețe **cromatice** (`background/brand-default`, `positive-default`, …) textul ia
   `--color-text-base-inverse-on-color` — alb constant în ambele teme. NU
   `base-inverse-default`, care se inversează cu tema și dă text negru pe buton albastru
   în dark.
2. Pe suprafețe `-secondary` textul ia perechea `-on-secondary`, nu `-default`.
   `text/brand-default` pe `background/brand-secondary` e albastru pe albastru.

Verifică orice combinație nouă în ambele teme înainte de commit.

---

## Bug cunoscut (rezolvat în 1.2.5): `@egov-moldova/mud@1.1.9`

Versiunea 1.1.9 declara în `exports` patru intrări care **lipseau din arhiva publicată pe npm**:

- `dist/index.js` (intrarea principală)
- `dist/index.cjs.js`
- `dist/esm/loader.js` — ținta lui `@egov-moldova/mud/loader`
- `dist/components/index.js`

Doar `dist/mud/**` era livrat efectiv.

Concret: `import { defineCustomElements } from '@egov-moldova/mud/loader'` nu se rezolva
și build-ul eșua cu `UNRESOLVED_IMPORT`.

**Ocolirea, deja implementată:** `scripts/sync-mud.mjs` copiază `dist/mud/` în `public/mud/`
la fiecare `install`, `dev` și `build`; `index.html` îl încarcă în trei linii, exact cum
documentează `INTEGRATION.md` din repo-ul MUD.

Folderul se copiază **întreg** — încărcătorul Stencil își găsește chunk-urile și SVG-urile
prin `import.meta.url`, relativ la `mud.esm.js`.

**Stare la 2026-12-15:** cu `@egov-moldova/mud@1.2.5` (instalat acum) toate cele patru
intrări există, iar `@egov-moldova/mud/loader` se rezolvă. Ocolirea rămâne în loc: merge, iar
trecerea la importul din pachet e o decizie separată, nu o curățenie. Dacă o faci, verifică
build-ul și ambele teme, și nu cobori sub 1.2.5.

---

## Date

`npm run data:build` generează `public/data/licee.json`.

Fără rapoarte în `data/raw/`, produce **date demonstrative** marcate `provenienta: "demo"`,
iar interfața afișează o bandă galbenă de avertisment. Denumirile sunt generice
(„Liceul Teoretic nr. 12"), cifrele sunt generate determinist.

**Nu scoate banda de avertisment** cât timp `provenienta` e `"demo"`. Cifrele plauzibile
prezentate ca reale sunt riscul principal al acestui proiect.

### Pipeline

```
data/raw/*.pdf
  → backend/app/pipeline/extract.py    tabel din PDF, mapare după antet (anexele vechi au 9 coloane, cele noi 11)
  → backend/app/pipeline/normalize.py  denumire → cheie stabilă
  → backend/app/pipeline/match.py      potrivire cu registrul, doar în aceeași localitate normalizată
  → scripts/build_dataset.py           public/data/licee.json (deocamdată doar demo)
```

`scripts/extract_ance.py`, `normalize.py`, `match.py` sunt doar CLI peste bibliotecă.
Extragerea rulează prin mediul backend-ului:
`uv run --project backend python scripts/extract_ance.py <raport.pdf>`.

Rapoartele ANCE **nu conțin cod de instituție**. Identitatea se reconstruiește din
denumire + localitate. Praguri: ≥ 0,95 automat, ≥ 0,80 revizuire umană, sub — instituție nouă.

Ce nu se poate decide mecanic ajunge la un om. **Nu ghici niciodată o potrivire.**

Diferențe reale între rapoarte: diacritice cu sedilă vs virgulă, forma juridică prezentă sau
absentă, ghilimele duplicate din export CSV, localitatea lipită de denumire, prenume
abreviate („M.EMINESCU" vs „Mihai Eminescu").

---

## Ce urmează

1. `extract_ance.py` testat pe rapoarte reale, toate sesiunile
2. Registru cu identificatori stabili + tabel de alias-uri publicat
3. Ecran de comparație (până la 3 instituții)
4. Fișa instituției, cu evoluția pe sesiuni
5. Situația națională
6. Date și metodologie, cu limitările declarate
7. Panou admin — întâi coada de revizuire, abia apoi încărcarea documentelor

Machetele tuturor acestor ecrane există în Figma: fișierul „eGov4Schools — MUD",
în temă deschisă și închisă, cu prototip funcțional.

---

## Indicatorul care contează

Rapoartele conțin `Media pe examen`, `Media pe anii de liceu` și `Diferența dintre medii`.

Diferența dintre nota dată de școală și nota de la examenul extern e un indicator de
**inflație a notelor** — pentru un părinte răspunde la „pot avea încredere în notele pe care
școala le dă copilului meu?". Nimeni nu publică asta ca produs.

Prezint-o descriptiv („notează mai sever / mai indulgent decât media națională"), niciodată
ca acuzație. Poate reflecta și emoția examenului sau profilul clasei.

---

## Limitări de declarat în interfață

- Media BAC nu măsoară predarea — depinde și de elevii admiși
- O școală care trimite la examen doar elevii buni poate avea medie mare și puțini candidați
- O sesiune nu e o tendință
- Dotarea, cadrele didactice și atmosfera nu se văd în date

---

## Reguli de lucru

- Înainte de a scrie într-un folder, listează-l. (Lecție plătită: o sesiune anterioară a
  suprascris fișiere dintr-un proiect existent pentru că n-a verificat întâi.)
- `git status` curat înainte de schimbări mari.
- Nu adăuga dependențe fără să întrebi. Stack-ul e intenționat mic.
- Verifică în ambele teme înainte să declari ceva terminat.

## Backend — reguli

- Se construiește pe etape; lista și starea lor sunt în spec (secțiunea „Etape”), planurile
  în `docs/superpowers/plans/`. Fiecare etapă: teste întâi, apoi implementare.
- `backend/app/pipeline/` rămâne bibliotecă pură: fără `print`, fără argumente, fără DB.
- Comentarii în engleză, puține. Identificatorii de domeniu și textele pentru oameni în română.
- `npm run backend:test` trebuie să treacă înainte de orice commit.
- Nu se mai dezvoltă pe macOS 12 Intel (din 2026-12-01), deci `pyproject.toml` nu mai
  fixează `pypdfium2<5` și `cryptography<49`; toate platformele iau ultimele versiuni.
