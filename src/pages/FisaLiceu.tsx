import { useMemo, type ReactNode } from 'react'
import ButonCompara from '../components/ButonCompara'
import { BareOrizontale, GraficColoane } from '../components/Grafice'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { useSelectie } from '../lib/comparatie'
import { diferenta, medie, numar, procent } from '../lib/format'
import { Legatura } from '../lib/router'
import { acord, agregatNational, locInClasament, mediiPeDiscipline, ultimulAn } from '../lib/statistici'
import type { Dataset, Liceu, Sesiune } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL, undeEste } from '../lib/types'
import Negasit from './Negasit'

const SESIUNI_GRAFIC = 5
const dataLunga = new Intl.DateTimeFormat('ro-MD', { day: 'numeric', month: 'long', year: 'numeric' })

export default function FisaLiceu({ id }: { id: string }) {
  return <CuDate>{(date) => <Fisa date={date} id={id} />}</CuDate>
}

function Fisa({ date, id }: { date: Dataset; id: string }) {
  const liceu = date.licee.find((l) => l.id === id)
  useTitlu(liceu?.denumire ?? 'Liceu negăsit')
  if (!liceu) return <Negasit />
  return <Continut date={date} liceu={liceu} />
}

// Same tolerance as the backend's position: within a tenth of a point, a school grades like the rest.
const TOLERANTA_POZITIE = 0.1

/**
 * Almost every school's exam average is below its own, so the comparison that tells a parent
 * something is with the national gap, not with zero. Descriptive, never an accusation.
 */
function pozitieNationala(dif: number, nationala: number | null): string {
  if (nationala === null) return ''
  const fata = `față de diferența națională (${diferenta(nationala)})`
  // Rounded to the printed precision: in floating point 0.4 − 0.3 is 0.10000000000000003,
  // which would put a school exactly at the tolerance past it, unlike the backend's Decimal.
  const abatere = Math.round((dif - nationala) * 100) / 100
  if (abatere < -TOLERANTA_POZITIE) return `Școala notează mai indulgent decât media liceelor, ${fata}.`
  if (abatere > TOLERANTA_POZITIE) return `Școala notează mai sever decât media liceelor, ${fata}.`
  return `Școala notează apropiat de media liceelor, ${fata}.`
}

function enumerare(parti: string[]): string {
  return parti.length > 1 ? `${parti.slice(0, -1).join(', ')} și ${parti.at(-1)}` : (parti[0] ?? '')
}

