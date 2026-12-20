# Datele: de la PDF-ul ANCE la site

← [Înapoi la README](../README.md) · [`data/README.md`](../data/README.md) · [API](api.md)

## Cum pui date reale

1. Descarcă rapoartele de pe [ance.gov.md](https://ance.gov.md), cu numele din
   [`data/surse.json`](../data/surse.json), și pune-le în `data/raw/` (detalii în [`data/README.md`](../data/README.md)).
2. Pornește sistemul complet și încarcă-le în bază:

```bash
docker compose up -d --build
docker compose exec api python -m app.cli date-initiale --email <administrator>
```

3. În panou (`/admin`): revizuiești ce n-a putut decide mașina, marchezi importul „pregătit” și îl publici.
   Site-ul citește versiunea publicată de la `/data/`, iar banda de avertisment dispare singură,
   pentru că `provenienta` devine `"ance"`.

Pașii, cu ce arăți la fiecare: [`prezentare.md`](prezentare.md).

### Doar extragerea, din terminal

Ca să vezi ce citește pipeline-ul dintr-un raport, fără bază de date:

```bash
uv run --project backend python scripts/extract_ance.py data/raw/licee_an_curent_2025.pdf -o data/randuri.json
python3 scripts/match.py --randuri data/randuri.json --report
```

`npm run data:build` scrie deocamdată doar setul demonstrativ.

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
