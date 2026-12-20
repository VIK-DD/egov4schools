# Datele: de la PDF-ul ANCE la site

← [Înapoi la README](../README.md) · [`data/README.md`](../data/README.md) · [API](api.md)

## Cum pui date reale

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
