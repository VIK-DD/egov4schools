import { useSyncExternalStore } from 'react'

export const MAX_COMPARATIE = 3

const CHEIE = 'egov4schools:comparatie'
const ascultatori = new Set<() => void>()

function citeste(): string[] {
  try {
    const brut: unknown = JSON.parse(localStorage.getItem(CHEIE) ?? '[]')
    return Array.isArray(brut)
      ? [...new Set(brut.filter((x): x is string => typeof x === 'string'))].slice(0, MAX_COMPARATIE)
      : []
  } catch {
    return []
  }
}

let selectie = citeste()

function anunta() {
  ascultatori.forEach((f) => f())
}

function scrie(urmatoare: string[]) {
  selectie = urmatoare
  try {
    localStorage.setItem(CHEIE, JSON.stringify(urmatoare))
  } catch {
    // selection still works for this tab
  }
  anunta()
}

window.addEventListener('storage', (e) => {
  if (e.key !== CHEIE) return
  selectie = citeste()
  anunta()
})

function aboneaza(f: () => void) {
  ascultatori.add(f)
  return () => {
    ascultatori.delete(f)
  }
}

export function useSelectie(): string[] {
  return useSyncExternalStore(aboneaza, () => selectie)
}

export function comuta(id: string) {
  if (selectie.includes(id)) scrie(selectie.filter((x) => x !== id))
  else if (selectie.length < MAX_COMPARATIE) scrie([...selectie, id])
}

export function elimina(id: string) {
  scrie(selectie.filter((x) => x !== id))
}

export function inlocuieste(ids: string[]) {
  // A hand-edited link can repeat an id; each school takes one slot.
  scrie([...new Set(ids)].slice(0, MAX_COMPARATIE))
}

/** Drops ids the dataset no longer has, so they do not hold slots nobody can see or free. */
export function pastreaza(exista: (id: string) => boolean) {
  const valide = selectie.filter(exista)
  if (valide.length !== selectie.length) scrie(valide)
}

export function goleste() {
  scrie([])
}
