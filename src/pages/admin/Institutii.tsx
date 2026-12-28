import { useEffect, useMemo, useState, type FormEvent } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, dataOra, useCerere, type InstitutieApi, type InstitutieDetaliuApi } from '../../lib/admin/api'
import { TIPURI_INSTITUTIE } from '../../lib/admin/text'
import { numar } from '../../lib/format'
import { acord } from '../../lib/statistici'
import { ETICHETE_LIMBA, ETICHETE_PROFIL, type Limba, type Profil } from '../../lib/types'
import type { Tema } from '../../lib/useTema'

const PAGINA = 200
const PROFILURI = Object.keys(ETICHETE_PROFIL) as Profil[]
const LIMBI = Object.keys(ETICHETE_LIMBA) as Limba[]

/** What the ANCE reports never say and an operator has to fill in. */
const deCompletat = (i: InstitutieApi) => i.profiluri.length === 0 || i.limbi.length === 0

export default function Institutii({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Instituții · Administrare')
  const [text, setText] = useState('')
  const [cautare, setCautare] = useState('')
  const [doarIncomplete, setDoarIncomplete] = useState(false)
  const [lista, setLista] = useState<InstitutieApi[]>([])
  const [maiSunt, setMaiSunt] = useState(false)
  const [stare, setStare] = useState<'incarcare' | 'gata' | string>('incarcare')
  const [ales, setAles] = useState<string | null>(null)
  const [runda, setRunda] = useState(0)
  const [incarcMaiMulte, setIncarcMaiMulte] = useState(false)
  const [eroareMaiMulte, setEroareMaiMulte] = useState<string | null>(null)

  // Ask the API a quarter of a second after the last keystroke, not on every one.
  useEffect(() => {
    const t = setTimeout(() => setCautare(text.trim()), 250)
    return () => clearTimeout(t)
  }, [text])

  useEffect(() => {
    const control = new AbortController()
    setStare('incarcare')
    incarca(0, control.signal)
      .then((pagina) => {
        setLista(pagina)
        setStare('gata')
      })
      .catch((e: unknown) => !control.signal.aborted && setStare(mesaj(e)))
    return () => control.abort()
  }, [cautare, runda])

  function incarca(deplasare: number, semnal?: AbortSignal) {
    const p = new URLSearchParams({ limita: String(PAGINA), deplasare: String(deplasare) })
    if (cautare) p.set('cautare', cautare)
    return cere<InstitutieApi[]>(`/api/institutii?${p}`, { semnal }).then((pagina) => {
      setMaiSunt(pagina.length === PAGINA)
      return pagina
    })
  }

  async function incarcaMaiMulte() {
    // A second click before the page arrives would ask for the same offset and list it twice.
    if (incarcMaiMulte) return
    setIncarcMaiMulte(true)
    setEroareMaiMulte(null)
    try {
      const urmatoarea = await incarca(lista.length)
      setLista((l) => [...l, ...urmatoarea.filter((i) => !l.some((x) => x.id === i.id))])
    } catch (e) {
      // The schools already loaded stay on screen; only the next page failed.
      setEroareMaiMulte(mesaj(e))
    } finally {
      setIncarcMaiMulte(false)
    }
  }

  const vizibile = useMemo(() => (doarIncomplete ? lista.filter(deCompletat) : lista), [lista, doarIncomplete])
  const incomplete = lista.filter(deCompletat).length

  return (
    <Cadru titlu="Instituții" tema={tema} onTema={onTema}>
      <div className="bara-unelte">
        <label className="bara-unelte__cautare">
          <span className="sr-only">Caută instituții</span>
          <span className="bara-unelte__semn" aria-hidden="true">
            ⌕
          </span>
          <input
            className="camp"
            type="search"
            value={text}
            placeholder="Caută după denumire sau nume propriu…"
            onChange={(e) => setText(e.target.value)}
          />
        </label>
        <label className="bifa">
          <input type="checkbox" checked={doarIncomplete} onChange={(e) => setDoarIncomplete(e.target.checked)} />
          {/* Counted over the schools loaded so far; with more pages to fetch the count is a minimum. */}
          Doar cele de completat ({numar(incomplete)}
          {maiSunt && '+'})
        </label>
      </div>

      {stare === 'incarcare' && <Incarcare />}
      {stare !== 'incarcare' && stare !== 'gata' && <Eroare mesaj={stare} onReincearca={() => setRunda((n) => n + 1)} />}
      {stare === 'gata' && (
        <div className="revizuire">
          <ul className="coada" aria-label="Instituții din registru">
            <li className="coada__cap">
              <span>{cautare ? 'Găsite' : 'În registru'}</span>
              <span className="coada__numar">
                {numar(vizibile.length)}
                {maiSunt && '+'}
              </span>
            </li>
            {vizibile.map((i) => (
              <li key={i.id}>
                <button
                  type="button"
                  className="coada__intrare"
                  aria-current={i.id === ales ? 'true' : undefined}
                  onClick={() => setAles(i.id)}
                >
                  <span className="coada__denumire">{i.denumire}</span>
                  <span className="coada__meta">
                    {i.localitate} · {deCompletat(i) ? 'de completat' : 'complet'}
                  </span>
                </button>
              </li>
            ))}
            {vizibile.length === 0 && <li className="coada__meta">Nicio instituție nu corespunde căutării.</li>}
            {maiSunt && (
              <li>
                <button
                  type="button"
                  className="buton buton--fantoma buton--lat"
                  disabled={incarcMaiMulte}
                  onClick={() => void incarcaMaiMulte()}
                >
                  {incarcMaiMulte ? 'Se încarcă…' : `Încarcă următoarele ${PAGINA}`}
                </button>
                {eroareMaiMulte && (
                  <p className="steag-atentie" role="alert">
                    {eroareMaiMulte}
                  </p>
                )}
              </li>
            )}
          </ul>

          <div className="detaliu detaliu--lipit">
            {ales ? (
              <Fisa
                key={ales}
                id={ales}
                onSalvat={(i) => setLista((l) => l.map((x) => (x.id === i.id ? i : x)))}
              />
            ) : (
              <div className="gol">
                <p>Alege o instituție din listă ca să-i completezi profilurile și limbile de predare.</p>
              </div>
            )}
          </div>
        </div>
      )}
    </Cadru>
  )
}

function mesaj(e: unknown): string {
  return e instanceof EroareApi ? e.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.'
}

function Fisa({ id, onSalvat }: { id: string; onSalvat: (i: InstitutieApi) => void }) {
  const { stare, reincarca } = useCerere<InstitutieDetaliuApi>(`/api/institutii/${encodeURIComponent(id)}`)
  const [eroare, setEroare] = useState<string | null>(null)
  const [salvat, setSalvat] = useState(false)
  const [ocupat, setOcupat] = useState(false)

  if (stare.faza === 'incarcare') return <Incarcare />
  if (stare.faza === 'eroare') return <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />
  const inst = stare.date

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const d = new FormData(e.currentTarget)
    setOcupat(true)
    setEroare(null)
    setSalvat(false)
    try {
      const nou = await cere<InstitutieDetaliuApi>(`/api/institutii/${encodeURIComponent(id)}`, {
        metoda: 'PATCH',
        corp: {
          denumire: d.get('denumire'),
          raion: d.get('raion'),
          tip: d.get('tip') || null,
          profiluri: d.getAll('profiluri'),
          limbi: d.getAll('limbi'),
        },
      })
      onSalvat(nou)
      setSalvat(true)
      reincarca()
    } catch (err) {
      setEroare(mesaj(err))
    } finally {
      setOcupat(false)
    }
  }

  return (
    <>
      <form className="panou panou--mic formular" aria-labelledby="titlu-fisa" onSubmit={laTrimitere}>
        <div className="admin__cap">
          <h2 id="titlu-fisa" className="panou__subtitlu">
            Fișa instituției
          </h2>
          <span className="admin__meta">{inst.id}</span>
        </div>

        <div className="campuri-parsate">
          <div className="camp-parsat">
            <span className="admin__meta">Localitate</span>
            <span className="camp-parsat__valoare">{inst.localitate}</span>
          </div>
          <div className="camp-parsat">
            <span className="admin__meta">Identitate</span>
            <span className="camp-parsat__valoare">nu se editează</span>
          </div>
        </div>

        <label className="formular__camp">
          <span className="formular__eticheta">Denumire, cum o vede publicul</span>
          <input className="camp" name="denumire" defaultValue={inst.denumire} maxLength={200} required />
        </label>
        <div className="grila grila--2">
          <label className="formular__camp">
            <span className="formular__eticheta">Raion</span>
            <input className="camp" name="raion" defaultValue={inst.raion} maxLength={200} required />
          </label>
          <label className="formular__camp">
            <span className="formular__eticheta">Tip</span>
            <select className="camp camp--select" name="tip" defaultValue={inst.tip ?? ''}>
              <option value="">nespecificat</option>
              {Object.entries(TIPURI_INSTITUTIE).map(([cod, eticheta]) => (
                <option key={cod} value={cod}>
                  {eticheta}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="grila grila--2">
          <fieldset className="filtre__grup">
            <legend className="filtre__eticheta">Profiluri</legend>
            {PROFILURI.map((p) => (
              <label key={p} className="bifa">
                <input type="checkbox" name="profiluri" value={p} defaultChecked={inst.profiluri.includes(p)} />
                {ETICHETE_PROFIL[p]}
              </label>
            ))}
          </fieldset>
          <fieldset className="filtre__grup">
            <legend className="filtre__eticheta">Limba de instruire</legend>
            {LIMBI.map((x) => (
              <label key={x} className="bifa">
                <input type="checkbox" name="limbi" value={x} defaultChecked={inst.limbi.includes(x)} />
                {ETICHETE_LIMBA[x]}
              </label>
            ))}
          </fieldset>
        </div>

        <p className="admin__meta">Necompletate, site-ul public afișează „—”, nu o valoare ghicită.</p>
        {eroare && (
          <p className="steag-atentie" role="alert">
            {eroare}
          </p>
        )}
        {salvat && (
          <p className="admin__meta" role="status">
            Salvat. Modificarea apare pe site la următoarea publicare.
          </p>
        )}
        <div className="admin__actiuni">
          <button type="submit" className="buton buton--primar" disabled={ocupat}>
            {ocupat ? 'Se salvează…' : 'Salvează'}
          </button>
        </div>
      </form>

      <section className="panou panou--mic" aria-labelledby="titlu-aliasuri">
        <div className="admin__cap">
          <h2 id="titlu-aliasuri" className="panou__subtitlu">
            Cum apare în rapoartele ANCE
          </h2>
          <span className="admin__meta">{acord(inst.aliasuri.length, 'alias', 'aliasuri')}</span>
        </div>
        {inst.aliasuri.length ? (
          <ul className="legenda">
            {inst.aliasuri.map((a) => (
              <li key={a.text_brut} className="legenda__rand">
                <span className="legenda__eticheta">{a.text_brut}</span>
                <span className="admin__meta">{dataOra(a.creat_la)}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="admin__meta">Niciun alias confirmat încă: apar când un import cu această instituție e marcat pregătit.</p>
        )}
      </section>
    </>
  )
}
