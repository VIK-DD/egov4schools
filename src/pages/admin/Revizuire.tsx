import { useEffect, useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { useTitlu } from '../../components/Pagina'
import { DE_REVIZUIT, ULTIMUL_IMPORT, type RandRevizuire } from '../../lib/admin/demo'
import { numar } from '../../lib/format'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

type Decizie = 'confirmat' | 'nou' | 'amanat'

interface Luata {
  rand: RandRevizuire
  pozitie: number
  decizie: Decizie
}

const NOUA = 'noua'

export default function Revizuire({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Coadă de revizuire · Administrare')

  const [coada, setCoada] = useState(DE_REVIZUIT)
  const [activ, setActiv] = useState(0)
  const [ales, setAles] = useState<string | null>(null)
  const [istoric, setIstoric] = useState<Luata[]>([])

  const rand = coada[Math.min(activ, coada.length - 1)]

  // The selection follows the row: the best candidate starts picked, as the pipeline proposes it.
  useEffect(() => {
    setAles(rand?.candidati[0]?.id ?? NOUA)
  }, [rand?.id])

  function decide(decizie: Decizie) {
    if (!rand) return
    const pozitie = coada.indexOf(rand)
    setIstoric((i) => [...i, { rand, pozitie, decizie }])
    setCoada((c) => c.filter((x) => x.id !== rand.id))
    setActiv((a) => Math.max(0, Math.min(a, coada.length - 2)))
  }

  function anuleaza() {
    const ultima = istoric.at(-1)
    if (!ultima) return
    setIstoric((i) => i.slice(0, -1))
    setCoada((c) => {
      const copie = [...c]
      copie.splice(ultima.pozitie, 0, ultima.rand)
      return copie
    })
    setActiv(ultima.pozitie)
  }

  useEffect(() => {
    function laTasta(e: KeyboardEvent) {
      if (!(e.target instanceof HTMLElement)) return
      if (e.target.closest('input, textarea, select, [contenteditable="true"]')) return
      // Enter belongs to the focused button or link; the shortcut only fires from the page itself.
      if (e.key === 'Enter' && e.target.closest('a, button')) return

      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') {
        e.preventDefault()
        anuleaza()
        return
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return

      if (e.key === 'ArrowDown') {
        e.preventDefault()
        setActiv((a) => Math.min(a + 1, coada.length - 1))
      } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        setActiv((a) => Math.max(a - 1, 0))
      } else if (e.key === 'Enter' && ales && ales !== NOUA) {
        e.preventDefault()
        decide('confirmat')
      } else if (e.key.toLowerCase() === 'n') {
        decide('nou')
      } else if (e.key.toLowerCase() === 's') {
        decide('amanat')
      } else if (/^[1-9]$/.test(e.key)) {
        const c = rand?.candidati[Number(e.key) - 1]
        if (c) setAles(c.id)
      }
    }

    window.addEventListener('keydown', laTasta)
    return () => window.removeEventListener('keydown', laTasta)
  })

  const total = ULTIMUL_IMPORT.randuri.automate + ULTIMUL_IMPORT.randuri.revizuire

  if (coada.length === 0) {
    return (
      <Cadru titlu="Coadă de revizuire" tema={tema} onTema={onTema}>
        <div className="gol">
          <p>Coada este goală — toate rândurile din raport au primit o decizie.</p>
          {istoric.length > 0 && (
            <button type="button" className="buton buton--secundar" onClick={anuleaza}>
              Anulează ultima decizie
            </button>
          )}
        </div>
      </Cadru>
    )
  }

  return (
    <Cadru titlu="Coadă de revizuire" tema={tema} onTema={onTema}>
      <p className="banner-atentie" role="status">
        <span aria-hidden="true">!</span>
        <span>
          {acord(coada.length, 'liceu din raportul', 'licee din raportul')} BAC {ULTIMUL_IMPORT.sesiune} nu{' '}
          {coada.length === 1 ? 'a putut fi potrivit' : 'au putut fi potrivite'} automat.{' '}
          {numar(total - coada.length)} au fost potrivite fără intervenție.
        </span>
      </p>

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
                aria-current={r.id === rand?.id ? 'true' : undefined}
                onClick={() => setActiv(i)}
              >
                <span className="coada__denumire">{r.denumireBruta}</span>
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
                {ULTIMUL_IMPORT.fisier} · rândul {rand.rand}
              </span>
            </div>

            <pre className="brut">{rand.brut}</pre>

            <div className="campuri-parsate">
              <CampParsat eticheta="Raion" valoare={rand.raion.toUpperCase()} />
              <CampParsat eticheta="Localitate" valoare={rand.localitate.toUpperCase()} />
              <CampParsat eticheta="Tip" valoare={rand.tip} />
              <CampParsat eticheta="Nume normalizat" valoare={rand.numeNormalizat} />
            </div>

            <p className="steag-atentie">Motivul revizuirii: {rand.motiv}</p>
          </section>

          <section className="detaliu__candidati" aria-labelledby="titlu-candidati">
            <h2 id="titlu-candidati" className="panou__subtitlu">
              Candidați din registru
            </h2>

            {rand.candidati.map((c, i) => (
              <label key={c.id} className="candidat" data-ales={ales === c.id || undefined}>
                <input type="radio" name="candidat" checked={ales === c.id} onChange={() => setAles(c.id)} />
                <span className="candidat__info">
                  <span className="candidat__nume">{c.denumire}</span>
                  <span className="admin__meta">
                    {c.locatie} · {acord(c.nrSesiuni, 'sesiune', 'sesiuni')} ·{' '}
                    {acord(c.candidati, 'candidat', 'candidați')}
                  </span>
                  <span className="admin__meta">Sesiuni în registru: {c.sesiuni}</span>
                </span>
                <span className="candidat__scor">
                  <span className={`candidat__valoare${c.scor >= 0.85 ? ' candidat__valoare--bun' : ''}`}>
                    {c.scor.toFixed(2)}
                  </span>
                  <span className="progres progres--subtire">
                    <span
                      className={`progres__umplere${c.scor >= 0.85 ? ' progres__umplere--pozitiv' : ' progres__umplere--slab'}`}
                      style={{ width: `${c.scor * 100}%` }}
                    />
                  </span>
                  <span className="admin__meta candidat__motiv">{c.motiv}</span>
                </span>
                <span className="candidat__tasta" aria-hidden="true">
                  {i + 1}
                </span>
              </label>
            ))}

            <label className="candidat candidat--noua" data-ales={ales === NOUA || undefined}>
              <input type="radio" name="candidat" checked={ales === NOUA} onChange={() => setAles(NOUA)} />
              <span>
                {rand.candidati.length === 0
                  ? 'Nicio potrivire găsită — adaug-o în registru ca instituție nouă'
                  : 'Niciuna — este o instituție nouă, adaug-o în registru'}
              </span>
            </label>
          </section>

          <div className="detaliu__actiuni">
            <button
              type="button"
              className="buton buton--primar"
              disabled={!ales || ales === NOUA}
              onClick={() => decide('confirmat')}
            >
              Confirmă potrivirea
              <kbd className="kbd kbd--pe-brand">Enter</kbd>
            </button>
            <button type="button" className="buton buton--secundar" onClick={() => decide('nou')}>
              Instituție nouă
              <kbd className="kbd">N</kbd>
            </button>
            <button type="button" className="buton buton--fantoma" onClick={() => decide('amanat')}>
              Amână
              <kbd className="kbd">S</kbd>
            </button>
            <p className="detaliu__scurtaturi">
              ↑ ↓ navighezi · 1–9 alegi candidatul ·{' '}
              <button type="button" className="detaliu__anuleaza" onClick={anuleaza} disabled={!istoric.length}>
                Ctrl+Z anulezi ultima decizie
              </button>
            </p>
          </div>
        </div>
      </div>
    </Cadru>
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
