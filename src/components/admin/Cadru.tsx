import { useEffect, useState, type MouseEvent, type ReactNode } from 'react'
import { OPERATOR, PANOU } from '../../lib/admin/demo'
import { Legatura, cuTranzitie, useRuta, type Ruta } from '../../lib/router'
import type { Tema } from '../../lib/useTema'

interface Intrare {
  la?: string
  semn: string
  eticheta: string
  activ?: (r: Ruta) => boolean
  insigna?: number
}

const NAV: Intrare[] = [
  { la: '/admin', semn: '◧', eticheta: 'Panou', activ: (r) => r.nume === 'admin' },
  { la: '/admin/import', semn: '↧', eticheta: 'Import date', activ: (r) => r.nume === 'admin-import' },
  {
    la: '/admin/revizuire',
    semn: '⇄',
    eticheta: 'Coadă de revizuire',
    activ: (r) => r.nume === 'admin-revizuire',
    insigna: PANOU.revizuire,
  },
  { semn: '▤', eticheta: 'Instituții' },
  { la: '/admin/documente', semn: '🗎', eticheta: 'Documente', activ: (r) => r.nume === 'admin-documente' },
  { semn: '◷', eticheta: 'Jurnal activitate' },
]

interface Props {
  titlu: string
  tema: Tema
  onTema: (t: Tema) => void
  actiuni?: ReactNode
  children: ReactNode
}

export default function Cadru({ titlu, tema, onTema, actiuni, children }: Props) {
  const { ruta } = useRuta()
  const [meniu, setMeniu] = useState(false)

  useEffect(() => setMeniu(false), [ruta])

  function schimbaTema(t: Tema, e: MouseEvent<HTMLButtonElement>) {
    if (t === tema) return
    const r = e.currentTarget.getBoundingClientRect()
    cuTranzitie(() => onTema(t), 'tema', { x: r.left + r.width / 2, y: r.top + r.height / 2 })
  }

  return (
    <div className="admin">
      <aside className="admin__lateral" data-deschis={meniu || undefined}>
        <Legatura className="admin__marca" la="/admin">
          <span className="admin__marca-nume">eGov4Schools</span>
          <span className="admin__marca-rol">Administrare</span>
        </Legatura>

        <nav className="admin__nav" aria-label="Secțiuni de administrare">
          {NAV.map((n) =>
            n.la ? (
              <Legatura
                key={n.eticheta}
                className="admin__link"
                la={n.la}
                aria-current={n.activ?.(ruta) ? 'page' : undefined}
              >
                <span className="admin__semn" aria-hidden="true">
                  {n.semn}
                </span>
                {n.eticheta}
                {n.insigna !== undefined && <span className="admin__insigna">{n.insigna}</span>}
              </Legatura>
            ) : (
              <span key={n.eticheta} className="admin__link admin__link--inactiv" aria-disabled="true">
                <span className="admin__semn" aria-hidden="true">
                  {n.semn}
                </span>
                {n.eticheta}
                <span className="admin__curand">în curând</span>
              </span>
            ),
          )}
        </nav>

        <div className="admin__utilizator">
          <span className="admin__avatar" aria-hidden="true" />
          <span className="admin__utilizator-text">
            <span className="admin__utilizator-nume">{OPERATOR.nume}</span>
            <span className="admin__utilizator-rol">{OPERATOR.directie}</span>
          </span>
        </div>
      </aside>

      <div className="admin__continut">
        <header className="admin__topbar">
          <button
            type="button"
            className="admin__meniu"
            aria-expanded={meniu}
            onClick={() => setMeniu((m) => !m)}
          >
            <span className="antet__meniu-linie" aria-hidden="true" />
            <span className="sr-only">{meniu ? 'Închide meniul' : 'Deschide meniul'}</span>
          </button>

          <h1 className="admin__titlu">{titlu}</h1>

          {actiuni}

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

          <span className="admin__sesiune">sesiunea {PANOU.sesiune}</span>
        </header>

        <main className="admin__principal">{children}</main>
      </div>
    </div>
  )
}
