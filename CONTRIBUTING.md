# Cum contribui la eGov4Schools

Mulțumim că vrei să ajuți! Proiectul e mic intenționat, așa că regulile de mai jos sunt puține,
dar se respectă.

← [Înapoi la README](README.md)

## Moduri de a ajuta

| Vrei să… | Atunci |
|---|---|
| testezi site-ul sau panoul | citește [ghidul testerului](docs/qa/ghid-tester.md) și raportează cu formularul „Problemă găsită la testare” |
| semnalezi o cifră care pare greșită | deschide un issue „Cifră sau potrivire greșită”, cu liceul, sesiunea și unde ai văzut-o |
| propui o idee | deschide un issue „Idee sau îmbunătățire” |
| scrii cod sau documentație | citește mai departe |
| raportezi o problemă de securitate | **nu** deschide issue public, vezi [`SECURITY.md`](SECURITY.md) |

## Pregătirea

Ai nevoie de Node 22, Python 3.13 cu [uv](https://docs.astral.sh/uv/) și Docker.

```bash
npm install
npm run data:build
npm run dev                 # site-ul, pe http://localhost:5173

cp .env.example .env        # pune o parolă în POSTGRES_PASSWORD
npm run db:up && npm run db:migrate
npm run api:dev             # API-ul, pe http://localhost:8000
npm run backend:test
```

## Fluxul de lucru

1. Lucrezi pe o ramură nouă din `main`, nu direct pe `main`.
2. Commit-uri mici, fiecare cu un singur motiv.
3. Deschizi un pull request; șablonul îți arată ce să verifici.
4. CI-ul trebuie să treacă: build-ul frontend, testele backend și auditul dependențelor.

### Mesajele de commit

Ca în istoricul repo-ului: un tip, opțional zona, apoi ce se schimbă, în engleză.

```text
feat(admin): accounts screen for administrators
fix(statistici): skip sessions with no candidates in subject averages
docs: an index page for docs/
```

Tipuri folosite: `feat`, `fix`, `docs`, `refactor`, `test`, `style`, `deps`.

## Regulile proiectului

**Pentru toată lumea**

- Nu adăuga dependențe fără să întrebi întâi într-un issue. Stack-ul e mic intenționat.
- Nu ghici niciodată o potrivire de instituție. Ce nu se poate decide mecanic ajunge la un om.
- Nu scoate banda de avertisment cât timp datele sunt `"demo"`.
- Indicatorul de inflație a notelor se descrie, nu acuză: „notează mai sever / mai indulgent”.

**Frontend**

- Fiecare culoare, spațiere, rază și mărime de font vine dintr-un token MUD. Nicio valoare scrisă de mână.
  Dacă lipsește un token, spune-o în pull request; nu inventa unul local.
- Pe fundaluri colorate, textul ia `--color-text-base-inverse-on-color`.
  Pe fundaluri `-secondary`, perechea `-on-secondary`.
- Fără glassmorphism: suprafețele translucide nu pot garanta contrastul.
- Verifică fiecare ecran în tema deschisă **și** în cea închisă.

**Backend**

- Întâi testele, apoi codul.
- `backend/app/pipeline/` rămâne bibliotecă pură: fără `print`, fără argumente, fără bază de date.
- Migrațiile se adaugă, nu se rescriu.
- Comentariile în engleză, puține. Numele din domeniu și textele pentru oameni, în română.

## Limba

Interfața, documentația și issue-urile sunt în română. Codul, comentariile și mesajele de commit,
în engleză. Dacă nu scrii în română, scrie în engleză: ne descurcăm.

## Comportament

Participând, accepți [Codul de conduită](CODE_OF_CONDUCT.md).
