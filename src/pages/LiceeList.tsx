import { useMemo, useState } from 'react'
import { CuDate, TitluPagina, useTitlu } from '../components/Pagina'
import { useRuta } from '../lib/router'
import type { Dataset, Liceu, Limba, Profil } from '../lib/types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL, ultimaSesiune } from '../lib/types'
import { cheieCautare, diferenta, medie, numar, procent } from '../lib/format'

const PE_PAGINA = 10
const PRAGURI = [
  { eticheta: 'Oricare', valoare: 0 },
  { eticheta: '7+', valoare: 7 },
  { eticheta: '8+', valoare: 8 },
  { eticheta: '9+', valoare: 9 },
]

interface Props {
  date: Dataset
}

export default function LiceeList() {
  useTitlu('Licee')
  return <CuDate>{(date) => <Lista date={date} />}</CuDate>
}

function Lista({ date }: Props) {
  const { cautare: parametri } = useRuta()
  const [cautare, setCautare] = useState(() => parametri.get('q') ?? '')
  const [raion, setRaion] = useState(() => parametri.get('raion') ?? '')
  const [profiluri, setProfiluri] = useState<Profil[]>([])
  const [limbi, setLimbi] = useState<Limba[]>([])
  const [prag, setPrag] = useState(0)
  const [pagina, setPagina] = useState(1)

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
        const s = ultimaSesiune(l)
        if (prag > 0 && (!s || s.mediaExamen < prag)) return false
        if (q && !cheieCautare(`${l.denumire} ${l.localitate} ${l.raion}`).includes(q)) return false
        return true
      })
      .sort((a, b) => (ultimaSesiune(b)?.mediaExamen ?? 0) - (ultimaSesiune(a)?.mediaExamen ?? 0))
  }, [date.licee, cautare, raion, profiluri, limbi, prag])

  const pagini = Math.max(1, Math.ceil(filtrate.length / PE_PAGINA))
  const paginaSigura = Math.min(pagina, pagini)
  const vizibile = filtrate.slice((paginaSigura - 1) * PE_PAGINA, paginaSigura * PE_PAGINA)

  const areFiltre = Boolean(raion || profiluri.length || limbi.length || prag || cautare)

  function comuta<T>(lista: T[], valoare: T, set: (v: T[]) => void) {
    set(lista.includes(valoare) ? lista.filter((x) => x !== valoare) : [...lista, valoare])
    setPagina(1)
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
        fir={[{ eticheta: 'Licee' }]}
        titlu="Licee din Republica Moldova"
        sub={`${numar(date.licee.length)} de licee · rezultate BAC ${date.sesiuni.at(-1)} · date MEC/ANCE`}
      />

      <div className="continut lista">
        <aside className="filtre" aria-label="Filtre">
          <div className="filtre__antet">
            <h2 className="filtre__titlu">Filtre</h2>
            {areFiltre && (
              <button type="button" className="filtre__reset" onClick={reseteaza}>
                Resetează
              </button>
            )}
          </div>

          <div className="filtre__grup">
            <label className="filtre__eticheta" htmlFor="cautare">
              Caută
            </label>
            <input
              id="cautare"
              type="search"
              value={cautare}
              placeholder="denumire sau localitate…"
              onChange={(e) => {
                setCautare(e.target.value)
                setPagina(1)
              }}
              style={{
                width: '100%',
                padding: 'var(--spacing-12)',
                borderRadius: 'var(--border-radius-8)',
                border: 'var(--border-width-1) solid var(--color-border-base-secondary)',
                background: 'var(--color-background-base-default)',
                color: 'var(--color-text-base-default)',
                font: 'inherit',
                fontSize: 'var(--font-size-14)',
              }}
            />
          </div>

          <div className="filtre__grup">
            <label className="filtre__eticheta" htmlFor="raion">
              Raion / municipiu
            </label>
            <select
              id="raion"
              value={raion}
              onChange={(e) => {
                setRaion(e.target.value)
                setPagina(1)
              }}
              style={{
                width: '100%',
                padding: 'var(--spacing-12)',
                borderRadius: 'var(--border-radius-8)',
                border: 'var(--border-width-1) solid var(--color-border-base-secondary)',
                background: 'var(--color-background-base-default)',
                color: 'var(--color-text-base-default)',
                font: 'inherit',
                fontSize: 'var(--font-size-14)',
              }}
            >
              <option value="">Toate raioanele</option>
              {raioane.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>

          <fieldset className="filtre__grup" style={{ border: 0, padding: 0, marginInline: 0 }}>
            <legend className="filtre__eticheta">Profil</legend>
            <div className="filtre__optiuni">
              {(Object.keys(ETICHETE_PROFIL) as Profil[]).map((p) => (
                <label key={p} style={{ display: 'flex', gap: 'var(--spacing-8)', fontSize: 'var(--font-size-14)' }}>
                  <input
                    type="checkbox"
                    checked={profiluri.includes(p)}
                    onChange={() => comuta(profiluri, p, setProfiluri)}
                  />
                  {ETICHETE_PROFIL[p]}
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="filtre__grup" style={{ border: 0, padding: 0, marginInline: 0 }}>
            <legend className="filtre__eticheta">Limba de instruire</legend>
            <div className="filtre__optiuni">
              {(Object.keys(ETICHETE_LIMBA) as Limba[]).map((x) => (
                <label key={x} style={{ display: 'flex', gap: 'var(--spacing-8)', fontSize: 'var(--font-size-14)' }}>
                  <input
                    type="checkbox"
                    checked={limbi.includes(x)}
                    onChange={() => comuta(limbi, x, setLimbi)}
                  />
                  {ETICHETE_LIMBA[x]}
                </label>
              ))}
            </div>
          </fieldset>

          <div className="filtre__grup" style={{ marginBottom: 0 }}>
            <span className="filtre__eticheta">Media BAC minimă</span>
            <div className="filtre__praguri">
              {PRAGURI.map((p) => (
                <button
                  key={p.eticheta}
                  type="button"
                  className="prag"
                  aria-pressed={prag === p.valoare}
                  onClick={() => {
                    setPrag(p.valoare)
                    setPagina(1)
                  }}
                >
                  {p.eticheta}
                </button>
              ))}
            </div>
          </div>
        </aside>

        <section className="rezultate" aria-label="Rezultate">
          <div className="rezultate__bara">
            <span>
              {areFiltre
                ? `${numar(filtrate.length)} ${filtrate.length === 1 ? 'rezultat' : 'de rezultate'} din ${numar(date.licee.length)}`
                : `${numar(filtrate.length)} de rezultate`}
            </span>
            <span>Sortate după media BAC ↓</span>
          </div>

          {filtrate.length === 0 ? (
            <p className="gol">
              Niciun liceu nu corespunde filtrelor. Încearcă să lărgești criteriile sau{' '}
              <button type="button" className="filtre__reset" onClick={reseteaza}>
                resetează filtrele
              </button>
              .
            </p>
          ) : (
            <table className="tabel">
              <thead>
                <tr>
                  <th scope="col">Instituție</th>
                  <th scope="col" className="num">Media BAC</th>
                  <th scope="col" className="num">Promovare</th>
                  <th scope="col" className="num">Absolvenți</th>
                  <th scope="col" className="num">Diferența</th>
                </tr>
              </thead>
              <tbody>
                {vizibile.map((l) => (
                  <Rand key={l.id} liceu={l} />
                ))}
              </tbody>
            </table>
          )}

          {pagini > 1 && (
            <nav className="paginare" aria-label="Paginare">
              <button type="button" disabled={paginaSigura === 1} onClick={() => setPagina(paginaSigura - 1)}>
                ‹
              </button>
              {Array.from({ length: pagini }, (_, i) => i + 1).map((p) => (
                <button
                  key={p}
                  type="button"
                  aria-current={p === paginaSigura ? 'page' : undefined}
                  onClick={() => setPagina(p)}
                >
                  {p}
                </button>
              ))}
              <button
                type="button"
                disabled={paginaSigura === pagini}
                onClick={() => setPagina(paginaSigura + 1)}
              >
                ›
              </button>
            </nav>
          )}
        </section>
      </div>
    </>
  )
}

function Rand({ liceu }: { liceu: Liceu }) {
  const s = ultimaSesiune(liceu)
  const profil = liceu.profiluri.map((p) => ETICHETE_PROFIL[p]).join(', ')
  const limba = liceu.limbi.map((x) => ETICHETE_LIMBA[x]).join(', ')

  return (
    <tr className="rand">
      <td>
        <div className="rand__denumire">{liceu.denumire}</div>
        <div className="rand__meta">
          {liceu.localitate}, {liceu.raion} · {profil} · {limba}
        </div>
      </td>
      <td className="num">
        <span className="rand__medie">{medie(s?.mediaExamen ?? null)}</span>
      </td>
      <td className="num">{s ? procent(s.rataPromovare, 0) : '—'}</td>
      <td className="num">{s ? numar(s.candidati) : '—'}</td>
      <td className="num" title="Media la examen minus media pe anii de liceu">
        {diferenta(s?.diferenta ?? null)}
      </td>
    </tr>
  )
}
