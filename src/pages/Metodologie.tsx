import { useMemo, type ReactNode } from 'react'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { numar } from '../lib/format'
import { acord } from '../lib/statistici'
import type { Dataset } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL } from '../lib/types'

const SURSE = [
  {
    cod: 'ANCE',
    nume: 'Agenția Națională pentru Curriculum și Evaluare',
    text: 'Rapoartele finale ale sesiunilor de bacalaureat, pe instituție: candidați, promovați, rata de promovare, media pe examen și media pe anii de liceu.',
    url: 'https://ance.gov.md',
    frecventa: 'anual, după fiecare sesiune',
  },
  {
    cod: 'MEC',
    nume: 'Ministerul Educației și Cercetării',
    text: 'Ordine, regulamente, calendare și note informative. Sunt afișate cu link către documentul original, nu republicate ca document propriu.',
    url: 'https://mec.gov.md',
    frecventa: 'pe măsura publicării',
  },
  {
    cod: 'AGE',
    nume: 'Agenția de Guvernare Electronică',
    text: 'Modelul Unitar de Design — sistemul vizual folosit de acest site, pentru ca interfața să fie consecventă cu serviciile publice.',
    url: 'https://mud.egov.md',
    frecventa: 'versiunea 1.1.9',
  },
]

const PASI = [
  {
    titlu: 'Extragere',
    text: 'Tabelul este citit din PDF-ul publicat de ANCE. Coloanele sunt mapate către câmpurile registrului; numerotarea din raport este ignorată, pentru că se schimbă anual.',
  },
  {
    titlu: 'Normalizare',
    text: 'Diacriticele cu sedilă devin diacritice cu virgulă, forma juridică („Instituția Publică”) este eliminată, ghilimelele duplicate sunt curățate, iar localitatea lipită de denumire este separată.',
  },
  {
    titlu: 'Potrivire',
    text: 'Denumirea normalizată este comparată cu registrul, doar în aceeași localitate. De la 0,95 în sus potrivirea e automată, între 0,80 și 0,95 decide un om, sub 0,80 e o instituție nouă. Nimic nu se ghicește.',
  },
  {
    titlu: 'Publicare',
    text: 'Fiecare instituție primește un identificator stabil, care nu se schimbă între sesiuni. Abia atunci datele apar pe site.',
  },
]

const LIMITARI = [
  {
    titlu: 'Doar liceele',
    text: 'Examenul de bacalaureat există doar pentru clasele X–XII. Pentru gimnazii și școli primare nu avem un indicator comparabil la nivel național, deci nu apar aici.',
  },
  {
    titlu: 'Media nu măsoară predarea',
    text: 'O medie mare depinde și de elevii pe care instituția îi primește, nu doar de cum îi învață. Un liceu cu admitere selectivă pornește avantajat.',
  },
  {
    titlu: 'Promovarea poate fi filtrată',
    text: 'O instituție care trimite la examen doar elevii pregătiți poate avea o medie mare și un număr mic de candidați. Privește întotdeauna și câți absolvenți au susținut examenul.',
  },
  {
    titlu: 'O sesiune nu e o tendință',
    text: 'Un an slab poate însemna o generație, un profesor plecat sau o schimbare de programă. Compară evoluția pe mai multe sesiuni, nu o singură cifră.',
  },
  {
    titlu: 'Diferența dintre note nu e o acuzație',
    text: 'Diferența dintre media de liceu și nota de la examen arată cât de apropiate sunt cele două. Poate reflecta și emoția examenului sau profilul clasei.',
  },
  {
    titlu: 'Nu acoperim viața școlii',
    text: 'Dotarea, cadrele didactice, distanța de acasă, activitățile extrașcolare și atmosfera contează la fel de mult — și nu se văd în date.',
  },
]

export default function Metodologie() {
  useTitlu('Date și metodologie')
  return <CuDate>{(date) => <Continut date={date} />}</CuDate>
}