function Continut({ date, liceu }: { date: Dataset; liceu: Liceu }) {
  const selectie = useSelectie()
  const an = ultimulAn(date)
  const sesiuni = [...liceu.sesiuni].sort((a, b) => a.an - b.an)
  const curenta = sesiuni.find((s) => s.an === an)
  const anterioara = sesiuni.filter((s) => s.an < an).at(-1)
  const loc = useMemo(() => locInClasament(date, liceu.id, an), [date, liceu.id, an])
  const nationale = useMemo(() => mediiPeDiscipline(date, an), [date, an])
  const nationala = useMemo(() => agregatNational(date, an).diferenta, [date, an])

  const profil = liceu.profiluri.map((p) => ETICHETE_PROFIL[p])
  const limba = liceu.limbi.map((x) => ETICHETE_LIMBA[x]).join(', ')
  const unde = undeEste(liceu)
  const scurt = liceu.denumire.replace(/^Liceul (Teoretic|Republican)\s*/i, '').replace(/[„”"]/g, '') || liceu.denumire

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Licee', la: '/licee' }, { eticheta: scurt }]}
        titlu={liceu.denumire}
        sub={profil.length ? `${unde} · profil ${enumerare(profil).toLowerCase()}` : unde}
      />

      <div className="continut fisa">
        <div className="fisa__principal">
          {curenta ? (
            <div className="grila grila--kpi">
              <Kpi
                valoare={medie(curenta.mediaExamen)}
                eticheta={`Media BAC ${an}`}
                nota={
                  curenta.mediaExamen === null
                    ? 'niciun candidat n-a promovat; ANCE nu publică o medie'
                    : anterioara?.mediaExamen != null && (
                        <Delta d={curenta.mediaExamen - anterioara.mediaExamen} fata={anterioara.an} />
                      )
                }
              />
              <Kpi
                valoare={procent(curenta.rataPromovare, 0)}
                eticheta="Rata de promovare"
                nota={`${numar(curenta.promovati)} din ${acord(curenta.candidati, 'candidat', 'candidați')}`}
              />
              {curenta.note910 !== undefined && (
                <Kpi
                  valoare={procent(curenta.note910, 0)}
                  eticheta="Note de 9 și 10"
                  nota={
                    anterioara?.note910 !== undefined && (
                      <Delta d={curenta.note910 - anterioara.note910} fata={anterioara.an} unitate="p.p." zecimale={0} />
                    )
                  }
                />
              )}
              {loc && (
                <Kpi valoare={`#${loc.loc}`} eticheta="Clasament național" nota={`din ${acord(loc.din, 'liceu', 'licee')}`} slab />
              )}
            </div>
          ) : (
            <p className="gol">Instituția nu are rezultate în sesiunea {an}.</p>
          )}

          <Evolutie sesiuni={sesiuni.slice(-SESIUNI_GRAFIC)} an={an} demo={date.provenienta === 'demo'} />

          {curenta?.discipline?.length ? <Discipline sesiune={curenta} nationale={nationale} /> : null}

          {curenta && curenta.diferenta !== null && (
            <section className="panou apare" aria-labelledby="titlu-diferenta">
              <h2 id="titlu-diferenta" className="panou__titlu">
                Notele școlii față de examen
              </h2>
              <p className="panou__text">
                La examen, absolvenții au obținut în medie <strong>{diferenta(curenta.diferenta)}</strong> puncte
                față de media din anii de liceu ({medie(curenta.mediaLiceu)}).{' '}
                {pozitieNationala(curenta.diferenta, nationala)}{' '}
                Diferența poate reflecta și emoția examenului sau profilul clasei.
              </p>
            </section>
          )}
        </div>

        <aside className="fisa__lateral" aria-label="Despre instituție">
          <ButonCompara liceu={liceu} mare />
          {selectie.includes(liceu.id) && selectie.length > 1 && (
            <Legatura className="legatura fisa__spre-comparatie" la="/comparatie">
              Vezi comparația ({selectie.length}) →
            </Legatura>
          )}

          <section className="panou panou--mic">
            <h2 className="panou__subtitlu">Despre instituție</h2>
            <dl className="campuri">
              <Camp eticheta="Localitate" valoare={liceu.localitate} />
              <Camp eticheta="Raion / municipiu" valoare={liceu.raion} />
              <Camp eticheta="Profil" valoare={profil.join(', ')} />
              <Camp eticheta="Limba de instruire" valoare={limba} />
              {curenta && <Camp eticheta={`Candidați la BAC ${an}`} valoare={numar(curenta.candidati)} />}
            </dl>
          </section>

          <p className="fisa__sursa">
            Datele provin din rapoartele publice MEC și ANCE.
            {date.provenienta === 'demo' && ' Valorile afișate acum sunt demonstrative.'} Set generat la{' '}
            {dataLunga.format(new Date(date.generatLa))}.{' '}
            <Legatura className="legatura" la="/metodologie">
              Metodologie
            </Legatura>
          </p>
        </aside>
      </div>
    </>
  )
}

function Kpi({ valoare, eticheta, nota, slab = false }: { valoare: string; eticheta: string; nota?: ReactNode; slab?: boolean }) {
  return (
    <div className="kpi">
      <span className="kpi__valoare">{valoare}</span>
      <span className="kpi__eticheta">{eticheta}</span>
      {nota && <span className={`kpi__nota${slab ? ' kpi__nota--slab' : ''}`}>{nota}</span>}
    </div>
  )
}

function Delta({ d, fata, unitate, zecimale = 2 }: { d: number; fata: number; unitate?: string; zecimale?: number }) {
  const r = Number(d.toFixed(zecimale))
  const sageata = r > 0 ? '↑' : r < 0 ? '↓' : '→'
  // Any precision gets the decimal comma; Math.abs(r) alone would print 2.5 with a dot.
  const text = zecimale === 2 ? diferenta(r) : `${r > 0 ? '+' : r < 0 ? '−' : ''}${Math.abs(r).toFixed(zecimale).replace('.', ',')}`
  return (
    <>
      <span aria-hidden="true">{sageata} </span>
      {text}
      {unitate && ` ${unitate}`} față de {fata}
    </>
  )
}

function Camp({ eticheta, valoare }: { eticheta: string; valoare: string }) {
  return (
    <div className="camp-info">
      <dt className="camp-info__eticheta">{eticheta}</dt>
      <dd className="camp-info__valoare">{valoare || '—'}</dd>
    </div>
  )
}

function Evolutie({ sesiuni: toate, an, demo }: { sesiuni: Sesiune[]; an: number; demo: boolean }) {
  // Sessions where nobody passed have no exam average to draw.
  const sesiuni = toate.filter((s): s is Sesiune & { mediaExamen: number } => s.mediaExamen !== null)
  if (sesiuni.length < 2) return null
  const valori = sesiuni.map((s) => s.mediaExamen)
  const min = Math.min(...valori)
  const max = Math.max(...valori)
  // Axis starts below the lowest value so small changes stay readable; the caption says so.
  const baza = Math.max(0, min - Math.max(0.3, (max - min) * 0.6))

  return (
    <section className="panou apare" aria-labelledby="titlu-evolutie">
      <h2 id="titlu-evolutie" className="panou__titlu">
        Evoluția mediei la bacalaureat
      </h2>
      <p className="panou__sub">
        Media pe instituție, sesiunile {sesiuni[0].an}–{sesiuni.at(-1)?.an}. Axa nu pornește de la zero. {demo ? 'Date demonstrative.' : 'Sursa: ANCE.'}
      </p>
      <GraficColoane
        eticheta="Media pe sesiuni"
        baza={baza}
        coloane={sesiuni.map((s) => ({
          cheie: s.an,
          eticheta: String(s.an),
          valoare: s.mediaExamen,
          text: medie(s.mediaExamen),
          evidentiata: s.an === an,
        }))}
      />
    </section>
  )
}

function Discipline({ sesiune, nationale }: { sesiune: Sesiune; nationale: Map<string, number> }) {
  return (
    <section className="panou apare" aria-labelledby="titlu-discipline">
      <h2 id="titlu-discipline" className="panou__titlu">
        Media pe discipline, {sesiune.an}
      </h2>
      <p className="panou__sub">
        Comparat cu media națională pe disciplină, marcată cu o linie verticală{' '}
        <span className="discipline__legenda" aria-hidden="true" />.
      </p>
      <BareOrizontale
        bare={(sesiune.discipline ?? []).map((d) => {
          const nat = nationale.get(d.disciplina)
          return {
            eticheta: d.disciplina,
            valoare: d.medie,
            text: medie(d.medie),
            referinta: nat,
            textReferinta: nat === undefined ? undefined : `media națională ${medie(nat)}`,
          }
        })}
      />
    </section>
  )
}
