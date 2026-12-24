import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { pastreaza } from './comparatie'
import type { Dataset } from './types'
import { ETICHETE_LIMBA, ETICHETE_PROFIL } from './types'

export type StareDate =
  | { faza: 'incarcare' }
  | { faza: 'gata'; date: Dataset }
  | { faza: 'eroare'; mesaj: string }

const Context = createContext<StareDate>({ faza: 'incarcare' })

const esteNumar = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x)

function esteDisciplina(x: unknown): boolean {
  if (typeof x !== 'object' || x === null) return false
  const d = x as Record<string, unknown>
  return typeof d.disciplina === 'string' && esteNumar(d.medie)
}

function esteSesiune(x: unknown): boolean {
  if (typeof x !== 'object' || x === null) return false
  const s = x as Record<string, unknown>
  const numarSauNull = (v: unknown) => v === null || esteNumar(v)
  // Every field a page formats: a string here would reach toFixed and crash the page.
  return (
    [s.an, s.candidati, s.promovati, s.respinsi, s.rataPromovare].every(esteNumar) &&
    [s.mediaExamen, s.mediaLiceu, s.diferenta].every(numarSauNull) &&
    (s.note910 === undefined || esteNumar(s.note910)) &&
    (s.discipline === undefined || (Array.isArray(s.discipline) && s.discipline.every(esteDisciplina)))
  )
}

function esteLiceu(x: unknown): boolean {
  if (typeof x !== 'object' || x === null) return false
  const l = x as Record<string, unknown>
  return (
    [l.id, l.denumire, l.raion, l.localitate].every((v) => typeof v === 'string') &&
    Array.isArray(l.profiluri) &&
    Array.isArray(l.limbi) &&
    Array.isArray(l.sesiuni) &&
    l.sesiuni.every(esteSesiune)
  )
}

/** Checks the shape the pages rely on, so a broken file shows an error instead of crashing a page. */
function esteDataset(x: unknown): x is Dataset {
  if (typeof x !== 'object' || x === null) return false
  const d = x as Record<string, unknown>
  return (
    (d.provenienta === 'demo' || d.provenienta === 'ance') &&
    typeof d.generatLa === 'string' &&
    !Number.isNaN(Date.parse(d.generatLa)) &&
    Array.isArray(d.sesiuni) &&
    d.sesiuni.length > 0 &&
    d.sesiuni.every(esteNumar) &&
    Array.isArray(d.licee) &&
    d.licee.every(esteLiceu)
  )
}

export function DateProvider({ children }: { children: ReactNode }) {
  const [stare, setStare] = useState<StareDate>({ faza: 'incarcare' })

  useEffect(() => {
    const control = new AbortController()
    fetch(`${import.meta.env.BASE_URL}data/licee.json`, { signal: control.signal })
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<unknown>
      })
      .then((brut) => {
        if (!esteDataset(brut)) throw new Error('Fișierul de date are un format neașteptat')
        // A profile or language this build has no label for (added by a newer publication) would
        // print as "undefined" on the school page; it is left out rather than refusing the file.
        for (const l of brut.licee) {
          l.profiluri = l.profiluri.filter((p) => p in ETICHETE_PROFIL)
          l.limbi = l.limbi.filter((x) => x in ETICHETE_LIMBA)
        }
        // A saved comparison can name schools a newer publication no longer has; they would
        // hold slots on every page that nobody can see or free.
        const ids = new Set(brut.licee.map((l) => l.id))
        pastreaza((id) => ids.has(id))
        setStare({ faza: 'gata', date: brut })
      })
      .catch((e: unknown) => {
        if (control.signal.aborted) return
        // The build hint is for developers; visitors only need to know what failed.
        const indiciu = import.meta.env.DEV
          ? ' — rulează "npm run data:build" ca să generezi public/data/licee.json'
          : ''
        setStare({
          faza: 'eroare',
          mesaj: e instanceof Error ? `${e.message}${indiciu}` : 'Eroare necunoscută',
        })
      })
    return () => control.abort()
  }, [])

  return <Context.Provider value={stare}>{children}</Context.Provider>
}

export function useDate(): StareDate {
  return useContext(Context)
}
