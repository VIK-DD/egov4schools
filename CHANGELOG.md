# Jurnalul schimbărilor

Tot ce s-a schimbat important în eGov4Schools, de la o versiune la alta.
Formatul urmează [Keep a Changelog](https://keepachangelog.com/ro/1.1.0/), iar versiunile,
[Semantic Versioning](https://semver.org/lang/ro/).

← [Înapoi la README](README.md)

## [0.1.0] — în pregătire

Prima versiune în care tot fluxul funcționează cap-coadă: raportul ANCE intră în panou,
un om revizuiește ce nu e sigur, iar site-ul public arată versiunea publicată.
Data se completează când versiunea primește tag-ul `v0.1.0`.

### Site public

- Ecranele din Figma: acasă, listă, comparație, fișa liceului, situația națională, metodologie (#1).
- Liceele fără medie la examen apar cu „—” și explicație, nu sunt ascunse (#21).
- Zece reparații mici în listă, comparație și statistici; clasamentul „cele mai bune rezultate” pe sesiunea anului (#30).
- Regulile CSS rămase de la machete, scoase (#29).
- Fișa descrie notarea școlii față de diferența națională, nu față de zero; liceele dispărute din date nu mai ocupă locuri în comparație (#34).
- Pe date demonstrative, acasă, lista și graficele nu mai spun „date oficiale” sau „Sursa: ANCE”; banda galbenă nu mai arată comenzi de dezvoltare; raioanele fără rezultate în sesiune nu mai apar ca rânduri de zerouri (#37).
- Focusul trece pe rezultate la schimbarea paginii; butonul „Compară” dezactivat își spune motivul și cititoarelor de ecran; pe date reale, Metodologia oferă `aliasuri.json` (#39).
- Mediile se compară așa cum sunt afișate (insigna „cel mai bun”, locul în clasament, filtrul de medie, distribuția); la egalitate, ordinea e după nume; Comparația și Situația națională tratează corect o singură sesiune; Escape închide meniul de pe telefon (#41).
- Fișierul de date e verificat și pentru mediile pe discipline; profilurile necunoscute nu mai apar ca „undefined”; căutarea din Comparație arată localitatea (#42).

### Panoul de administrare

- Ecranele din Figma (#2), apoi legate de API-ul real (#17).
- Instituții (#19), anularea importurilor și Publicări (#20), Jurnal de activitate (#23), Conturi (#31).
- Jurnalul se citește pagină cu pagină, nu doar ultimele 100 de intrări (#34).
- După retragerea unei versiuni, formularul nu mai rămâne deschis pentru următoarea (#37).
- Importul reîncearcă după o eroare de rețea și spune de ce n-a mers reluarea; data descărcării e ziua locală; registrul și jurnalul de pe Panou au stări de eroare și de gol (#39).
- Jurnalul numește toate acțiunile, acordă numerele și arată anul la intrările vechi; coada de revizuire și autentificarea arată când așteaptă sau au eșuat (#43).
- Conturi: rolul se schimbă doar după „Salvează”; butoanele numesc contul pentru cititoarele de ecran; o blocare care trece de miezul nopții își arată data (#44).
- Formularul de retragere spune ce rămâne pe site după (altă versiune sau datele demonstrative) și arată progresul; Panoul nu mai trimite la o coadă de revizuire goală (#45).

### Backend

- Pipeline-ul de date ca bibliotecă, PostgreSQL cu invarianți, conturi și roluri (#5).
- API, încărcarea PDF-urilor și validarea (#4).
- Potrivirea și revizuirea (#15); statistici și publicare versionată, cu retragere (#16).
- Sesiunile se închid când un cont e oprit sau își schimbă parola (#31).
- Registrul acceptă doar tipurile de instituție cunoscute de potrivire (#34).
- Validarea blochează numerele de candidați fracționare și ratele în afara 0–100 %; încărcarea verifică adresa sursei și anul descărcării; textele operatorului și credențialele au lungimi maxime (#40).
- `ORIGINE_PERMISA` acceptă bara finală; limitele de timp și de memorie ale extragerii trebuie să fie pozitive (#43).

### Infrastructură

- Sistemul complet în Docker Compose: bază, API, nginx, date inițiale (#18).
- CI: build frontend, teste backend pe PostgreSQL, audit de dependențe; Dependabot săptămânal.

### Calitate

- Primele zece probleme din audit: căderi, accesul la panou, accesibilitate, dependențe (#3).
- Ghidul testerului, raportul de test și formularul de raportare (#22).
- Un test arată că extragerea nu încarcă `PIL.ImageMath`, partea din pillow afectată de CVE-2026-137940, care nu are încă versiune reparată (#40).

### Open beta

- Bot de Telegram pentru testeri: înscriere, misiuni din ghid, rapoarte cu răspuns, anunțuri. Rulează pe Telegram Serverless.

### Documentație

- README-ul rescris ca pagină de prezentare: banner, badge-uri, ce face site-ul și panoul,
  pornire rapidă, harta folderelor.
- Manualul tehnic mutat în `docs/`: [date](docs/date.md), [backend](docs/backend.md), [API](docs/api.md), [MUD](docs/mud.md).
- README scurt în fiecare folder principal: `src/`, `backend/`, `scripts/`, `deploy/`, `docs/`.
- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CITATION.cff`, `publiccode.yml`.
- Formulare noi de issue („Cifră sau potrivire greșită”, „Idee sau îmbunătățire”) și checklist pentru pull request-uri.

[0.1.0]: https://github.com/VIK-DD/egov4schools/releases/tag/v0.1.0
