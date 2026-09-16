import type { Tema } from '../lib/useTema'

interface Props {
  tema: Tema
  onTema: (t: Tema) => void
}

const NAV = [
  { href: '#licee', eticheta: 'Licee', curent: true },
  { href: '#comparatie', eticheta: 'Comparație', curent: false },
  { href: '#national', eticheta: 'Situația națională', curent: false },
  { href: '#metodologie', eticheta: 'Date și metodologie', curent: false },
]

export default function Antet({ tema, onTema }: Props) {
  return (
    <header className="antet">
      <div className="continut antet__interior">
        <a className="antet__marca" href="#licee">
          eGov4Schools
        </a>

        <nav className="antet__nav" aria-label="Navigare principală">
          {NAV.map((n) => (
            <a
              key={n.href}
              className="antet__link"
              href={n.href}
              aria-current={n.curent ? 'page' : undefined}
            >
              {n.eticheta}
            </a>
          ))}

          <div className="tema" role="group" aria-label="Temă">
            <button
              type="button"
              className="tema__optiune"
              aria-pressed={tema === 'light'}
              aria-label="Temă deschisă"
              onClick={() => onTema('light')}
            >
              {'☼'}
            </button>
            <button
              type="button"
              className="tema__optiune"
              aria-pressed={tema === 'dark'}
              aria-label="Temă închisă"
              onClick={() => onTema('dark')}
            >
              {'☾'}
            </button>
          </div>
        </nav>
      </div>
    </header>
  )
}
