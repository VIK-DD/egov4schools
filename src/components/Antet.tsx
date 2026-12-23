import { useEffect, useRef, useState, type MouseEvent } from 'react'
import { Legatura, cuTranzitie, useRuta, type Ruta } from '../lib/router'
import type { Tema } from '../lib/useTema'

interface Props {
  tema: Tema
  onTema: (t: Tema) => void
}

const NAV: { la: string; eticheta: string; activ: (r: Ruta) => boolean }[] = [
  { la: '/licee', eticheta: 'Licee', activ: (r) => r.nume === 'licee' || r.nume === 'liceu' },
  { la: '/comparatie', eticheta: 'Comparație', activ: (r) => r.nume === 'comparatie' },
  { la: '/national', eticheta: 'Date deschise', activ: (r) => r.nume === 'national' },
  { la: '/metodologie', eticheta: 'Despre', activ: (r) => r.nume === 'metodologie' },
]

export default function Antet({ tema, onTema }: Props) {
  const { ruta } = useRuta()
  const [meniu, setMeniu] = useState(false)

  const buton = useRef<HTMLButtonElement>(null)

  useEffect(() => setMeniu(false), [ruta])

  // The open menu covers the page on small screens; Escape closes it and returns to its button.
  useEffect(() => {
    if (!meniu) return
    function laTasta(e: KeyboardEvent) {
      if (e.key !== 'Escape') return
      setMeniu(false)
      buton.current?.focus()
    }
    document.addEventListener('keydown', laTasta)
    return () => document.removeEventListener('keydown', laTasta)
  }, [meniu])

  function schimbaTema(t: Tema, e: MouseEvent<HTMLButtonElement>) {
    if (t === tema) return
    const r = e.currentTarget.getBoundingClientRect()
    cuTranzitie(() => onTema(t), 'tema', { x: r.left + r.width / 2, y: r.top + r.height / 2 })
  }

  return (
    <header className="antet">
      <div className="continut antet__interior">
        <Legatura className="antet__marca" la="/">
          eGov4Schools
        </Legatura>

        <button
          ref={buton}
          type="button"
          className="antet__meniu"
          aria-expanded={meniu}
          aria-controls="antet-zona"
          onClick={() => setMeniu((m) => !m)}
        >
          <span className="antet__meniu-linie" aria-hidden="true" />
          <span className="sr-only">{meniu ? 'Închide meniul' : 'Deschide meniul'}</span>
        </button>

        <div id="antet-zona" className="antet__zona" data-deschis={meniu || undefined}>
          <nav className="antet__nav" aria-label="Navigare principală">
            {NAV.map((n) => (
              <Legatura
                key={n.la}
                className="antet__link"
                la={n.la}
                aria-current={n.activ(ruta) ? 'page' : undefined}
              >
                {n.eticheta}
              </Legatura>
            ))}
          </nav>

          <div className="tema" role="group" aria-label="Temă" data-tema={tema}>
            <span className="tema__indicator" aria-hidden="true" />
            <button
              type="button"
              className="tema__optiune"
              aria-pressed={tema === 'light'}
              aria-label="Temă deschisă"
              onClick={(e) => schimbaTema('light', e)}
            >
              ☼
            </button>
            <button
              type="button"
              className="tema__optiune"
              aria-pressed={tema === 'dark'}
              aria-label="Temă închisă"
              onClick={(e) => schimbaTema('dark', e)}
            >
              ☾
            </button>
          </div>

          <Legatura className="buton buton--primar" la="/licee">
            Compară licee
          </Legatura>
        </div>
      </div>
    </header>
  )
}
