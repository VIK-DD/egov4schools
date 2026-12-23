import { useEffect, useState, type FormEvent } from 'react'
import Cadru from '../../components/admin/Cadru'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, marime, type ImportApi } from '../../lib/admin/api'
import { numar, procent } from '../../lib/format'
import { Legatura, href, useRuta } from '../../lib/router'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const PASI = ['Încarcă fișierul', 'Extragere și potrivire', 'Revizuire']
const INTERVAL_URMARIRE = 1500
const IN_LUCRU = new Set(['incarcat', 'extragere'])

/** What the extractor reads, by header; the mapping is fixed in backend/app/pipeline/extract.py. */
const COLOANE = [
  { dinFisier: 'Raion/ Municipiu', camp: 'raion', exemplu: 'BĂLȚI' },
  { dinFisier: 'Localitate', camp: 'localitate', exemplu: 'BĂLȚI' },
  { dinFisier: 'Instituția de învățământ', camp: 'denumire_bruta', exemplu: 'IP LT "M.EMINESCU"' },
  { dinFisier: 'Total candidați', camp: 'candidati', exemplu: '94' },
  { dinFisier: 'Candidați promovați', camp: 'promovati', exemplu: '94' },
  { dinFisier: 'Candidați respinși', camp: 'respinsi', exemplu: '0' },
  { dinFisier: 'Rata de promovare (%)', camp: 'rata_promovare', exemplu: '100,00' },
  { dinFisier: 'Media pe examen', camp: 'media_examen', exemplu: '8,46' },
  { dinFisier: 'Media pe anii de liceu', camp: 'media_liceu', exemplu: '8,57 (din 2022)' },
  { dinFisier: 'Diferența dintre medii', camp: 'diferenta', exemplu: '0,11 (din 2022)' },
  { dinFisier: 'Nr. d/o', camp: null, exemplu: '1' },
]

