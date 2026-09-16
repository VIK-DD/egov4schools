import { useEffect, type ReactNode } from 'react'
import { useDate } from '../lib/date'
import { Legatura } from '../lib/router'
import type { Dataset } from '../lib/types'

const SITE = 'eGov4Schools'

export function useTitlu(titlu: string | null) {
  useEffect(() => {
    document.title = titlu ? `${titlu} · ${SITE}` : `${SITE} — compară liceele din Republica Moldova`
  }, [titlu])
}

export interface Firimitura {
  eticheta: string
  la?: string
}

interface TitluProps {
  fir: Firimitura[]
  titlu: ReactNode
  sub?: ReactNode
  actiuni?: ReactNode
}

export function TitluPagina({ fir, titlu, sub, actiuni }: TitluProps) {
  return (
    <div className="titlu">
      <div className="continut titlu__interior">
        <div className="titlu__text">
          <nav aria-label="Poziția în site">
            <ol className="titlu__fir">
              <li>
                <Legatura la="/">Acasă</Legatura>
              </li>
              {fir.map((f) => (
                <li key={f.eticheta}>
                  {f.la ? <Legatura la={f.la}>{f.eticheta}</Legatura> : <span aria-current="page">{f.eticheta}</span>}
                </li>
              ))}
            </ol>
          </nav>
          <h1 className="titlu__h1">{titlu}</h1>
          {sub && <p className="titlu__sub">{sub}</p>}
        </div>
        {actiuni && <div className="titlu__actiuni">{actiuni}</div>}
      </div>
    </div>
  )
}

/** Renders children once the dataset is loaded; shows loading and error states otherwise. */
export function CuDate({ children }: { children: (date: Dataset) => ReactNode }) {
  const stare = useDate()

  if (stare.faza === 'incarcare') {
    return (
      <div className="continut stare" role="status">
        <span className="stare__spinner" aria-hidden="true" />
        Se încarcă datele…
      </div>
    )
  }

  if (stare.faza === 'eroare') {
    return (
      <div className="continut stare" role="alert">
        <h1 className="titlu__h1">Datele nu au putut fi încărcate</h1>
        <p className="titlu__sub">{stare.mesaj}</p>
      </div>
    )
  }

  return <>{children(stare.date)}</>
}
