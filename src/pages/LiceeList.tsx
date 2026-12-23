import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react'
import ButonCompara from '../components/ButonCompara'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { cheieCautare, medie, numar, procent } from '../lib/format'
import { Legatura, scrieParametri, useRuta } from '../lib/router'
import { acord, ultimulAn } from '../lib/statistici'
import type { Dataset, Liceu, Limba, Profil, Sesiune } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL, ultimaSesiune, undeEste } from '../lib/types'

const PE_PAGINA = 10
const PRAGURI = [0, 7, 8, 9]

const SORTARI = {
  medie: { eticheta: 'Media BAC', compara: numeric((s) => s.mediaExamen) },
  promovare: { eticheta: 'Promovare', compara: numeric((s) => s.rataPromovare) },
  absolventi: { eticheta: 'Absolvenți', compara: numeric((s) => s.candidati) },
  denumire: { eticheta: 'Denumire', compara: dupaNume },
} as const

type Sortare = keyof typeof SORTARI

function numeric(valoare: (s: Sesiune) => number | null) {
  return (a: Liceu, b: Liceu) => {
    const sa = ultimaSesiune(a)
    const sb = ultimaSesiune(b)
    const va = sa ? valoare(sa) : null
    const vb = sb ? valoare(sb) : null
    // Missing values sort last, whichever way the rest goes.
    if (va === null || vb === null) return Number(vb !== null) - Number(va !== null) || dupaNume(a, b)
    return vb - va || dupaNume(a, b)
  }
}

function dupaNume(a: Liceu, b: Liceu): number {
  return a.denumire.localeCompare(b.denumire, 'ro', { numeric: true })
}

function esteSortare(x: string | null): x is Sortare {
  return x !== null && x in SORTARI
}

function lista<T extends string>(brut: string | null, permise: readonly T[]): T[] {
  if (!brut) return []
  // A hand-edited link can repeat a value; each filter counts once and one click clears it.
  return [...new Set(brut.split(','))].filter((x): x is T => (permise as readonly string[]).includes(x))
}

const PROFILURI = Object.keys(ETICHETE_PROFIL) as Profil[]
const LIMBI = Object.keys(ETICHETE_LIMBA) as Limba[]

export default function LiceeList() {
  useTitlu('Licee')
  return <CuDate>{(date) => <Lista date={date} />}</CuDate>
}

