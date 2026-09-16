import { useMemo, type CSSProperties, type ReactNode } from 'react'
import ButonCompara from '../components/ButonCompara'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { useSelectie } from '../lib/comparatie'
import { diferenta, medie, numar, procent } from '../lib/format'
import { Legatura } from '../lib/router'
import { acord, locInClasament, mediiPeDiscipline, ultimulAn } from '../lib/statistici'
import type { Dataset, Liceu, Sesiune } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL } from '../lib/types'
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

  const profil = liceu.profiluri.map((p) => ETICHETE_PROFIL[p])
  const limba = liceu.limbi.map((x) => ETICHETE_LIMBA[x]).join(', ')
  const unde = liceu.localitate === liceu.raion ? liceu.raion : `${liceu.localitate}, ${liceu.raion}`
  const scurt = liceu.denumire.replace(/^Liceul (Teoretic|Republican)\s*/i, '').replace(/[„”"]/g, '') || liceu.denumire

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Licee', la: '/licee' }, { eticheta: scurt }]}
        titlu={liceu.denumire}
        sub={`${unde} · profil ${enumerare(profil).toLowerCase()}`}
      />

      <div className="continut fisa">
        <div className="fisa__principal">
          {curenta ? (
            <div className="grila grila--kpi">
              <Kpi
                valoare={medie(curenta.mediaExamen)}
                eticheta={`Media BAC ${an}`}
                nota={anterioara && <Delta d={curenta.mediaExamen - anterioara.mediaExamen} fata={anterioara.an} />}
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

          <Evolutie sesiuni={sesiuni.slice(-SESIUNI_GRAFIC)} an={an} />

          {curenta?.discipline?.length ? <Discipline sesiune={curenta} nationale={nationale} /> : null}

          {curenta && curenta.diferenta !== null && (
            <section className="panou apare" aria-labelledby="titlu-diferenta">
              <h2 id="titlu-diferenta" className="panou__titlu">
                Notele școlii față de examen
              </h2>
              <p className="panou__text">
                La examen, absolvenții au obținut în medie <strong>{diferenta(curenta.diferenta)}</strong> puncte
                față de media din anii de liceu ({medie(curenta.mediaLiceu)}).{' '}
                {Math.abs(curenta.diferenta) < 0.15
                  ? 'Notele din catalog sunt apropiate de rezultatul unui examen extern.'
                  : curenta.diferenta < 0
                    ? 'Școala a notat mai indulgent decât a arătat examenul.'
                    : 'Școala a notat mai sever decât a arătat examenul.'}{' '}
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
  const text = zecimale === 2 ? diferenta(r) : `${r > 0 ? '+' : r < 0 ? '−' : ''}${Math.abs(r)}`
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
      <dd className="camp-info__valoare">{valoare}</dd>
    </div>
  )
}

function Evolutie({ sesiuni, an }: { sesiuni: Sesiune[]; an: number }) {
  if (sesiuni.length < 2) return null
  const valori = sesiuni.map((s) => s.mediaExamen)
  const min = Math.min(...valori)
  const max = Math.max(...valori)
  // Axis starts below the lowest value so small changes stay readable; the caption says so.
  const baza = Math.max(0, min - Math.max(0.3, (max - min) * 0.6))
  const inaltime = (v: number) => (max === baza ? 1 : (v - baza) / (max - baza))

  return (
    <section className="panou apare" aria-labelledby="titlu-evolutie">
      <h2 id="titlu-evolutie" className="panou__titlu">
        Evoluția mediei la bacalaureat
      </h2>
      <p className="panou__sub">
        Media pe instituție, sesiunile {sesiuni[0].an}–{sesiuni.at(-1)?.an}. Axa nu pornește de la zero. Sursa: ANCE.
      </p>
      <ol className="bare">
        {sesiuni.map((s, i) => (
          <li key={s.an} className="bare__coloana">
            <span className="bare__valoare">
              <span className="sr-only">{s.an}: </span>
              {medie(s.mediaExamen)}
            </span>
            <span
              className={`bare__bara${s.an === an ? ' bare__bara--curenta' : ''}`}
              style={{ '--h': inaltime(s.mediaExamen), '--i': i } as CSSProperties}
            />
            <span className="bare__an" aria-hidden="true">
              {s.an}
            </span>
          </li>
        ))}
      </ol>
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
      <ul className="discipline">
        {sesiune.discipline?.map((d, i) => {
          const nat = nationale.get(d.disciplina)
          return (
            <li key={d.disciplina} className="discipline__rand">
              <span className="discipline__nume">{d.disciplina}</span>
              <span className="discipline__pista" aria-hidden="true">
                <span className="discipline__bara" style={{ '--w': d.medie / 10, '--i': i } as CSSProperties} />
                {nat !== undefined && (
                  <span className="discipline__national" style={{ '--x': nat / 10 } as CSSProperties} />
                )}
              </span>
              <span className="discipline__medie">
                {medie(d.medie)}
                {nat !== undefined && <span className="sr-only">, media națională {medie(nat)}</span>}
              </span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
