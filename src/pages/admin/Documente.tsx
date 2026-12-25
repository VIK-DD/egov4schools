import { useMemo, useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { marime, useCerere, type ImportApi } from '../../lib/admin/api'
import { STARI_IMPORT } from '../../lib/admin/text'
import { cheieCautare } from '../../lib/format'
import { Legatura } from '../../lib/router'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const TOATE = 'toate'

/** Only http(s) becomes a link; the API already refuses anything else, this is the second lock. */
function sigur(url: string): URL | null {
  try {
    const u = new URL(url)
    return u.protocol === 'https:' || u.protocol === 'http:' ? u : null
  } catch {
    return null
  }
}

export default function Documente({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Documente · Administrare')
  const { stare, reincarca } = useCerere<ImportApi[]>('/api/importuri?limita=200')

  return (
    <Cadru titlu="Documente" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Lista importuri={stare.date} />}
    </Cadru>
  )
}

function Lista({ importuri }: { importuri: ImportApi[] }) {
  const [cautare, setCautare] = useState('')
  const [sesiune, setSesiune] = useState(TOATE)
  const [stare, setStare] = useState(TOATE)

  const sesiuni = [...new Set(importuri.map((i) => String(i.sesiune_an)))].sort().reverse()
  const stari = [...new Set(importuri.map((i) => STARI_IMPORT[i.stare].eticheta))].sort((a, b) => a.localeCompare(b, 'ro'))

  const gasite = useMemo(() => {
    const q = cheieCautare(cautare)
    return importuri.filter((i) => {
      if (sesiune !== TOATE && String(i.sesiune_an) !== sesiune) return false
      if (stare !== TOATE && STARI_IMPORT[i.stare].eticheta !== stare) return false
      if (q && !cheieCautare(`${i.document.nume_fisier} ${i.document.url_sursa}`).includes(q)) return false
      return true
    })
  }, [importuri, cautare, sesiune, stare])

  return (
    <>
      <div className="bara-unelte">
        <label className="bara-unelte__cautare">
          <span className="sr-only">Caută rapoarte</span>
          <span className="bara-unelte__semn" aria-hidden="true">
            ⌕
          </span>
          <input
            className="camp"
            type="search"
            value={cautare}
            placeholder="Caută după numele fișierului sau sursă…"
            onChange={(e) => setCautare(e.target.value)}
          />
        </label>

        <Filtru eticheta="Sesiune" valoare={sesiune} optiuni={sesiuni} onSchimba={setSesiune} />
        <Filtru eticheta="Stare" valoare={stare} optiuni={stari} onSchimba={setStare} />

        <Legatura className="buton buton--primar" la="/admin/import">
          <span aria-hidden="true">＋</span> Încarcă raport
        </Legatura>
      </div>

      <section className="panou panou--tabel admin__tabel" aria-label="Rapoarte ANCE încărcate">
        <div className="admin__derulare">
          <table className="tabel-admin tabel-admin--documente">
            <thead>
              <tr>
                <th scope="col">Document</th>
                <th scope="col">Sesiune</th>
                <th scope="col">Stare</th>
                <th scope="col">Descărcat</th>
                <th scope="col">Sursă oficială</th>
              </tr>
            </thead>
            <tbody>
              {gasite.map((i) => (
                <tr key={i.id}>
                  <th scope="row">
                    <span className="doc">
                      <span className="doc__tip" aria-hidden="true">
                        PDF
                      </span>
                      <span className="doc__text">
                        <span className="doc__titlu">{i.document.nume_fisier}</span>
                        <span className="doc__sub">
                          <span className="admin__meta">
                            {marime(i.document.dimensiune)} · {acord(i.randuri, 'rând', 'rânduri')}
                          </span>
                        </span>
                      </span>
                    </span>
                  </th>
                  <td>{i.sesiune_an}</td>
                  <td>
                    <span className={`insigna insigna--${STARI_IMPORT[i.stare].ton}`}>{STARI_IMPORT[i.stare].eticheta}</span>
                  </td>
                  <td className="tabel-admin__slab">{zi(i.document.descarcat_la)}</td>
                  <td>
                    <Sursa url={i.document.url_sursa} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {gasite.length === 0 && (
          <p className="gol">{importuri.length ? 'Niciun raport nu corespunde filtrelor.' : 'Niciun raport încărcat încă.'}</p>
        )}
      </section>

      <p className="admin__subsol">
        <span>
          {acord(importuri.length, 'raport', 'rapoarte')} · fiecare păstrează link către sursa oficială și data descărcării
        </span>
        <span>{acord(gasite.length, 'rezultat', 'rezultate')}</span>
      </p>
    </>
  )
}

/**
 * "2026-11-10" → "10.11.2026". new Date() reads a bare date as UTC midnight, which is the
 * evening before anywhere west of Greenwich; the day is shown as stored instead.
 */
function zi(data: string): string {
  const [an, luna, z] = data.split('-')
  return an && luna && z ? `${z}.${luna}.${an}` : data
}

function Sursa({ url }: { url: string }) {
  const u = sigur(url)
  if (!u) return <span className="tabel-admin__slab">{url}</span>
  return (
    <a className="legatura" href={u.href} target="_blank" rel="noopener noreferrer">
      {u.host} ↗<span className="sr-only"> (se deschide într-o filă nouă)</span>
    </a>
  )
}

function Filtru({
  eticheta,
  valoare,
  optiuni,
  onSchimba,
}: {
  eticheta: string
  valoare: string
  optiuni: string[]
  onSchimba: (v: string) => void
}) {
  return (
    <label className="filtru-admin">
      <span className="sr-only">{eticheta}</span>
      <select className="camp camp--select" value={valoare} onChange={(e) => onSchimba(e.target.value)}>
        <option value={TOATE}>{eticheta}: toate</option>
        {optiuni.map((o) => (
          <option key={o} value={o}>
            {eticheta}: {o}
          </option>
        ))}
      </select>
    </label>
  )
}
