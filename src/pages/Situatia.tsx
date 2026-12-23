import { useMemo, useState, type ReactNode } from 'react'
import { BareOrizontale, GraficColoane } from '../components/Grafice'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { medie, numar, procent } from '../lib/format'
import { Legatura } from '../lib/router'
import { acord, agregaSesiuni, evolutieNationala, mediiPeDiscipline, raioane, ultimulAn } from '../lib/statistici'
import type { Dataset } from '../lib/types'

const RAIOANE_VIZIBILE = 8
const INTERVALE = [5, 6, 7, 8, 9]

export default function Situatia() {
  useTitlu('Situația națională')
  return <CuDate>{(date) => <Continut date={date} />}</CuDate>
}

function semn(d: number, zecimale: number): string {
  const r = Number(d.toFixed(zecimale))
  const text = Math.abs(r).toFixed(zecimale).replace('.', ',')
  return `${r > 0 ? '↑ +' : r < 0 ? '↓ −' : '→ '}${text}`
}

function Continut({ date }: { date: Dataset }) {
  const an = ultimulAn(date)
  const [toate, setToate] = useState(false)

  const evolutie = useMemo(() => evolutieNationala(date), [date])
  const curent = evolutie.at(-1)
  const anterior = evolutie.at(-2)

  const discipline = useMemo(() => [...mediiPeDiscipline(date, an)].sort((a, b) => b[1] - a[1]), [date, an])

  const distributie = useMemo(() => {
    const medii = date.licee.flatMap((l) =>
      // Binned as printed: a school shown at 7,00 (6.996) belongs in 7–8, not 6–7.
      l.sesiuni.flatMap((s) => (s.an === an && s.mediaExamen !== null ? [Math.round(s.mediaExamen * 100) / 100] : [])),
    )
    const intervale = INTERVALE.map((de) => ({
      cheie: de,
      eticheta: `${de}–${de + 1}`,
      numar: medii.filter((m) => m >= de && (de === 9 ? m <= 10 : m < de + 1)).length,
    }))
    // The columns should add up to every school with an average, so one below 5 gets its own.
    const sub = medii.filter((m) => m < INTERVALE[0]).length
    return sub ? [{ cheie: 0, eticheta: `sub ${INTERVALE[0]}`, numar: sub }, ...intervale] : intervale
  }, [date, an])

  const peRaioane = useMemo(
    () =>
      raioane(date)
        .map((r) => ({
          nume: r.nume,
          ...agregaSesiuni(
            r.licee.flatMap((l) => l.sesiuni.filter((s) => s.an === an)),
            an,
          ),
        }))
        // A raion whose schools all lack this session would show a row of zeros that reads as a result.
        .filter((r) => r.licee > 0)
        .sort((a, b) => b.mediaExamen - a.mediaExamen || a.nume.localeCompare(b.nume, 'ro')),
    [date, an],
  )

  if (!curent) return null

  const promovari = evolutie.map((e) => e.rataPromovare)
  const bazaPromovare = Math.max(0, Math.floor(Math.min(...promovari) / 5) * 5 - 5)
  const raioaneAfisate = toate ? peRaioane : peRaioane.slice(0, RAIOANE_VIZIBILE)

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Situația națională' }]}
        titlu="Situația națională"
        sub={`Rezultatele la bacalaureat în Republica Moldova — sesiunea ${an}${anterior ? ', comparate cu sesiunile anterioare' : ''}.`}
      />

      <div className="continut national">
        <div className="grila grila--kpi">
          <Indicator
            valoare={procent(curent.rataPromovare)}
            eticheta="rata de promovare"
            nota={anterior && `${semn(curent.rataPromovare - anterior.rataPromovare, 1)} p.p. față de ${anterior.an}`}
          />
          <Indicator
            valoare={medie(curent.mediaExamen)}
            eticheta="media națională"
            nota={anterior && `${semn(curent.mediaExamen - anterior.mediaExamen, 2)} față de ${anterior.an}`}
          />
          <Indicator valoare={numar(curent.candidati)} eticheta="candidați" nota={`din ${acord(curent.licee, 'liceu', 'licee')}`} />
          <Indicator
            valoare={numar(curent.promovati)}
            eticheta="candidați promovați"
            nota={`${numar(curent.candidati - curent.promovati)} respinși`}
          />
        </div>

        <section className="panou panou--larg apare" aria-labelledby="titlu-promovare">
          <h2 id="titlu-promovare" className="panou__titlu">
            Rata de promovare la bacalaureat
          </h2>
          <p className="panou__sub">
            Procent din candidați care au promovat,{' '}
            {evolutie[0].an < an ? `sesiunile ${evolutie[0].an}–${an}` : `sesiunea ${an}`}. {date.provenienta === 'demo' ? 'Date demonstrative.' : 'Sursa: ANCE.'}
          </p>
          <GraficColoane
            eticheta="Rata de promovare pe sesiuni"
            baza={bazaPromovare}
            coloane={evolutie.map((e) => ({
              cheie: e.an,
              eticheta: String(e.an),
              valoare: e.rataPromovare,
              text: procent(e.rataPromovare),
              evidentiata: e.an === an,
            }))}
          />
          <p className="panou__sub panou__nota">
            Scala pornește de la {bazaPromovare}% ca să se vadă diferențele dintre sesiuni. Valorile sunt scrise pe
            fiecare coloană. Sesiunile lipsă nu au rezultate comparabile.
          </p>
        </section>

        <div className="grila grila--2">
          {discipline.length > 0 && (
            <section className="panou panou--larg apare" aria-labelledby="titlu-discipline-nat">
              <h2 id="titlu-discipline-nat" className="panou__titlu">
                Media națională pe discipline
              </h2>
              <p className="panou__sub">Sesiunea {an}, toate profilurile. Scala pornește de la 5, nota de promovare.</p>
              <BareOrizontale min={5} bare={discipline.map(([nume, m]) => ({ eticheta: nume, valoare: m, text: medie(m) }))} />
            </section>
          )}

          <section className="panou panou--larg apare" aria-labelledby="titlu-distributie">
            <h2 id="titlu-distributie" className="panou__titlu">
              Distribuția liceelor după medie
            </h2>
            <p className="panou__sub">
              Câte licee au media BAC {an} în fiecare interval. Rapoartele nu conțin notele fiecărui candidat.
            </p>
            <GraficColoane
              eticheta="Numărul de licee pe intervale de medie"
              coloane={distributie.map((d) => ({
                cheie: d.cheie,
                eticheta: d.eticheta,
                valoare: d.numar,
                text: numar(d.numar),
              }))}
            />
          </section>
        </div>

        <section className="panou panou--tabel apare">
          <table className="tabel-raioane">
            <caption className="sr-only">Rezultate pe raioane și municipii, sesiunea {an}, ordonate după medie</caption>
            <thead>
              <tr>
                <th scope="col">Raion / municipiu</th>
                <th scope="col" className="num">
                  Licee
                </th>
                <th scope="col" className="num">
                  Candidați
                </th>
                <th scope="col" className="num">
                  Promovare
                </th>
                <th scope="col" className="num">
                  Media
                </th>
              </tr>
            </thead>
            <tbody>
              {raioaneAfisate.map((r) => (
                <tr key={r.nume}>
                  <th scope="row">
                    <Legatura className="tabel-raioane__link" la={`/licee?raion=${encodeURIComponent(r.nume)}`}>
                      {r.nume}
                    </Legatura>
                  </th>
                  <td className="num">{numar(r.licee)}</td>
                  <td className="num">{numar(r.candidati)}</td>
                  <td className="num">{procent(r.rataPromovare)}</td>
                  <td className="num">{medie(r.mediaExamen)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          {peRaioane.length > RAIOANE_VIZIBILE && (
            <button
              type="button"
              className="tabel-raioane__toate"
              onClick={() => setToate((t) => !t)}
              aria-expanded={toate}
            >
              {toate ? 'Arată mai puține' : `Arată toate cele ${acord(peRaioane.length, 'raion', 'raioane')}`}
            </button>
          )}
        </section>

        <p className="comparatie__nota">
          Media națională și rata de promovare sunt ponderate cu numărul de candidați al fiecărui liceu.{' '}
          <Legatura className="legatura" la="/metodologie">
            Cum calculăm →
          </Legatura>
        </p>
      </div>
    </>
  )
}

function Indicator({ valoare, eticheta, nota }: { valoare: string; eticheta: string; nota?: ReactNode }) {
  return (
    <div className="kpi">
      <span className="kpi__valoare kpi__valoare--mare">{valoare}</span>
      <span className="kpi__eticheta">{eticheta}</span>
      {nota && <span className="kpi__nota kpi__nota--slab">{nota}</span>}
    </div>
  )
}
