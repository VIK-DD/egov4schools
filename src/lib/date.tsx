import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { Dataset } from './types'

export type StareDate =
  | { faza: 'incarcare' }
  | { faza: 'gata'; date: Dataset }
  | { faza: 'eroare'; mesaj: string }

const Context = createContext<StareDate>({ faza: 'incarcare' })

export function DateProvider({ children }: { children: ReactNode }) {
  const [stare, setStare] = useState<StareDate>({ faza: 'incarcare' })

  useEffect(() => {
    const control = new AbortController()
    fetch(`${import.meta.env.BASE_URL}data/licee.json`, { signal: control.signal })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<Dataset>
      })
      .then((date) => setStare({ faza: 'gata', date }))
      .catch((e: unknown) => {
        if (control.signal.aborted) return
        setStare({
          faza: 'eroare',
          mesaj:
            e instanceof Error
              ? `${e.message} — rulează "npm run data:build" ca să generezi public/data/licee.json`
              : 'Eroare necunoscută',
        })
      })
    return () => control.abort()
  }, [])

  return <Context.Provider value={stare}>{children}</Context.Provider>
}

export function useDate(): StareDate {
  return useContext(Context)
}
