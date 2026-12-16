import { useEffect, useState, type MouseEvent, type ReactNode } from 'react'
import { useCerere, type PanouApi } from '../../lib/admin/api'
import { Legatura, cuTranzitie, useRuta, type Ruta } from '../../lib/router'
import type { Tema } from '../../lib/useTema'
import { useCont } from './Poarta'

interface Intrare {
  la?: string
  semn: string
  eticheta: string
  activ?: (r: Ruta) => boolean
  insigna?: number
}

const ROLURI = { operator: 'Operator', administrator: 'Administrator' } as const

const nav = (deRevizuit?: number): Intrare[] => [
  { la: '/admin', semn: '◧', eticheta: 'Panou', activ: (r) => r.nume === 'admin' },
  { la: '/admin/import', semn: '↧', eticheta: 'Import date', activ: (r) => r.nume === 'admin-import' },
  {
    la: '/admin/revizuire',
    semn: '⇄',
    eticheta: 'Coadă de revizuire',
    activ: (r) => r.nume === 'admin-revizuire',
    insigna: deRevizuit || undefined,
  },
  { la: '/admin/institutii', semn: '▤', eticheta: 'Instituții', activ: (r) => r.nume === 'admin-institutii' },
  { la: '/admin/documente', semn: '🗎', eticheta: 'Documente', activ: (r) => r.nume === 'admin-documente' },
  { la: '/admin/publicari', semn: '⇪', eticheta: 'Publicări', activ: (r) => r.nume === 'admin-publicari' },
  { la: '/admin/jurnal', semn: '◷', eticheta: 'Jurnal activitate', activ: (r) => r.nume === 'admin-jurnal' },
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
  const { cont, iesire } = useCont()
  const { stare: panou } = useCerere<PanouApi>('/api/panou')
  const sumar = panou.faza === 'gata' ? panou.date : null
  const sesiune = sumar?.ultimul_import?.sesiune_an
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
          {nav(sumar?.randuri_nedecise).map((n) =>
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
            <span className="admin__utilizator-nume">{cont.nume}</span>
            <span className="admin__utilizator-rol">{ROLURI[cont.rol]}</span>
          </span>
          <button type="button" className="buton buton--fantoma buton--mic" onClick={() => void iesire()}>
            Ieși
          </button>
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

          {sesiune !== undefined && <span className="admin__sesiune">sesiunea {sesiune}</span>}
        </header>

        <main className="admin__principal">{children}</main>
      </div>
    </div>
  )
}
