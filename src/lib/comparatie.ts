import { useSyncExternalStore } from 'react'

export const MAX_COMPARATIE = 3

const CHEIE = 'egov4schools:comparatie'
const ascultatori = new Set<() => void>()

function citeste(): string[] {
  try {
    const brut: unknown = JSON.parse(localStorage.getItem(CHEIE) ?? '[]')
    return Array.isArray(brut)
      ? brut.filter((x): x is string => typeof x === 'string').slice(0, MAX_COMPARATIE)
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
  scrie(ids.slice(0, MAX_COMPARATIE))
}

export function goleste() {
  scrie([])
}