function Lista({ date }: { date: Dataset }) {
  const { cautare: initial } = useRuta()
  const [cautare, setCautare] = useState(() => initial.get('q') ?? '')
  // An unknown raion (an old link, a typo) would filter everything out while the select
  // shows "Toate raioanele", so it is dropped.
  const [raion, setRaion] = useState(() => {
    const r = initial.get('raion') ?? ''
    return date.licee.some((l) => l.raion === r) ? r : ''
  })
  const [profiluri, setProfiluri] = useState(() => lista(initial.get('profil'), PROFILURI))
  const [limbi, setLimbi] = useState(() => lista(initial.get('limba'), LIMBI))
  const [prag, setPrag] = useState(() => {
    const p = Number(initial.get('min'))
    return PRAGURI.includes(p) ? p : 0
  })
  const [sortare, setSortare] = useState<Sortare>(() => {
    const s = initial.get('sort')
    return esteSortare(s) ? s : 'medie'
  })
  const [pagina, setPagina] = useState(() => Math.max(1, Math.floor(Number(initial.get('pagina'))) || 1))
  const rezultate = useRef<HTMLElement>(null)

  const raioane = useMemo(
    () => [...new Set(date.licee.map((l) => l.raion))].sort((a, b) => a.localeCompare(b, 'ro')),
    [date.licee],
  )

  const filtrate = useMemo(() => {
    const q = cheieCautare(cautare)
    return date.licee
      .filter((l) => {
        if (raion && l.raion !== raion) return false
        if (profiluri.length && !profiluri.some((p) => l.profiluri.includes(p))) return false
        if (limbi.length && !limbi.some((x) => l.limbi.includes(x))) return false
        // Compared as shown: a school listed at 8,00 (7.996) passes "at least 8".
        if (prag > 0 && Math.round((ultimaSesiune(l)?.mediaExamen ?? 0) * 100) < prag * 100) return false
        if (q && !cheieCautare(`${l.denumire} ${l.localitate} ${l.raion}`).includes(q)) return false
        return true
      })
      .sort(SORTARI[sortare].compara)
  }, [date.licee, cautare, raion, profiluri, limbi, prag, sortare])

  const pagini = Math.max(1, Math.ceil(filtrate.length / PE_PAGINA))
  const paginaSigura = Math.min(pagina, pagini)
  const vizibile = filtrate.slice((paginaSigura - 1) * PE_PAGINA, paginaSigura * PE_PAGINA)
  const nrFiltre = [raion, cautare.trim(), prag].filter(Boolean).length + profiluri.length + limbi.length
  const areFiltre = nrFiltre > 0
  const [filtreDeschise, setFiltreDeschise] = useState(false)

  useEffect(() => {
    const p = new URLSearchParams()
    if (cautare.trim()) p.set('q', cautare.trim())
    if (raion) p.set('raion', raion)
    if (profiluri.length) p.set('profil', profiluri.join(','))
    if (limbi.length) p.set('limba', limbi.join(','))
    if (prag) p.set('min', String(prag))
    if (sortare !== 'medie') p.set('sort', sortare)
    if (paginaSigura > 1) p.set('pagina', String(paginaSigura))
    scrieParametri(p)
  }, [cautare, raion, profiluri, limbi, prag, sortare, paginaSigura])

  function laSchimbare<T>(set: (v: T) => void) {
    return (v: T) => {
      set(v)
      setPagina(1)
    }
  }

  function comutaIn<T>(valori: T[], v: T, set: (x: T[]) => void) {
    set(valori.includes(v) ? valori.filter((x) => x !== v) : [...valori, v])
    setPagina(1)
  }

  function mergiLa(p: number) {
    setPagina(p)
    const sus = rezultate.current?.getBoundingClientRect().top ?? 0
    if (sus < 0) rezultate.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    // Keyboard and screen-reader users land on the new page, not on a button that may now be
    // disabled (‹ on page 1) or gone (a number that left the window).
    rezultate.current?.focus({ preventScroll: true })
  }

  function reseteaza() {
    setCautare('')
    setRaion('')
    setProfiluri([])
    setLimbi([])
    setPrag(0)
    setPagina(1)
  }

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Licee din Republica Moldova' }]}
        titlu="Licee din Republica Moldova"
        sub={`${acord(date.licee.length, 'liceu', 'licee')} · rezultate BAC ${ultimulAn(date)}, ${date.provenienta === 'demo' ? 'date demonstrative' : 'date MEC/ANCE'}`}
      />

      <div className="continut lista">
        <aside className="filtre" aria-label="Filtre" data-deschis={filtreDeschise || undefined}>
          <div className="filtre__antet">
            <h2 className="filtre__titlu">
              <button
                type="button"
                className="filtre__comutator"
                aria-expanded={filtreDeschise}
                onClick={() => setFiltreDeschise((d) => !d)}
              >
                Filtre
                {nrFiltre > 0 && <span className="filtre__numar">{nrFiltre}</span>}
              </button>
              <span className="filtre__titlu-text">Filtre</span>
            </h2>
            <button
              type="button"
              className="filtre__reset"
              onClick={reseteaza}
              disabled={!areFiltre}
            >
              Resetează
            </button>
          </div>

          <div className="filtre__grup">
            <label className="filtre__eticheta" htmlFor="cautare">
              Denumire sau localitate
            </label>
            <input
              id="cautare"
              className="camp"
              type="search"
              value={cautare}
              placeholder="ex. Eminescu"
              onChange={(e) => laSchimbare(setCautare)(e.target.value)}
            />
          </div>

          <div className="filtre__grup">
            <label className="filtre__eticheta" htmlFor="raion">
              Raion / municipiu
            </label>
            <select
              id="raion"
              className="camp camp--select"
              value={raion}
              onChange={(e) => laSchimbare(setRaion)(e.target.value)}
            >
              <option value="">Toate raioanele</option>
              {raioane.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <fieldset className="filtre__grup">
            <legend className="filtre__eticheta">Profil</legend>
            {PROFILURI.map((p) => (
              <label key={p} className="bifa">
                <input
                  type="checkbox"
                  checked={profiluri.includes(p)}
                  onChange={() => comutaIn(profiluri, p, setProfiluri)}
                />
                {ETICHETE_PROFIL[p]}
              </label>
            ))}
          </fieldset>

          <fieldset className="filtre__grup">
            <legend className="filtre__eticheta">Limba de instruire</legend>
            {LIMBI.map((x) => (
              <label key={x} className="bifa">
                <input
                  type="checkbox"
                  checked={limbi.includes(x)}
                  onChange={() => comutaIn(limbi, x, setLimbi)}
                />
                {ETICHETE_LIMBA[x]}
              </label>
            ))}
          </fieldset>

          <fieldset className="filtre__grup">
            <legend className="filtre__eticheta">Media BAC minimă</legend>
            <div className="filtre__praguri">
              {PRAGURI.map((p) => (
                <button
                  key={p}
                  type="button"
                  className="prag"
                  aria-pressed={prag === p}
                  onClick={() => laSchimbare(setPrag)(p)}
                >
                  {p === 0 ? 'Oricare' : `${p}+`}
                </button>
              ))}
            </div>
          </fieldset>
        </aside>

        <section className="rezultate" aria-label="Rezultate" ref={rezultate} tabIndex={-1}>
          <div className="rezultate__bara">
            <p role="status" className="rezultate__numar">
              {areFiltre
                ? `${acord(filtrate.length, 'rezultat', 'rezultate')} din ${numar(date.licee.length)}`
                : acord(filtrate.length, 'rezultat', 'rezultate')}
            </p>
            <label className="sortare">
              <span>Sortează după:</span>
              <select
                className="sortare__control"
                value={sortare}
                onChange={(e) => laSchimbare(setSortare)(e.target.value as Sortare)}
              >
                {(Object.keys(SORTARI) as Sortare[]).map((s) => (
                  <option key={s} value={s}>
                    {SORTARI[s].eticheta} {s === 'denumire' ? '↑' : '↓'}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {filtrate.length === 0 ? (
            <div className="gol">
              <p>Niciun liceu nu corespunde filtrelor.</p>
              <button type="button" className="buton buton--secundar" onClick={reseteaza}>
                Resetează filtrele
              </button>
            </div>
          ) : (
            <>
              <div className="tabel-cap" aria-hidden="true">
                <span>Instituție</span>
                <span className="num">Media BAC</span>
                <span className="num">Promovare</span>
                <span className="num">Absolvenți</span>
                <span />
              </div>
              <ol className="randuri" start={(paginaSigura - 1) * PE_PAGINA + 1}>
                {vizibile.map((l, i) => (
                  <Rand key={l.id} liceu={l} index={i} />
                ))}
              </ol>
            </>
          )}

          {pagini > 1 && <Paginare curenta={paginaSigura} total={pagini} onPagina={mergiLa} />}
        </section>
      </div>
    </>
  )
}

function Rand({ liceu, index }: { liceu: Liceu; index: number }) {
  const s = ultimaSesiune(liceu)
  const loc = undeEste(liceu)
  const profil = liceu.profiluri.map((p) => ETICHETE_PROFIL[p]).join(', ')

  return (
    <li className="rand" style={{ '--i': index } as CSSProperties}>
      <div className="rand__info">
        <Legatura className="rand__denumire" la={`/liceu/${encodeURIComponent(liceu.id)}`}>
          {liceu.denumire}
        </Legatura>
        <span className="rand__meta">
          {profil ? `${loc} · ${profil}` : loc}
        </span>
      </div>
      <span className="rand__col num">
        <span className="sr-only">Media BAC </span>
        <span className="rand__medie">{medie(s?.mediaExamen ?? null)}</span>
      </span>
      <span className="rand__col num rand__secundar">
        <span className="sr-only">Promovare </span>
        {s ? procent(s.rataPromovare, 0) : '—'}
      </span>
      <span className="rand__col num rand__secundar">
        <span className="sr-only">Absolvenți </span>
        {s ? numar(s.candidati) : '—'}
      </span>
      <span className="rand__actiune">
        <ButonCompara liceu={liceu} />
      </span>
    </li>
  )
}

function paginiVizibile(curenta: number, total: number): (number | 'gol')[] {
  const set = new Set([1, total, curenta - 1, curenta, curenta + 1])
  const sortate = [...set].filter((p) => p >= 1 && p <= total).sort((a, b) => a - b)
  const rezultat: (number | 'gol')[] = []
  sortate.forEach((p, i) => {
    const anterior = sortate[i - 1]
    if (anterior !== undefined && p - anterior > 1) rezultat.push(p - anterior === 2 ? p - 1 : 'gol')
    rezultat.push(p)
  })
  return rezultat
}

function Paginare({ curenta, total, onPagina }: { curenta: number; total: number; onPagina: (p: number) => void }) {
  return (
    <nav className="paginare" aria-label="Paginare">
      <button type="button" disabled={curenta === 1} onClick={() => onPagina(curenta - 1)} aria-label="Pagina anterioară">
        ‹
      </button>
      {paginiVizibile(curenta, total).map((p, i) =>
        p === 'gol' ? (
          <span key={`gol-${i}`} className="paginare__gol" aria-hidden="true">
            …
          </span>
        ) : (
          <button
            key={p}
            type="button"
            aria-current={p === curenta ? 'page' : undefined}
            aria-label={`Pagina ${p}`}
            onClick={() => onPagina(p)}
          >
            {p}
          </button>
        ),
      )}
      <button type="button" disabled={curenta === total} onClick={() => onPagina(curenta + 1)} aria-label="Pagina următoare">
        ›
      </button>
    </nav>
  )
}
