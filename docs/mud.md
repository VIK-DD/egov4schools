# MUD în eGov4Schools

Interfața folosește [Modelul Unitar de Design](https://mud.egov.md), sistemul de design al statului.

← [Înapoi la README](../README.md)

## Bug-ul de împachetare din 1.1.9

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

## Tema închisă

MUD livrează tema închisă ca suprascriere de tokens sub `[data-theme='dark']`.
`src/lib/useTema.ts` pune atributul pe `<html>` și atât — nu există o a doua foaie de stil
de întreținut. Preferința se salvează în `localStorage`, cu revenire la setarea sistemului.

## Regula de stilizare

Fiecare culoare, spațiere, rază și dimensiune de font vine dintr-un token MUD
(`var(--color-…)`, `var(--spacing-…)`, `var(--border-radius-…)`, `var(--font-size-…)`).
Dacă un token lipsește, se adaugă în MUD — nu se scrie o valoare locală.
