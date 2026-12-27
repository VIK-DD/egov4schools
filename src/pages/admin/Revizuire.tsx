import { useEffect, useState, type FormEvent } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare, useCont } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, useCerere, type Decizie, type ImportApi, type RandApi } from '../../lib/admin/api'
import { STARI_IMPORT } from '../../lib/admin/text'
import { numar } from '../../lib/format'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const NOUA = 'noua'
const CAMPURI = ['candidati', 'promovati', 'respinsi', 'rata_promovare', 'media_examen', 'media_liceu', 'diferenta']

function mesaj(e: unknown): string {
  return e instanceof EroareApi ? e.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.'
}

/** The import under review: the one named in ?import=, else the newest waiting for review. */
function useImportul(): { id: string | null; gol: boolean; eroare: string | null; reincarca: () => void } {
  const dinAdresa = new URLSearchParams(location.search).get('import')
  const { stare, reincarca } = useCerere<ImportApi[]>(dinAdresa ? null : '/api/importuri?limita=50')
  if (dinAdresa) return { id: dinAdresa, gol: false, eroare: null, reincarca }
  // Without this, a failed list left the screen on "Se încarcă…" for good.
  if (stare.faza === 'eroare') return { id: null, gol: false, eroare: stare.mesaj, reincarca }
  if (stare.faza !== 'gata') return { id: null, gol: false, eroare: null, reincarca }
  const id = stare.date.find((i) => i.stare === 'revizuire')?.id ?? null
  return { id, gol: id === null, eroare: null, reincarca }
}

