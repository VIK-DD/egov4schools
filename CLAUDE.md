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
- **Public înainte de admin.** Panoul de administrare are sens abia după aprobarea MEC,
  pentru că fluxul lor de lucru îi definește forma.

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

## Bug cunoscut: `@egov-moldova/mud@1.1.9`

Pachetul declară în `exports` patru intrări care **lipsesc din arhiva publicată pe npm**:

- `dist/index.js` (intrarea principală)
- `dist/index.cjs.js`
- `dist/esm/loader.js` — ținta lui `@egov-moldova/mud/loader`
- `dist/components/index.js`

Doar `dist/mud/**` e livrat efectiv.

Concret: `import { defineCustomElements } from '@egov-moldova/mud/loader'` nu se rezolvă
și build-ul eșuează cu `UNRESOLVED_IMPORT`.

**Ocolirea, deja implementată:** `scripts/sync-mud.mjs` copiază `dist/mud/` în `public/mud/`
la fiecare `install`, `dev` și `build`; `index.html` îl încarcă în trei linii, exact cum
documentează `INTEGRATION.md` din repo-ul MUD.

Folderul se copiază **întreg** — încărcătorul Stencil își găsește chunk-urile și SVG-urile
prin `import.meta.url`, relativ la `mud.esm.js`.

Nu încerca să revii la importul din pachet până nu verifici că fișierele există.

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
  → scripts/extract_ance.py    tabel din PDF, mapare după antet (anexele vechi au 9 coloane, cele noi 11)
  → scripts/normalize.py       denumire → cheie stabilă
  → scripts/match.py           potrivire cu registrul, doar în aceeași localitate
  → scripts/build_dataset.py   public/data/licee.json
```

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