function csvCamp(v: string | number | null | undefined): string {
  if (v === null || v === undefined) return ''
  const s = String(v)
  return /[",\n;]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

function construiesteCsv(date: Dataset): string {
  const cap = [
    'id', 'denumire', 'raion', 'localitate', 'profiluri', 'limbi', 'an',
    'candidati', 'promovati', 'respinsi', 'rata_promovare', 'media_examen', 'media_liceu', 'diferenta',
  ]
  const randuri = date.licee.flatMap((l) =>
    [...l.sesiuni]
      .sort((a, b) => a.an - b.an)
      .map((s) =>
        [
          l.id,
          l.denumire,
          l.raion,
          l.localitate,
          l.profiluri.map((p) => ETICHETE_PROFIL[p]).join(' / '),
          l.limbi.map((x) => ETICHETE_LIMBA[x]).join(' / '),
          s.an,
          s.candidati,
          s.promovati,
          s.respinsi,
          s.rataPromovare,
          s.mediaExamen,
          s.mediaLiceu,
          s.diferenta,
        ]
          .map(csvCamp)
          .join(','),
      ),
  )
  // BOM so spreadsheet apps read the Romanian diacritics as UTF-8.
  return `﻿${[cap.join(','), ...randuri].join('\r\n')}\r\n`
}

function marime(octeti: number): string {
  if (octeti < 1024 * 1024) return `${numar(Math.round(octeti / 1024))} KB`
  return `${(octeti / 1024 / 1024).toFixed(1).replace('.', ',')} MB`
}

function Continut({ date }: { date: Dataset }) {
  const primul = Math.min(...date.sesiuni)
  const ultimul = Math.max(...date.sesiuni)
  const sufix = date.provenienta === 'demo' ? '-demo' : ''
  const numeCsv = `rezultate-bac-${primul}-${ultimul}${sufix}.csv`

  const csv = useMemo(() => new Blob([construiesteCsv(date)], { type: 'text/csv;charset=utf-8' }), [date])

  function descarcaCsv() {
    const url = URL.createObjectURL(csv)
    const a = document.createElement('a')
    a.href = url
    a.download = numeCsv
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 0)
  }

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Date și metodologie' }]}
        titlu="Date și metodologie"
        sub="De unde vin cifrele, cum sunt prelucrate și ce nu pot spune."
      />

      <div className="continut metodologie">
        <Sectiune
          id="surse"
          titlu="De unde vin datele"
          sub="Toate cifrele de pe acest site provin din rapoarte publicate de instituțiile statului. Nu colectăm și nu generăm date proprii."
        >
          {date.provenienta === 'demo' && (
            <p className="metodologie__avertisment" role="note">
              <strong>Atenție:</strong> cât timp banda galbenă este vizibilă, site-ul afișează date demonstrative
              generate pentru dezvoltare, nu rapoartele ANCE.
            </p>
          )}
          <div className="grila grila--3">
            {SURSE.map((s) => (
              <article key={s.cod} className="card-info">
                <span className="insigna insigna--brand">{s.cod}</span>
                <h3 className="card-info__titlu">{s.nume}</h3>
                <p className="card-info__text">{s.text}</p>
                <p className="card-info__subsol">
                  <a className="legatura" href={s.url} target="_blank" rel="noopener noreferrer">
                    {s.url.replace('https://', '')} ↗<span className="sr-only"> (se deschide într-o filă nouă)</span>
                  </a>
                  <span>{s.frecventa}</span>
                </p>
              </article>
            ))}
          </div>
        </Sectiune>

        <Sectiune
          id="prelucrare"
          titlu="Cum sunt prelucrate"
          sub="Rapoartele ANCE sunt publicate ca PDF, cu denumiri de instituții scrise diferit de la an la an. Patru pași transformă asta în date comparabile."
        >
          <ol className="grila grila--4 pasi">
            {PASI.map((p, i) => (
              <li key={p.titlu} className="card-info">
                <span className="pasi__numar" aria-hidden="true">
                  {i + 1}
                </span>
                <h3 className="card-info__titlu">{p.titlu}</h3>
                <p className="card-info__text">{p.text}</p>
              </li>
            ))}
          </ol>
        </Sectiune>

        <Sectiune
          id="limitari"
          titlu="Ce nu vă putem spune"
          sub="Un site cu cifre poate crea impresia că răspunde la orice. Iată unde se opresc datele astea."
        >
          <dl className="limitari">
            {LIMITARI.map((l) => (
              <div key={l.titlu} className="limitari__rand">
                <dt>{l.titlu}</dt>
                <dd>{l.text}</dd>
              </div>
            ))}
          </dl>
        </Sectiune>

        <Sectiune
          id="descarcare"
          titlu="Descarcă datele"
          sub="Tot ce este afișat pe site poate fi descărcat și reverificat. Dacă găsiți o greșeală, ea se vede în fișier, nu doar pe ecran."
        >
          <div className="grila grila--3">
            <article className="card-info card-info--compact">
              <span className="insigna insigna--pozitiv insigna--patrat">CSV</span>
              <h3 className="card-info__titlu">{numeCsv}</h3>
              <p className="card-info__text card-info__text--slab">
                {acord(date.licee.length, 'liceu', 'licee')} × {acord(date.sesiuni.length, 'sesiune', 'sesiuni')} ·{' '}
                {marime(csv.size)}
              </p>
              <button type="button" className="buton buton--secundar buton--mic" onClick={descarcaCsv}>
                Descarcă
              </button>
            </article>

            <article className="card-info card-info--compact">
              <span className="insigna insigna--brand insigna--patrat">JSON</span>
              <h3 className="card-info__titlu">licee{sufix}.json</h3>
              <p className="card-info__text card-info__text--slab">
                Setul complet folosit de site, cu identificatorii stabili și mediile pe discipline
              </p>
              <a
                className="buton buton--secundar buton--mic"
                href={`${import.meta.env.BASE_URL}data/licee.json`}
                download={`licee${sufix}.json`}
              >
                Descarcă
              </a>
            </article>

            {/* Every published version writes aliasuri.json next to licee.json; the demo build has none. */}
            {date.provenienta === 'ance' ? (
              <article className="card-info card-info--compact">
                <span className="insigna insigna--brand insigna--patrat">JSON</span>
                <h3 className="card-info__titlu">aliasuri.json</h3>
                <p className="card-info__text card-info__text--slab">
                  Toate denumirile brute din rapoartele ANCE și instituția căreia îi aparțin
                </p>
                <a
                  className="buton buton--secundar buton--mic"
                  href={`${import.meta.env.BASE_URL}data/aliasuri.json`}
                  download="aliasuri.json"
                >
                  Descarcă
                </a>
              </article>
            ) : (
              <article className="card-info card-info--compact card-info--inactiv">
                <span className="insigna insigna--neutru insigna--patrat">JSON</span>
                <h3 className="card-info__titlu">aliasuri.json</h3>
                <p className="card-info__text card-info__text--slab">
                  Toate denumirile brute și instituția căreia îi aparțin. Se publică odată cu primul registru construit
                  din rapoartele ANCE.
                </p>
                <button type="button" className="buton buton--secundar buton--mic" disabled>
                  În pregătire
                </button>
              </article>
            )}
          </div>

          <p className="metodologie__licenta">
            Datele prelucrate sunt publicate sub aceeași licență ca sursele lor și pot fi reutilizate cu menționarea
            sursei: Agenția Națională pentru Curriculum și Evaluare. Prelucrarea și potrivirea instituțiilor aparțin
            acestui proiect și sunt open source.
          </p>
        </Sectiune>
      </div>
    </>
  )
}

function Sectiune({ id, titlu, sub, children }: { id: string; titlu: string; sub: string; children: ReactNode }) {
  return (
    <section className="metodologie__sectiune apare" aria-labelledby={`titlu-${id}`} id={id}>
      <div className="sectiune__antet sectiune__antet--coloana">
        <h2 id={`titlu-${id}`} className="sectiune__titlu">
          {titlu}
        </h2>
        <p className="sectiune__sub">{sub}</p>
      </div>
      {children}
    </section>
  )
}
