import { useEffect, useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { useTitlu } from '../../components/Pagina'
import { COLOANE, ETAPE_PROCESARE, FISIER, PANOU } from '../../lib/admin/demo'
import { numar, procent } from '../../lib/format'
import { Legatura, href, useRuta } from '../../lib/router'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const PASI = ['Încarcă fișierul', 'Verifică coloanele', 'Confirmă importul']
const DURATA_ETAPA = 1400

export default function Import({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Import date · Administrare')
  const [procesare, setProcesare] = useState(false)

  return (
    <Cadru titlu="Import date" tema={tema} onTema={onTema}>
      {procesare ? <Procesare /> : <Mapare onProceseaza={() => setProcesare(true)} />}
    </Cadru>
  )
}

function Mapare({ onProceseaza }: { onProceseaza: () => void }) {
  const mapate = COLOANE.filter((c) => c.camp).length
  const ignorate = COLOANE.length - mapate

  return (
    <>
      <ol className="pasi-flux">
        {PASI.map((p, i) => (
          <li key={p} className="pasi-flux__pas" data-stare={i === 0 ? 'gata' : i === 1 ? 'curent' : 'urmeaza'}>
            <span className="pasi-flux__numar" aria-hidden="true">
              {i === 0 ? '✓' : i + 1}
            </span>
            {p}
          </li>
        ))}
      </ol>

      <section className="panou panou--mic" aria-label="Fișierul încărcat">
        <div className="fisier">
          <span className="fisier__tip" aria-hidden="true">
            PDF
          </span>
          <span className="fisier__text">
            <span className="fisier__nume">{FISIER.nume}</span>
            <span className="admin__meta">
              {FISIER.marime} · {acord(FISIER.randuri, 'rând detectat', 'rânduri detectate')} · sursă: {FISIER.sursa}
            </span>
          </span>
          <button type="button" className="buton buton--secundar buton--mic">
            Înlocuiește
          </button>
        </div>
      </section>

      <section className="panou panou--mic" aria-labelledby="titlu-coloane">
        <div className="admin__cap">
          <h2 id="titlu-coloane" className="panou__subtitlu">
            Coloane detectate în fișier
          </h2>
          <span className="admin__meta">
            {acord(mapate, 'coloană mapată', 'coloane mapate')} · {acord(ignorate, 'ignorată', 'ignorate')}
          </span>
        </div>

        <div className="admin__derulare">
          <table className="tabel-admin">
            <thead>
              <tr>
                <th scope="col">Coloană din fișier</th>
                <th scope="col">Câmp în registru</th>
                <th scope="col">Exemplu</th>
                <th scope="col">Stare</th>
              </tr>
            </thead>
            <tbody>
              {COLOANE.map((c) => (
                <tr key={c.dinFisier}>
                  <td>{c.dinFisier}</td>
                  <td className={c.camp ? 'tabel-admin__camp' : 'tabel-admin__slab'}>{c.camp ?? '— ignorat —'}</td>
                  <td className="tabel-admin__slab">{c.exemplu}</td>
                  <td>
                    <span className={`insigna insigna--${c.camp ? 'pozitiv' : 'neutru'}`}>
                      {c.camp ? 'mapat' : 'ignorat'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="admin__actiuni">
        <p className="admin__meta admin__actiuni-nota">
          Importul nu suprascrie date existente — creează sesiunea {PANOU.sesiune} și o coadă de revizuire pentru ce nu
          se potrivește.
        </p>
        <Legatura className="buton buton--secundar" la="/admin">
          Anulează
        </Legatura>
        <button type="button" className="buton buton--primar" onClick={onProceseaza}>
          Procesează {acord(FISIER.randuri, 'rând', 'rânduri')}
        </button>
      </div>
    </>
  )
}

function Procesare() {
  const { navigheaza } = useRuta()
  const [etapa, setEtapa] = useState(0)

  useEffect(() => {
    if (etapa >= ETAPE_PROCESARE.length - 1) return
    const t = setTimeout(() => setEtapa((e) => e + 1), DURATA_ETAPA)
    return () => clearTimeout(t)
  }, [etapa])

  const gata = etapa >= ETAPE_PROCESARE.length - 1
  const facute = gata ? ETAPE_PROCESARE.length : etapa
  const progres = (facute / ETAPE_PROCESARE.length) * 100
  const curenta = ETAPE_PROCESARE[Math.min(etapa, ETAPE_PROCESARE.length - 1)]

  return (
    <div className="procesare">
      <section className="panou procesare__card" aria-live="polite">
        <div>
          <h2 className="procesare__titlu">{gata ? 'Raport procesat' : 'Se procesează raportul'}</h2>
          <p className="admin__meta">
            {FISIER.nume} · {acord(FISIER.randuri, 'rând', 'rânduri')}
          </p>
        </div>

        <div
          className="progres"
          role="progressbar"
          aria-valuenow={Math.round(progres)}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <span className="progres__umplere" style={{ width: `${progres}%` }} />
        </div>

        <p className="procesare__stare">
          <span>{gata ? 'Toate etapele au trecut' : curenta.nume}</span>
          <span className="procesare__procent">{procent(progres, 0)}</span>
        </p>

        <ol className="etape">
          {ETAPE_PROCESARE.map((e, i) => {
            const stare = gata || i < etapa ? 'gata' : i === etapa ? 'in-lucru' : 'asteapta'
            return (
              <li key={e.nume} className="etape__rand" data-stare={stare}>
                <span className="etape__semn" aria-hidden="true">
                  {stare === 'gata' ? '✓' : stare === 'in-lucru' ? '◐' : '○'}
                </span>
                <span className="etape__text">
                  <span className="etape__nume">{e.nume}</span>
                  <span className="admin__meta">{e.detaliu}</span>
                </span>
              </li>
            )
          })}
        </ol>

        {gata ? (
          <button
            type="button"
            className="buton buton--primar buton--lat"
            onClick={() => navigheaza(href('/admin/revizuire'))}
          >
            Deschide coada de revizuire ({numar(PANOU.revizuire)})
          </button>
        ) : (
          <p className="procesare__nota">
            Procesarea continuă și dacă închizi fereastra. Găsești rezultatul în coada de revizuire.
          </p>
        )}
      </section>
    </div>
  )
}
