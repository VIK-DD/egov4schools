# Backend

În construcție, pe etape — designul complet e în
[`superpowers/specs/2026-09-16-backend-design.md`](superpowers/specs/2026-09-16-backend-design.md).
Dependențele se gestionează cu [uv](https://docs.astral.sh/uv/).

## Teste

```bash
npm run backend:test   # testele backend-ului
```

## Pipeline-ul

Etapa 1 (gata): pipeline-ul de date e bibliotecă în `backend/app/pipeline`, cu teste.
Scripturile din `scripts/` sunt doar comenzi peste ea.

## Baza de date

Etapa 2 (gata): PostgreSQL 17 în Compose, modelele și migrațiile Alembic, cu invarianții
impuși de bază, nu doar de cod.

```bash
cp .env.example .env   # pune o parolă în POSTGRES_PASSWORD
npm run db:up          # pornește Postgres pe 127.0.0.1:5433
npm run db:migrate     # aduce schema la zi
```

Baza ascultă doar pe interfața locală și nu e expusă în afara acestei mașini.
Parola stă în `.env`, care nu intră în repo.

Ce impune baza, dincolo de coloane: rândurile unui import au poziții unice; un rând
potrivit trebuie să numească instituția; o excludere cere motiv; orice decizie e datată;
corecțiile ating doar câmpuri numerice și au explicație; jurnalul de audit se poate doar
completa, nu modifica. Testele din `backend/tests/db/` le verifică una câte una,
provocând eroarea și citind numele constrângerii.

Migrațiile se adaugă, nu se rescriu: constrângerile noi intră într-un fișier nou din
`backend/migrations/versions/`, ca în `0003` și `0005`.

## Conturi

Etapa 3 (gata): parole argon2id, sesiuni, blocare după încercări eșuate, două roluri
(`operator`, `administrator`) și audit. Nu există înregistrare publică — primul cont se
creează din terminal:

```bash
uv run --directory backend python -m app.cli creeaza-utilizator \
    --email nume@example.md --nume "Nume Complet" --rol administrator
```

Parola se cere interactiv, niciodată ca argument: un argument ar rămâne în istoricul
shell-ului și s-ar vedea în lista de procese. Mai există `listeaza-utilizatori`,
`dezactiveaza-utilizator` și `schimba-parola`.

Ce ține sistemul de la sine:

- Orice autentificare eșuată întoarce același mesaj — parolă greșită, cont inexistent,
  blocat sau dezactivat, totuna. Motivul real intră doar în jurnalul de audit.
- O adresă necunoscută e verificată contra unui hash-momeală, ca timpul de răspuns să nu
  spună dacă adresa există.
- Cinci eșecuri blochează contul 15 minute; blocarea se citește din ceas, nu dintr-un job.
- Sesiunile țin 8 ore, iar în bază stă doar `sha256(token)`. Tokenul se întoarce o
  singură dată, la creare.
- Contul dezactivat rămâne în bază — jurnalul trimite la el — dar nu se mai autentifică,
  iar sesiunile lui încetează să mai fie valide.
- Încercările făcute în paralel se numără toate: contul e blocat pe rând în timpul verificării.
