import { useMemo, useState, type FormEvent } from 'react'
import { CuDate, useTitlu } from '../components/Pagina'
import { diferenta, medie, numar, procent } from '../lib/format'
import { Legatura, href, useRuta } from '../lib/router'
import { acord, agregatNational, clasament, raioane, ultimulAn } from '../lib/statistici'
import type { Dataset, Liceu, Sesiune } from '../lib/types'
import { undeEste } from '../lib/types'

const RAIOANE_PE_GRILA = 12
const SCURTATURI = 5

export default function Acasa() {
  useTitlu(null)
  return <CuDate>{(date) => <Continut date={date} />}</CuDate>
}

function Continut({ date }: { date: Dataset }) {
  const an = ultimulAn(date)
  const grupe = useMemo(() => raioane(date), [date])
  const top = useMemo(() => clasament(date.licee, an).slice(0, 3), [date, an])
  const national = useMemo(() => agregatNational(date, an), [date, an])
  const primul = Math.min(...date.sesiuni)

  return (
    <>
      <Erou
        demo={date.provenienta === 'demo'}
        raioane={[...grupe].map((g) => g.nume).sort((a, b) => a.localeCompare(b, 'ro'))}
        scurtaturi={grupe.slice(0, SCURTATURI).map((g) => g.nume)}
      />

      <section className="continut sectiune apare" aria-labelledby="titlu-raioane">
        <div className="sectiune__antet">
          <h2 id="titlu-raioane" className="sectiune__titlu">
            Alege după raion
          </h2>
          <Legatura className="legatura" la="/licee">
            Toate cele {acord(grupe.length, 'raion', 'raioane')} →
          </Legatura>
        </div>
        <ul className="grila grila--4">
          {grupe.slice(0, RAIOANE_PE_GRILA).map((g) => (
            <li key={g.nume}>
              <Legatura className="card-raion" la={`/licee?raion=${encodeURIComponent(g.nume)}`}>
                <span className="card-raion__text">
                  <span className="card-raion__nume">{g.nume}</span>
                  <span className="card-raion__nr">{acord(g.licee.length, 'liceu', 'licee')}</span>
                </span>
                <span className="card-raion__sageata" aria-hidden="true">
                  →
                </span>
              </Legatura>
            </li>
          ))}
        </ul>
      </section>

      <section className="continut sectiune apare" aria-labelledby="titlu-top">
        <div className="sectiune__antet">
          <h2 id="titlu-top" className="sectiune__titlu">
            Cele mai bune rezultate în {an}
          </h2>
          <Legatura className="legatura" la="/licee">
            Vezi clasamentul complet →
          </Legatura>
        </div>
        <ol className="grila grila--3">
          {top.map(({ liceu, sesiune }) => (
            <li key={liceu.id}>
              <CardLiceu liceu={liceu} s={sesiune} />
            </li>
          ))}
        </ol>
      </section>

      <section className="continut sectiune apare" aria-labelledby="titlu-cifre">
        <div className="sectiune__antet sectiune__antet--coloana">
          <h2 id="titlu-cifre" className="sectiune__titlu">
            Ce înseamnă cifrele
          </h2>
          <p className="sectiune__sub">
            Trei indicatori care spun lucruri diferite. Împreună dau o imagine mai onestă decât un
            singur clasament.
          </p>
        </div>
        <div className="grila grila--3">
          <Explicatie valoare={medie(national.mediaExamen)} ton="brand" eticheta="Media BAC">
            Media notelor obținute la examenul de bacalaureat. Arată nivelul general al absolvenților,
            dar poate fi influențată de câți elevi au fost admiși la examen.
          </Explicatie>
          <Explicatie valoare={procent(national.rataPromovare)} ton="pozitiv" eticheta="Rata de promovare">
            Câți dintre candidați au promovat. O medie mare împreună cu o promovare mică poate însemna
            că la examen au fost trimiși doar elevii buni.
          </Explicatie>
          <Explicatie valoare={diferenta(national.diferenta)} ton="neutru" eticheta="Diferența dintre note">
            Diferența dintre nota de la examen și media din anii de liceu. Arată cât de aproape sunt
            notele din catalog de un examen extern — cu cât e mai mică, cu atât notele școlii sunt mai
            apropiate de realitate.
          </Explicatie>
        </div>
        <p className="sectiune__nota">
          Valorile de mai sus sunt cele naționale pentru sesiunea {an}.{' '}
          <Legatura className="legatura" la="/metodologie">
            Cum le calculăm →
          </Legatura>
        </p>
      </section>

      <section className="banda-nationala apare" aria-labelledby="titlu-national">
        <div className="continut banda-nationala__interior">
          <div>
            <h2 id="titlu-national" className="banda-nationala__titlu">
              Situația națională
            </h2>
            <p className="banda-nationala__sub">sesiunea {an}</p>
          </div>
          <dl className="banda-nationala__cifre">
            <Cifra valoare={numar(national.licee)} eticheta="licee" />
            <Cifra valoare={procent(national.rataPromovare)} eticheta="rată de promovare" />
            <Cifra valoare={medie(national.mediaExamen)} eticheta="media națională" />
            <Cifra valoare={`${primul}–${an}`} eticheta="sesiuni comparabile" />
          </dl>
          <Legatura className="legatura" la="/national">
            Vezi tabloul complet →
          </Legatura>
        </div>
      </section>
    </>
  )
}