export default function Revizuire({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Coadă de revizuire · Administrare')
  const { id, gol, eroare, reincarca } = useImportul()

  return (
    <Cadru titlu="Coadă de revizuire" tema={tema} onTema={onTema}>
      {eroare ? (
        <Eroare mesaj={eroare} onReincearca={reincarca} />
      ) : gol ? (
        <div className="gol">
          <p>Niciun import nu așteaptă revizuire.</p>
        </div>
      ) : id ? (
        <Coada id={id} />
      ) : (
        <Incarcare />
      )}
    </Cadru>
  )
}

function Coada({ id }: { id: string }) {
  const { stare: imp, reincarca: reincarcaImport } = useCerere<ImportApi>(`/api/importuri/${id}`)
  const { stare: randuri, reincarca: reincarcaRanduri } = useCerere<RandApi[]>(
    `/api/importuri/${id}/randuri?filtru=nedecise&limita=500`,
  )
  const [coada, setCoada] = useState<RandApi[] | null>(null)

  useEffect(() => {
    if (randuri.faza === 'gata') setCoada(randuri.date)
  }, [randuri])

  if (imp.faza === 'eroare') return <Eroare mesaj={imp.mesaj} onReincearca={reincarcaImport} />
  if (randuri.faza === 'eroare') return <Eroare mesaj={randuri.mesaj} onReincearca={reincarcaRanduri} />
  if (imp.faza !== 'gata' || coada === null) return <Incarcare />

  const scoate = (r: RandApi) => {
    setCoada((c) => c?.filter((x) => x.id !== r.id) ?? null)
    reincarcaImport()
  }
  const amana = (r: RandApi) => setCoada((c) => (c ? [...c.filter((x) => x.id !== r.id), r] : c))

  if (coada.length === 0 || imp.date.stare !== 'revizuire') return <Final imp={imp.date} onSchimbat={reincarcaImport} />
  return (
    <Lucru
      imp={imp.date}
      coada={coada}
      onDecis={scoate}
      onAmanat={amana}
      onCorectat={(r) => setCoada((c) => c?.map((x) => (x.id === r.id ? r : x)) ?? null)}
      onAnulat={reincarcaImport}
    />
  )
}

function Lucru({
  imp,
  coada,
  onDecis,
  onAmanat,
  onCorectat,
  onAnulat,
}: {
  imp: ImportApi
  coada: RandApi[]
  onDecis: (r: RandApi) => void
  onAmanat: (r: RandApi) => void
  onCorectat: (r: RandApi) => void
  onAnulat: () => void
}) {
  const [activ, setActiv] = useState(0)
  const [ales, setAles] = useState<string | null>(null)
  const [eroare, setEroare] = useState<string | null>(null)
  const [ocupat, setOcupat] = useState(false)
  const rand = coada[Math.min(activ, coada.length - 1)]

  // The selection follows the row: the best suggestion starts picked, as the matcher proposes it.
  useEffect(() => {
    setAles(rand?.sugestii[0]?.institutie_id ?? NOUA)
    setEroare(null)
  }, [rand?.id])

  async function decide(decizie: Decizie, extra: { institutie_id?: string; motiv?: string } = {}) {
    if (!rand || ocupat) return
    setOcupat(true)
    setEroare(null)
    try {
      await cere(`/api/importuri/${imp.id}/randuri/${rand.id}/decizie`, { metoda: 'POST', corp: { decizie, ...extra } })
      onDecis(rand)
      setActiv((a) => Math.max(0, Math.min(a, coada.length - 2)))
    } catch (e) {
      setEroare(mesaj(e))
    } finally {
      setOcupat(false)
    }
  }

  const confirma = () => ales && ales !== NOUA && decide('existenta', { institutie_id: ales })

  useEffect(() => {
    function laTasta(e: KeyboardEvent) {
      if (!(e.target instanceof HTMLElement)) return
      if (e.target.closest('input, textarea, select, [contenteditable="true"]')) return
      // Enter belongs to the focused button or link; the shortcut only fires from the page itself.
      if (e.key === 'Enter' && e.target.closest('a, button')) return
      if (e.metaKey || e.ctrlKey || e.altKey) return

      if (e.key === 'ArrowDown') {
        e.preventDefault()
        setActiv((a) => Math.min(a + 1, coada.length - 1))
      } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        setActiv((a) => Math.max(a - 1, 0))
      } else if (e.key === 'Enter') {
        e.preventDefault()
        void confirma()
      } else if (e.key.toLowerCase() === 'n') {
        void decide('noua')
      } else if (e.key.toLowerCase() === 's' && rand) {
        onAmanat(rand)
      } else if (/^[1-9]$/.test(e.key)) {
        const s = rand?.sugestii[Number(e.key) - 1]
        if (s) setAles(s.institutie_id)
      }
    }

    window.addEventListener('keydown', laTasta)
    return () => window.removeEventListener('keydown', laTasta)
  })

  if (!rand) return null
  const v = rand.valori
  const brut = [rand.raion, rand.localitate, rand.denumire_bruta, ...CAMPURI.map((c) => (v[c] ?? '—').toString().replace('.', ','))].join('  ')
  const blocante = rand.probleme.filter((p) => p.blocant)

  return (
    <>
      <p className="banner-atentie" role="status">
        <span aria-hidden="true">!</span>
        <span>
          {acord(coada.length, 'rând din raportul', 'rânduri din raportul')} BAC {imp.sesiune_an}{' '}
          așteaptă decizie. {numar(imp.automate)} au fost potrivite automat.
        </span>
      </p>
      <AnuleazaImport imp={imp} onAnulat={onAnulat} />

      <div className="revizuire">
        <ul className="coada" aria-label="Rânduri de revizuit">
          <li className="coada__cap">
            <span>De revizuit</span>
            <span className="coada__numar">{numar(coada.length)}</span>
          </li>
          {coada.map((r, i) => (
            <li key={r.id}>
              <button
                type="button"
                className="coada__intrare"
                aria-current={r.id === rand.id ? 'true' : undefined}
                onClick={() => setActiv(i)}
              >
                <span className="coada__denumire">{r.denumire_bruta}</span>
                <span className="coada__meta">
                  {r.raion} ·{' '}
                  <span className={r.scor !== null && r.scor >= 0.85 ? 'coada__scor--bun' : undefined}>
                    {r.scor === null ? 'fără candidat' : `${r.scor.toFixed(2)} potrivire`}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>

        <div className="detaliu">
          <section className="panou panou--mic" aria-labelledby="titlu-inregistrare">
            <div className="admin__cap">
              <h2 id="titlu-inregistrare" className="panou__subtitlu">
                Înregistrare din raport
              </h2>
              <span className="admin__meta">
                {imp.document.nume_fisier} · pagina {rand.pagina}, rândul {rand.pozitie}
              </span>
            </div>

            <pre className="brut">{brut}</pre>

            <div className="campuri-parsate">
              <CampParsat eticheta="Raion" valoare={rand.raion.toUpperCase()} />
              <CampParsat eticheta="Localitate" valoare={rand.localitate.toUpperCase()} />
              <CampParsat eticheta="Candidați" valoare={String(v.candidati ?? '—')} />
              <CampParsat eticheta="Nume normalizat" valoare={rand.cheie || '—'} />
            </div>

            {rand.motiv_potrivire && <p className="steag-atentie">Motivul revizuirii: {rand.motiv_potrivire}</p>}
            {blocante.map((p) => (
              <p key={p.cod} className="steag-atentie">
                Blochează publicarea: {p.mesaj}
              </p>
            ))}
            {blocante.length > 0 && <Corectie imp={imp} rand={rand} onCorectat={onCorectat} />}
          </section>

          <section className="detaliu__candidati" aria-labelledby="titlu-candidati">
            <h2 id="titlu-candidati" className="panou__subtitlu">
              Candidați din registru
            </h2>

            {rand.sugestii.map((s, i) => (
              <label key={s.institutie_id} className="candidat" data-ales={ales === s.institutie_id || undefined}>
                <input type="radio" name="candidat" checked={ales === s.institutie_id} onChange={() => setAles(s.institutie_id)} />
                <span className="candidat__info">
                  <span className="candidat__nume">{s.institutie?.denumire ?? s.institutie_id}</span>
                  <span className="admin__meta">
                    {s.institutie?.localitate ?? '—'} · {s.institutie_id}
                  </span>
                </span>
                <span className="candidat__scor">
                  <span className={`candidat__valoare${s.scor >= 0.85 ? ' candidat__valoare--bun' : ''}`}>{s.scor.toFixed(2)}</span>
                  <span className="progres progres--subtire">
                    <span
                      className={`progres__umplere${s.scor >= 0.85 ? ' progres__umplere--pozitiv' : ' progres__umplere--slab'}`}
                      style={{ width: `${s.scor * 100}%` }}
                    />
                  </span>
                  <span className="admin__meta candidat__motiv">{s.motiv}</span>
                </span>
                <span className="candidat__tasta" aria-hidden="true">
                  {i + 1}
                </span>
              </label>
            ))}

            <label className="candidat candidat--noua" data-ales={ales === NOUA || undefined}>
              <input type="radio" name="candidat" checked={ales === NOUA} onChange={() => setAles(NOUA)} />
              <span>
                {rand.sugestii.length === 0
                  ? 'Nicio potrivire găsită — adaug-o în registru ca instituție nouă'
                  : 'Niciuna — este o instituție nouă, adaug-o în registru'}
              </span>
            </label>
          </section>

          {eroare && (
            <p className="steag-atentie" role="alert">
              {eroare}
            </p>
          )}

          <div className="detaliu__actiuni">
            <button type="button" className="buton buton--primar" disabled={!ales || ales === NOUA || ocupat} onClick={() => void confirma()}>
              Confirmă potrivirea
              <kbd className="kbd kbd--pe-brand">Enter</kbd>
            </button>
            <button type="button" className="buton buton--secundar" disabled={ocupat} onClick={() => void decide('noua')}>
              Instituție nouă
              <kbd className="kbd">N</kbd>
            </button>
            <button type="button" className="buton buton--fantoma" onClick={() => onAmanat(rand)}>
              Amână
              <kbd className="kbd">S</kbd>
            </button>
            <Exclude ocupat={ocupat} onExclude={(motiv) => void decide('exclus', { motiv })} />
            <p className="detaliu__scurtaturi">↑ ↓ navighezi · 1–9 alegi candidatul</p>
          </div>
        </div>
      </div>
    </>
  )
}

function Exclude({ ocupat, onExclude }: { ocupat: boolean; onExclude: (motiv: string) => void }) {
  const [deschis, setDeschis] = useState(false)
  if (!deschis) {
    return (
      <button type="button" className="buton buton--fantoma" onClick={() => setDeschis(true)}>
        Exclude rândul
      </button>
    )
  }
  return (
    <form
      className="admin__actiuni"
      onSubmit={(e) => {
        e.preventDefault()
        onExclude(String(new FormData(e.currentTarget).get('motiv') ?? ''))
        setDeschis(false)
      }}
    >
      <label className="formular__camp">
        <span className="sr-only">Motivul excluderii</span>
        <input className="camp" name="motiv" maxLength={1000} placeholder="Motivul excluderii (ex. rând de total)" required autoFocus />
      </label>
      <button type="submit" className="buton buton--secundar buton--mic" disabled={ocupat}>
        Exclude
      </button>
    </form>
  )
}

function Corectie({ imp, rand, onCorectat }: { imp: ImportApi; rand: RandApi; onCorectat: (r: RandApi) => void }) {
  const [eroare, setEroare] = useState<string | null>(null)

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const d = new FormData(e.currentTarget)
    try {
      onCorectat(
        await cere<RandApi>(`/api/importuri/${imp.id}/randuri/${rand.id}/corectii`, {
          metoda: 'POST',
          corp: { camp: d.get('camp'), valoare: String(d.get('valoare')).replace(',', '.'), motiv: d.get('motiv') },
        }),
      )
      setEroare(null)
    } catch (err) {
      setEroare(mesaj(err))
    }
  }

  return (
    <form className="admin__actiuni" onSubmit={laTrimitere} aria-label="Corectează o valoare citită greșit">
      <label className="filtru-admin">
        <span className="sr-only">Câmpul</span>
        <select className="camp camp--select" name="camp">
          {CAMPURI.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </label>
      <label className="formular__camp">
        <span className="sr-only">Valoarea corectă</span>
        <input className="camp" name="valoare" inputMode="decimal" placeholder="valoarea din PDF" required />
      </label>
      <label className="formular__camp">
        <span className="sr-only">Motivul corecției</span>
        <input className="camp" name="motiv" maxLength={1000} placeholder="motivul corecției" required />
      </label>
      <button type="submit" className="buton buton--secundar buton--mic">
        Corectează
      </button>
      {eroare && <p className="steag-atentie">{eroare}</p>}
    </form>
  )
}

function Final({ imp, onSchimbat }: { imp: ImportApi; onSchimbat: () => void }) {
  const { cont } = useCont()
  const [eroare, setEroare] = useState<string | null>(null)
  const [ocupat, setOcupat] = useState(false)

  async function actiune(cale: string) {
    setOcupat(true)
    setEroare(null)
    try {
      await cere(cale, { metoda: 'POST', corp: cale.endsWith('publicare') ? {} : undefined })
      onSchimbat()
    } catch (e) {
      setEroare(mesaj(e))
    } finally {
      setOcupat(false)
    }
  }

  const stare = STARI_IMPORT[imp.stare]
  return (
    <div className="gol">
      <p>
        {imp.stare === 'anulat'
          ? `Importul raportului BAC ${imp.sesiune_an} a fost anulat.`
          : `Toate rândurile din raportul BAC ${imp.sesiune_an} au o decizie.`}{' '}
        Starea importului:{' '}
        <span className={`insigna insigna--${stare.ton}`}>{stare.eticheta}</span>
      </p>
      {imp.probleme_blocante > 0 && <p>{acord(imp.probleme_blocante, 'rând blochează', 'rânduri blochează')} publicarea.</p>}
      {eroare && (
        <p className="steag-atentie" role="alert">
          {eroare}
        </p>
      )}
      {(imp.stare === 'revizuire' || imp.stare === 'pregatit') && <AnuleazaImport imp={imp} onAnulat={onSchimbat} />}
      {imp.stare === 'revizuire' && (
        <button type="button" className="buton buton--primar" disabled={ocupat} onClick={() => void actiune(`/api/importuri/${imp.id}/pregatit`)}>
          {ocupat ? 'Se marchează…' : 'Marchează pregătit de publicare'}
        </button>
      )}
      {imp.stare === 'pregatit' &&
        (cont.rol === 'administrator' ? (
          <button type="button" className="buton buton--primar" disabled={ocupat} onClick={() => void actiune(`/api/importuri/${imp.id}/publicare`)}>
            {/* Publishing writes and switches a whole version; it takes a moment. */}
            {ocupat ? 'Se publică…' : `Publică sesiunea ${imp.sesiune_an}`}
          </button>
        ) : (
          <p className="admin__meta">Publicarea o face un administrator.</p>
        ))}
    </div>
  )
}

/** Takes an unpublished import out of the flow; what only it added to the registry goes too. */
function AnuleazaImport({ imp, onAnulat }: { imp: ImportApi; onAnulat: () => void }) {
  const [deschis, setDeschis] = useState(false)
  const [eroare, setEroare] = useState<string | null>(null)
  const [ocupat, setOcupat] = useState(false)

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    // A second submit would reach an import already cancelled and come back as a 409.
    if (ocupat) return
    setOcupat(true)
    setEroare(null)
    try {
      await cere(`/api/importuri/${imp.id}/anulare`, {
        metoda: 'POST',
        corp: { motiv: new FormData(e.currentTarget).get('motiv') },
      })
      onAnulat()
    } catch (err) {
      setEroare(mesaj(err))
    } finally {
      setOcupat(false)
    }
  }

  if (!deschis) {
    return (
      <div className="admin__actiuni">
        <button type="button" className="buton buton--fantoma buton--mic" onClick={() => setDeschis(true)}>
          Anulează importul
        </button>
      </div>
    )
  }
  return (
    <form className="admin__actiuni" onSubmit={laTrimitere} aria-label="Anulează importul">
      <p className="admin__meta admin__actiuni-nota">
        Importul iese din coadă definitiv. Instituțiile create doar de el și aliasurile învățate din el se șterg; rândurile
        rămân în jurnal.
      </p>
      <label className="formular__camp">
        <span className="sr-only">Motivul anulării</span>
        <input className="camp" name="motiv" maxLength={1000} placeholder="Motivul anulării (ex. raport de test)" required autoFocus />
      </label>
      <button type="submit" className="buton buton--secundar buton--mic" disabled={ocupat}>
        {ocupat ? 'Se anulează…' : 'Anulează definitiv'}
      </button>
      <button type="button" className="buton buton--fantoma buton--mic" disabled={ocupat} onClick={() => setDeschis(false)}>
        Renunță
      </button>
      {eroare && (
        <p className="steag-atentie" role="alert">
          {eroare}
        </p>
      )}
    </form>
  )
}

function CampParsat({ eticheta, valoare }: { eticheta: string; valoare: string }) {
  return (
    <div className="camp-parsat">
      <span className="admin__meta">{eticheta}</span>
      <span className="camp-parsat__valoare">{valoare}</span>
    </div>
  )
}
