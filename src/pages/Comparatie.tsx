import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { MAX_COMPARATIE, comuta, elimina, inlocuieste, useSelectie } from '../lib/comparatie'
import { cheieCautare, diferenta, medie, numar, procent } from '../lib/format'
import { Legatura, scrieParametri, useRuta } from '../lib/router'
import { acord, ultimulAn } from '../lib/statistici'
import type { Dataset, Liceu, Sesiune } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL, undeEste } from '../lib/types'

const ANI_EVOLUTIE = 4

export default function Comparatie() {
  useTitlu('Comparație')
  return <CuDate>{(date) => <Continut date={date} />}</CuDate>
}

function Continut({ date }: { date: Dataset }) {
  const { cautare } = useRuta()
  const selectie = useSelectie()
  const an = ultimulAn(date)
  // The earliest session within the window that the data actually has: a missing year
  // (no comparable report) would otherwise leave the whole row at "—".
  const anStart = Math.min(...date.sesiuni.filter((a) => a >= an - ANI_EVOLUTIE))

  const dupaId = useMemo(() => new Map(date.licee.map((l) => [l.id, l])), [date.licee])

  // A shared link wins over whatever this browser had selected before. An old link can carry
  // ids that no longer exist; those are dropped (the saved selection is pruned on load).
  const dinUrl = useRef(cautare.get('licee'))
  useEffect(() => {
    if (dinUrl.current) inlocuieste(dinUrl.current.split(',').filter((id) => dupaId.has(id)))
  }, [dupaId])

  useEffect(() => {
    const p = new URLSearchParams()
    if (selectie.length) p.set('licee', selectie.join(','))
    scrieParametri(p)
  }, [selectie])

  const licee = selectie.map((id) => dupaId.get(id)).filter((l): l is Liceu => Boolean(l))
  const libere = MAX_COMPARATIE - licee.length

  const din = (l: Liceu, a: number) => l.sesiuni.find((s) => s.an === a)
  const curente = licee.map((l) => din(l, an))

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Comparație' }]}
        titlu="Comparație"
        sub={
          licee.length
            ? `${acord(licee.length, 'instituție selectată', 'instituții selectate')} · sesiunea ${an}`
            : `Alege până la ${MAX_COMPARATIE} licee și vezi-le alăturat`
        }
      />

      <div className="continut comparatie">
        {licee.length === 0 ? (
          <div className="gol">
            <p>Nu ai ales încă niciun liceu. Caută mai jos sau apasă „Compară” în lista de licee.</p>
            <Adauga date={date} exclus={selectie} />
            <Legatura className="legatura" la="/licee">
              Deschide lista de licee →
            </Legatura>
          </div>
        ) : (
          <div className="comparatie__derulare">
            <table className="comparatie__tabel">
              <caption className="sr-only">Comparație între licee, sesiunea {an}</caption>
              <thead>
                <tr>
                  <td />
                  {licee.map((l, i) => (
                    <th key={l.id} scope="col">
                      <div className={`comparatie__card${i === 0 ? ' comparatie__card--principal' : ''}`}>
                        <Legatura className="comparatie__nume" la={`/liceu/${encodeURIComponent(l.id)}`}>
                          {l.denumire}
                        </Legatura>
                        <span className="comparatie__loc">
                          {undeEste(l)}
                        </span>
                        <button type="button" className="comparatie__elimina" onClick={() => elimina(l.id)}>
                          Elimină<span className="sr-only"> {l.denumire}</span>
                        </button>
                      </div>
                    </th>
                  ))}
                  {Array.from({ length: libere }, (_, i) => (
                    <td key={`liber-${i}`}>{i === 0 && <Adauga date={date} exclus={selectie} compact />}</td>
                  ))}
                </tr>
              </thead>
              <tbody>
                <Rand
                  eticheta={`Media BAC ${an}`}
                  valori={curente.map((s) => s?.mediaExamen ?? undefined)}
                  format={medie}
                  evidentiaza
                  mare
                  libere={libere}
                />
                <Rand
                  eticheta="Rata de promovare"
                  valori={curente.map((s) => s?.rataPromovare)}
                  format={(v) => procent(v, 0)}
                  evidentiaza
                  libere={libere}
                />
                <Rand
                  eticheta={`Absolvenți ${an}`}
                  valori={curente.map((s) => s?.candidati)}
                  format={numar}
                  evidentiaza
                  insigna="cel mai mare"
                  libere={libere}
                />
                {curente.some((s) => s?.note910 !== undefined) && (
                  <Rand
                    eticheta="Note de 9 și 10"
                    valori={curente.map((s) => s?.note910)}
                    format={(v) => procent(v, 0)}
                    evidentiaza
                    libere={libere}
                  />
                )}
                <Rand
                  eticheta="Diferența dintre note"
                  valori={curente.map((s) => s?.diferenta ?? undefined)}
                  format={diferenta}
                  libere={libere}
                />
                <RandText
                  eticheta="Profil"
                  valori={licee.map((l) => l.profiluri.map((p) => ETICHETE_PROFIL[p]).join(', '))}
                  libere={libere}
                />
                <RandText
                  eticheta="Limba de instruire"
                  valori={licee.map((l) => l.limbi.map((x) => ETICHETE_LIMBA[x]).join(', '))}
                  libere={libere}
                />
                {/* With a single session there is no change to show, only "2025 → 2025". */}
                {anStart < an && (
                  <tr>
                    <th scope="row">
                      Evoluție {anStart} → {an}
                    </th>
                    {licee.map((l) => (
                      <td key={l.id}>
                        <Evolutie de={din(l, anStart)} la={din(l, an)} />
                      </td>
                    ))}
                    <Libere n={libere} />
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        )}

        <p className="comparatie__nota">
          „Cel mai bun” marchează doar valoarea cea mai mare de pe rând. Media nu măsoară singură
          calitatea predării — citește-o împreună cu numărul de absolvenți.{' '}
          <Legatura className="legatura" la="/metodologie">
            Limitările datelor →
          </Legatura>
        </p>
      </div>
    </>
  )
}

function Libere({ n }: { n: number }) {
  return (
    <>
      {Array.from({ length: n }, (_, i) => (
        <td key={i} aria-hidden="true" />
      ))}
    </>
  )
}

function Rand({
  eticheta,
  valori,
  format,
  evidentiaza = false,
  insigna = 'cel mai bun',
  mare = false,
  libere,
}: {
  eticheta: string
  valori: (number | undefined)[]
  format: (v: number) => string
  evidentiaza?: boolean
  insigna?: string
  mare?: boolean
  libere: number
}) {
  const definite = valori.filter((v): v is number => v !== undefined)
  const maxim = evidentiaza && definite.length > 1 ? Math.max(...definite) : undefined
  // Ties are judged on what is shown: 7.354 and 7.351 both read "7,35", so neither is "the best".
  const afisat = maxim === undefined ? undefined : format(maxim)
  const unic = afisat !== undefined && definite.filter((v) => format(v) === afisat).length === 1

  return (
    <tr>
      <th scope="row">{eticheta}</th>
      {valori.map((v, i) => (
        <td key={i}>
          <span className="comparatie__valoare">
            <span className={mare ? 'comparatie__cifra comparatie__cifra--mare' : 'comparatie__cifra'}>
              {v === undefined ? '—' : format(v)}
            </span>
            {unic && v === maxim && <span className="insigna insigna--pozitiv">{insigna}</span>}
          </span>
        </td>
      ))}
      <Libere n={libere} />
    </tr>
  )
}

function RandText({ eticheta, valori, libere }: { eticheta: string; valori: string[]; libere: number }) {
  return (
    <tr>
      <th scope="row">{eticheta}</th>
      {valori.map((v, i) => (
        <td key={i}>
          <span className="comparatie__cifra">{v || '—'}</span>
        </td>
      ))}
      <Libere n={libere} />
    </tr>
  )
}

function Evolutie({ de, la }: { de?: Sesiune; la?: Sesiune }) {
  if (de?.mediaExamen == null || la?.mediaExamen == null) return <span className="comparatie__cifra">—</span>
  const d = Math.round((la.mediaExamen - de.mediaExamen) * 100) / 100
  const ton = d > 0 ? 'pozitiv' : d < 0 ? 'negativ' : 'neutru'
  return (
    <span className={`insigna insigna--mare insigna--${ton}`}>
      {diferenta(d)}
      <span className="sr-only"> puncte față de {de.an}</span>
    </span>
  )
}

function Adauga({ date, exclus, compact = false }: { date: Dataset; exclus: string[]; compact?: boolean }) {
  const [q, setQ] = useState('')
  const [deschis, setDeschis] = useState(false)
  const [activ, setActiv] = useState(-1)
  const id = compact ? 'adauga-compact' : 'adauga'

  const rezultate = useMemo(() => {
    const cheie = cheieCautare(q)
    if (!cheie) return []
    return date.licee
      .filter((l) => !exclus.includes(l.id))
      .filter((l) => cheieCautare(`${l.denumire} ${l.localitate} ${l.raion}`).includes(cheie))
      .slice(0, 6)
  }, [q, date.licee, exclus])

  const vizibil = deschis && Boolean(q.trim())
  const areLista = vizibil && rezultate.length > 0
  const optiune = areLista ? rezultate[activ] : undefined

  function alege(l: Liceu) {
    comuta(l.id)
    setQ('')
    setActiv(-1)
  }

  // Combobox pattern: focus stays in the input, the arrows move the highlighted option.
  function laTasta(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown' && rezultate.length) {
      e.preventDefault()
      setDeschis(true)
      setActiv((a) => Math.min(a + 1, rezultate.length - 1))
    } else if (e.key === 'ArrowUp' && rezultate.length) {
      // Like ArrowDown, it reopens a list closed with Escape; from nothing selected it starts at the last.
      e.preventDefault()
      setDeschis(true)
      setActiv((a) => (a < 0 ? rezultate.length - 1 : Math.max(a - 1, 0)))
    } else if (e.key === 'Enter' && optiune) {
      e.preventDefault()
      alege(optiune)
    } else if (e.key === 'Escape' && vizibil) {
      // First Escape closes the list; only a second one lets the search field clear its text.
      e.preventDefault()
      setDeschis(false)
      setActiv(-1)
    }
  }

  let lista: ReactNode = null
  if (vizibil) {
    lista = rezultate.length ? (
      <ul id={`${id}-lista`} className="adauga__lista" role="listbox" aria-label="Licee găsite">
        {rezultate.map((l, i) => (
          <li key={l.id} role="none">
            <button
              type="button"
              role="option"
              id={`${id}-${l.id}`}
              aria-selected={i === activ}
              tabIndex={-1}
              className="adauga__optiune"
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => alege(l)}
            >
              <span>{l.denumire}</span>
              {/* Two schools with one name in one raion differ only by locality. */}
              <span className="adauga__loc">{undeEste(l)}</span>
            </button>
          </li>
        ))}
      </ul>
    ) : (
      <p className="adauga__lista adauga__gol" role="status">
        Niciun rezultat pentru „{q.trim()}”
      </p>
    )
  }

  return (
    <div className={`adauga${compact ? ' adauga--compact' : ''}`}>
      <label className="adauga__eticheta" htmlFor={`${id}-camp`}>
        + Adaugă un liceu
      </label>
      <input
        id={`${id}-camp`}
        className="camp"
        type="search"
        role="combobox"
        value={q}
        placeholder="caută după denumire"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={areLista}
        aria-controls={areLista ? `${id}-lista` : undefined}
        aria-activedescendant={optiune ? `${id}-${optiune.id}` : undefined}
        onFocus={() => setDeschis(true)}
        onBlur={() => {
          setDeschis(false)
          setActiv(-1)
        }}
        onKeyDown={laTasta}
        onChange={(e) => {
          setQ(e.target.value)
          setDeschis(true)
          setActiv(-1)
        }}
      />
      {lista}
    </div>
  )
}