function Erou({ demo, raioane, scurtaturi }: { demo: boolean; raioane: string[]; scurtaturi: string[] }) {
  const { navigheaza } = useRuta()
  const [raion, setRaion] = useState('')
  const [cautare, setCautare] = useState('')

  function trimite(e: FormEvent) {
    e.preventDefault()
    const p = new URLSearchParams()
    if (raion) p.set('raion', raion)
    if (cautare.trim()) p.set('q', cautare.trim())
    const qs = p.toString()
    navigheaza(href(`/licee${qs ? `?${qs}` : ''}`))
  }

  return (
    <section className="erou" aria-labelledby="titlu-erou">
      <div className="continut erou__interior">
        <h1 id="titlu-erou" className="erou__titlu">
          Ce liceu alegi pentru copilul tău?
        </h1>
        <p className="erou__sub">
          {/* With demo data the hero must not call the figures real; the banner says why. */}
          {demo
            ? 'Compară rezultatele la bacalaureat ale liceelor din Republica Moldova.'
            : 'Compară rezultatele reale la bacalaureat ale liceelor din Republica Moldova.'}
          <br />
          {demo ? 'Acum vezi date demonstrative. Gratuit, fără cont.' : 'Date oficiale MEC și ANCE. Gratuit, fără cont.'}
        </p>

        <form className="cautare" role="search" onSubmit={trimite}>
          <label className="cautare__camp cautare__camp--raion">
            <span className="cautare__eticheta">Unde</span>
            <select className="cautare__control" value={raion} onChange={(e) => setRaion(e.target.value)}>
              <option value="">Toate raioanele</option>
              {raioane.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </label>
          <span className="cautare__separator" aria-hidden="true" />
          <label className="cautare__camp">
            <span className="cautare__eticheta">Ce cauți</span>
            <input
              className="cautare__control"
              type="search"
              value={cautare}
              placeholder="denumirea liceului sau localitatea…"
              onChange={(e) => setCautare(e.target.value)}
            />
          </label>
          <button type="submit" className="buton buton--primar buton--mare">
            Caută licee
          </button>
        </form>

        <div className="erou__scurtaturi">
          <span>Populare:</span>
          {scurtaturi.map((r) => (
            <Legatura key={r} className="pastila" la={`/licee?raion=${encodeURIComponent(r)}`}>
              {r}
            </Legatura>
          ))}
        </div>
      </div>
    </section>
  )
}

function CardLiceu({ liceu, s }: { liceu: Liceu; s: Sesiune }) {
  const loc = undeEste(liceu, ' · ')

  return (
    <Legatura className="card-liceu" la={`/liceu/${encodeURIComponent(liceu.id)}`}>
      <span className="card-liceu__nume">{liceu.denumire}</span>
      <span className="card-liceu__loc">{loc}</span>
      <span className="card-liceu__medie">
        <span className="card-liceu__valoare">{medie(s.mediaExamen)}</span>
        <span className="card-liceu__unitate">media BAC</span>
      </span>
      <span className="card-liceu__etichete">
        <span className="eticheta">Promovare {procent(s.rataPromovare, 0)}</span>
        <span className="eticheta">{acord(s.candidati, 'absolvent', 'absolvenți')}</span>
      </span>
    </Legatura>
  )
}

function Explicatie({
  valoare,
  eticheta,
  ton,
  children,
}: {
  valoare: string
  eticheta: string
  ton: 'brand' | 'pozitiv' | 'neutru'
  children: string
}) {
  return (
    <article className="explicatie">
      <p className="explicatie__cap">
        <span className={`explicatie__valoare explicatie__valoare--${ton}`}>{valoare}</span>
        <span className="explicatie__eticheta">{eticheta}</span>
      </p>
      <p className="explicatie__text">{children}</p>
    </article>
  )
}

function Cifra({ valoare, eticheta }: { valoare: string; eticheta: string }) {
  return (
    <div className="cifra">
      <dt className="cifra__eticheta">{eticheta}</dt>
      <dd className="cifra__valoare">{valoare}</dd>
    </div>
  )
}
