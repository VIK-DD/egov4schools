# scripts/ — comenzi din terminal

Comenzi mici. Cele în Python sunt doar o ușă spre biblioteca din
[`backend/app/pipeline/`](../backend/app/pipeline/): logica stă acolo, testată, nu aici.

← [Înapoi la README](../README.md) · [Datele](../docs/date.md)

| Script | Ce face | Cum îl rulezi |
|---|---|---|
| `extract_ance.py` | citește tabelul dintr-un raport ANCE (PDF) și scrie rândurile în JSON | `uv run --project backend python scripts/extract_ance.py data/raw/<raport>.pdf -o data/randuri.json` |
| `normalize.py` | arată cum se reduc la aceeași cheie variantele reale ale unei denumiri | `npm run data:normalize` |
| `match.py` | potrivește rândurile extrase cu registrul; `--report` dă doar rezumatul | `python3 scripts/match.py --randuri data/randuri.json --report` |
| `build_dataset.py` | scrie `public/data/licee.json` cu setul demonstrativ (deocamdată doar demo) | `npm run data:build` |
| `check_links.py` | verifică linkurile relative și ancorele din toate fișierele `.md` | `npm run docs:links` (rulează și în CI) |
| `sync-mud.mjs` | copiază MUD din `node_modules` în `public/mud/` | singur, la `npm install`, `dev` și `build` |

## De știut

- `build_dataset.py` nu primește argumente și rescrie fișierul de fiecare dată, inclusiv data generării.
  Rulează-l doar când chiar vrei un set nou.
- Datele demonstrative au `provenienta: "demo"`, iar site-ul arată banda galbenă cât timp e așa.
  Pe site, datele oficiale ajung prin panoul de administrare, la publicare.
- `sync-mud.mjs` copiază folderul MUD **întreg**: încărcătorul își găsește fișierele relativ la `mud.esm.js`.
  De ce nu importăm pachetul direct: [`docs/mud.md`](../docs/mud.md).
