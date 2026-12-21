import type { CSSProperties } from 'react'

export interface Coloana {
  cheie: string | number
  eticheta: string
  valoare: number
  text: string
  evidentiata?: boolean
}

/**
 * Vertical bars. `baza` is where the axis starts; callers that do not start
 * at zero must say so in the chart caption.
 */
export function GraficColoane({ coloane, baza = 0, eticheta }: { coloane: Coloana[]; baza?: number; eticheta: string }) {
  const max = Math.max(...coloane.map((c) => c.valoare))
  // With nothing above the axis (say, a session with no schools) every bar is empty, not full.
  const inaltime = (v: number) => (max <= baza ? 0 : Math.max(0, (v - baza) / (max - baza)))

  return (
    <ol className="bare" aria-label={eticheta}>
      {coloane.map((c, i) => (
        <li key={c.cheie} className="bare__coloana">
          <span className={`bare__valoare${c.evidentiata ? ' bare__valoare--tare' : ''}`}>
            <span className="sr-only">{c.eticheta}: </span>
            {c.text}
          </span>
          <span
            className={`bare__bara${c.evidentiata ? ' bare__bara--curenta' : ''}`}
            style={{ '--h': inaltime(c.valoare), '--i': i } as CSSProperties}
          />
          <span className="bare__an" aria-hidden="true">
            {c.eticheta}
          </span>
        </li>
      ))}
    </ol>
  )
}

export interface Bara {
  eticheta: string
  valoare: number
  text: string
  /** Optional reference mark, on the same scale as `valoare`. */
  referinta?: number
  textReferinta?: string
}

/** Horizontal bars on a fixed [min, max] scale. */
export function BareOrizontale({ bare, min = 0, max = 10 }: { bare: Bara[]; min?: number; max?: number }) {
  const pozitie = (v: number) => Math.min(1, Math.max(0, (v - min) / (max - min)))

  return (
    <ul className="discipline">
      {bare.map((b, i) => (
        <li key={b.eticheta} className="discipline__rand">
          <span className="discipline__nume">{b.eticheta}</span>
          <span className="discipline__pista" aria-hidden="true">
            <span className="discipline__bara" style={{ '--w': pozitie(b.valoare), '--i': i } as CSSProperties} />
            {b.referinta !== undefined && (
              <span className="discipline__national" style={{ '--x': pozitie(b.referinta) } as CSSProperties} />
            )}
          </span>
          <span className="discipline__medie">
            {b.text}
            {b.textReferinta && <span className="sr-only">, {b.textReferinta}</span>}
          </span>
        </li>
      ))}
    </ul>
  )
}
