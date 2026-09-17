import { useMemo, useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { useTitlu } from '../../components/Pagina'
import { DOCUMENTE, PANOU } from '../../lib/admin/demo'
import { cheieCautare, numar } from '../../lib/format'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const TOATE = 'toate'

export default function Documente({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Documente · Administrare')

  const [cautare, setCautare] = useState('')
  const [categorie, setCategorie] = useState(TOATE)
  const [an, setAn] = useState(TOATE)
  const [aplicabil, setAplicabil] = useState(TOATE)

  const categorii = [...new Set(DOCUMENTE.map((d) => d.categorie))].sort((a, b) => a.localeCompare(b, 'ro'))
  const ani = [...new Set(DOCUMENTE.flatMap((d) => (d.publicat ? [d.publicat.slice(-4)] : [])))].sort().reverse()
  const aplicabilitati = [...new Set(DOCUMENTE.map((d) => d.aplicabil))].sort((a, b) => a.localeCompare(b, 'ro'))

  const gasite = useMemo(() => {
    const q = cheieCautare(cautare)
    return DOCUMENTE.filter((d) => {
      if (categorie !== TOATE && d.categorie !== categorie) return false
      if (an !== TOATE && d.publicat?.slice(-4) !== an) return false
      if (aplicabil !== TOATE && d.aplicabil !== aplicabil) return false
      if (q && !cheieCautare(`${d.titlu} ${d.categorie} ${d.aplicabil}`).includes(q)) return false
      return true
    })
  }, [cautare, categorie, an, aplicabil])

  return (
    <Cadru titlu="Documente" tema={tema} onTema={onTema}>
      <div className="bara-unelte">
        <label className="bara-unelte__cautare">
          <span className="sr-only">Caută documente</span>
          <span className="bara-unelte__semn" aria-hidden="true">
            ⌕
          </span>
          <input
            className="camp"
            type="search"
            value={cautare}
            placeholder="Caută după titlu, număr de ordin sau instituție…"
            onChange={(e) => setCautare(e.target.value)}
          />
        </label>

        <Filtru eticheta="Categorie" valoare={categorie} optiuni={categorii} onSchimba={setCategorie} />
        <Filtru eticheta="An" valoare={an} optiuni={ani} onSchimba={setAn} />
        <Filtru eticheta="Aplicabil" valoare={aplicabil} optiuni={aplicabilitati} onSchimba={setAplicabil} />

        <button type="button" className="buton buton--primar">
          <span aria-hidden="true">＋</span> Încarcă document
        </button>
      </div>

      <section className="panou panou--tabel admin__tabel" aria-label="Documente MEC și ANCE">
        <div className="admin__derulare">
          <table className="tabel-admin tabel-admin--documente">
            <thead>
              <tr>
                <th scope="col">Document</th>
                <th scope="col">Categorie</th>
                <th scope="col">Aplicabil</th>
                <th scope="col">Publicat</th>
                <th scope="col">Sursă oficială</th>
              </tr>
            </thead>
            <tbody>
              {gasite.map((d) => (
                <tr key={d.id}>
                  <th scope="row">
                    <span className="doc">
                      <span className={`doc__tip${d.ciorna ? ' doc__tip--ciorna' : ''}`} aria-hidden="true">
                        PDF
                      </span>
                      <span className="doc__text">
                        <span className="doc__titlu">{d.titlu}</span>
                        <span className="doc__sub">
                          <span className="admin__meta">{d.marime}</span>
                          {d.ciorna && <span className="insigna insigna--atentie">ciornă — nepublicat</span>}
                        </span>
                      </span>
                    </span>
                  </th>
                  <td>{d.categorie}</td>
                  <td className={d.aplicabil === 'Informativ' ? 'tabel-admin__slab' : undefined}>{d.aplicabil}</td>
                  <td className="tabel-admin__slab">{d.publicat ?? '—'}</td>
                  <td>
                    {d.sursa ? (
                      <a className="legatura" href={`https://${d.sursa}`} target="_blank" rel="noopener noreferrer">
                        {d.sursa} ↗<span className="sr-only"> (se deschide într-o filă nouă)</span>
                      </a>
                    ) : (
                      <span className="tabel-admin__slab">—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {gasite.length === 0 && <p className="gol">Niciun document nu corespunde filtrelor.</p>}
      </section>

      <p className="admin__subsol">
        <span>
          {acord(PANOU.documente.total, 'document', 'documente')} · fiecare păstrează link către sursa oficială și data
          descărcării
        </span>
        <span>
          {gasite.length === DOCUMENTE.length
            ? `1–${numar(gasite.length)} din ${numar(PANOU.documente.total)}`
            : acord(gasite.length, 'rezultat', 'rezultate')}
        </span>
      </p>
    </Cadru>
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