export default function Import({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Import date · Administrare')
  const [importul, setImportul] = useState<ImportApi | null>(null)

  return (
    <Cadru titlu="Import date" tema={tema} onTema={onTema}>
      {importul ? <Procesare initial={importul} /> : <Incarcare onIncarcat={setImportul} />}
    </Cadru>
  )
}

function Pasi({ curent }: { curent: number }) {
  return (
    <ol className="pasi-flux">
      {PASI.map((p, i) => (
        <li key={p} className="pasi-flux__pas" data-stare={i < curent ? 'gata' : i === curent ? 'curent' : 'urmeaza'}>
          <span className="pasi-flux__numar" aria-hidden="true">
            {i < curent ? '✓' : i + 1}
          </span>
          {p}
        </li>
      ))}
    </ol>
  )
}

function Incarcare({ onIncarcat }: { onIncarcat: (i: ImportApi) => void }) {
  const [eroare, setEroare] = useState<string | null>(null)
  const [trimite, setTrimite] = useState(false)
  // The operator's own date: toISOString() is UTC, which in Chișinău is still yesterday until 02:00 or 03:00.
  const acum = new Date()
  const azi = `${acum.getFullYear()}-${String(acum.getMonth() + 1).padStart(2, '0')}-${String(acum.getDate()).padStart(2, '0')}`

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setTrimite(true)
    setEroare(null)
    try {
      onIncarcat(await cere<ImportApi>('/api/importuri', { metoda: 'POST', formular: new FormData(e.currentTarget) }))
    } catch (err) {
      setEroare(err instanceof EroareApi ? err.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
      setTrimite(false)
    }
  }

  return (
    <>
      <Pasi curent={0} />

      <form className="panou panou--mic formular" aria-labelledby="titlu-incarcare" onSubmit={laTrimitere}>
        <h2 id="titlu-incarcare" className="panou__subtitlu">
          Raportul ANCE
        </h2>
        <label className="formular__camp">
          <span className="formular__eticheta">Fișier PDF, cel mult 20 MB</span>
          <input className="camp" name="fisier" type="file" accept="application/pdf,.pdf" required />
        </label>
        <div className="grila grila--2">
          <label className="formular__camp">
            <span className="formular__eticheta">Sesiunea</span>
            <input className="camp" name="sesiune_an" type="number" min={2000} max={2100} defaultValue={new Date().getFullYear()} required />
          </label>
          <label className="formular__camp">
            <span className="formular__eticheta">Data descărcării</span>
            <input className="camp" name="descarcat_la" type="date" max={azi} defaultValue={azi} required />
          </label>
        </div>
        <label className="formular__camp">
          <span className="formular__eticheta">Adresa de unde a fost descărcat</span>
          <input className="camp" name="url_sursa" type="url" placeholder="https://ance.gov.md/…" pattern="https?://.+" maxLength={2000} required />
        </label>
        {eroare && (
          <p className="steag-atentie" role="alert">
            {eroare}
          </p>
        )}
        <div className="admin__actiuni">
          <p className="admin__meta admin__actiuni-nota">
            Importul nu suprascrie date existente: creează o coadă de revizuire pentru ce nu se potrivește sigur.
          </p>
          <Legatura className="buton buton--secundar" la="/admin">
            Anulează
          </Legatura>
          <button type="submit" className="buton buton--primar" disabled={trimite}>
            Încarcă și procesează
          </button>
        </div>
      </form>

      <section className="panou panou--mic" aria-labelledby="titlu-coloane">
        <div className="admin__cap">
          <h2 id="titlu-coloane" className="panou__subtitlu">
            Ce citește extractorul
          </h2>
          <span className="admin__meta">coloanele se recunosc după antet, nu după poziție</span>
        </div>
        <div className="admin__derulare">
          <table className="tabel-admin">
            <thead>
              <tr>
                <th scope="col">Coloană din raport</th>
                <th scope="col">Câmp în registru</th>
                <th scope="col">Exemplu de format</th>
              </tr>
            </thead>
            <tbody>
              {COLOANE.map((c) => (
                <tr key={c.dinFisier}>
                  <td>{c.dinFisier}</td>
                  <td className={c.camp ? 'tabel-admin__camp' : 'tabel-admin__slab'}>{c.camp ?? '— ignorat —'}</td>
                  <td className="tabel-admin__slab">{c.exemplu}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}

function Procesare({ initial }: { initial: ImportApi }) {
  const { navigheaza } = useRuta()
  const [imp, setImp] = useState(initial)
  const [eroareRetea, setEroareRetea] = useState<string | null>(null)
  // A failed poll leaves `imp` unchanged, so without this counter the effect would not run
  // again and the "reîncerc" promise would never be kept.
  const [incercare, setIncercare] = useState(0)

  useEffect(() => {
    if (!IN_LUCRU.has(imp.stare)) return
    const t = setTimeout(() => {
      cere<ImportApi>(`/api/importuri/${imp.id}`)
        .then((i) => {
          setImp(i)
          setEroareRetea(null)
        })
        .catch(() => {
          setEroareRetea('Legătura cu serverul s-a întrerupt; reîncerc.')
          setIncercare((n) => n + 1)
        })
    }, INTERVAL_URMARIRE)
    return () => clearTimeout(t)
  }, [imp, incercare])

  const [reiau, setReiau] = useState(false)

  async function reia() {
    setReiau(true)
    setEroareRetea(null)
    try {
      setImp(await cere<ImportApi>(`/api/importuri/${imp.id}/reluare`, { metoda: 'POST' }))
    } catch (e) {
      setEroareRetea(e instanceof EroareApi ? e.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
    } finally {
      setReiau(false)
    }
  }

  const extras = !IN_LUCRU.has(imp.stare) && imp.stare !== 'eroare'
  const etape = [
    { nume: 'Fișier încărcat', detaliu: `${marime(imp.document.dimensiune)} · sesiunea ${imp.sesiune_an}`, stare: 'gata' },
    {
      nume: 'Extragere tabel',
      detaliu: extras ? acord(imp.randuri, 'rând citit', 'rânduri citite') : imp.stare === 'eroare' ? 'eșuată' : 'în lucru',
      stare: extras ? 'gata' : imp.stare === 'eroare' ? 'asteapta' : 'in-lucru',
    },
    {
      nume: 'Potrivire instituții',
      detaliu: extras ? `${numar(imp.automate)} potrivite automat · ${numar(imp.nedecise)} la revizuire` : 'după extragere',
      stare: extras ? 'gata' : 'asteapta',
    },
    { nume: 'Publicare sesiune', detaliu: 'după revizuire', stare: 'asteapta' },
  ]
  const facute = etape.filter((e) => e.stare === 'gata').length
  const progres = (facute / etape.length) * 100

  return (
    <>
      <Pasi curent={extras ? 2 : 1} />
      <div className="procesare">
        <section className="panou procesare__card" aria-live="polite">
          <div>
            <h2 className="procesare__titlu">
              {imp.stare === 'eroare' ? 'Raportul nu a putut fi procesat' : extras ? 'Raport procesat' : 'Se procesează raportul'}
            </h2>
            <p className="admin__meta">{imp.document.nume_fisier}</p>
          </div>

          <div className="progres" role="progressbar" aria-valuenow={Math.round(progres)} aria-valuemin={0} aria-valuemax={100}>
            <span className="progres__umplere" style={{ width: `${progres}%` }} />
          </div>
          <p className="procesare__stare">
            <span>{etape.find((e) => e.stare !== 'gata')?.nume ?? 'Toate etapele au trecut'}</span>
            <span className="procesare__procent">{procent(progres, 0)}</span>
          </p>

          <ol className="etape">
            {etape.map((e) => (
              <li key={e.nume} className="etape__rand" data-stare={e.stare}>
                <span className="etape__semn" aria-hidden="true">
                  {e.stare === 'gata' ? '✓' : e.stare === 'in-lucru' ? '◐' : '○'}
                </span>
                <span className="etape__text">
                  <span className="etape__nume">{e.nume}</span>
                  <span className="admin__meta">{e.detaliu}</span>
                </span>
              </li>
            ))}
          </ol>

          {imp.mesaj_eroare && <p className="steag-atentie">{imp.mesaj_eroare}</p>}
          {eroareRetea && (
            <p className="admin__meta" role="status">
              {eroareRetea}
            </p>
          )}

          {imp.stare === 'eroare' ? (
            <button type="button" className="buton buton--secundar buton--lat" disabled={reiau} onClick={() => void reia()}>
              {reiau ? 'Se reia…' : 'Reia extragerea'}
            </button>
          ) : extras ? (
            <button
              type="button"
              className="buton buton--primar buton--lat"
              onClick={() => navigheaza(`${href('/admin/revizuire')}?import=${imp.id}`)}
            >
              Deschide coada de revizuire ({numar(imp.nedecise)})
            </button>
          ) : (
            <p className="procesare__nota">
              Procesarea continuă și dacă închizi fereastra. Găsești rezultatul în coada de revizuire.
            </p>
          )}
        </section>
      </div>
    </>
  )
}
