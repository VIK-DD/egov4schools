import type { Dataset, Liceu, Sesiune } from './types'
import { ultimaSesiune } from './types'

export interface Agregat {
  an: number
  licee: number
  candidati: number
  promovati: number
  /** Procent, 0–100, ponderat cu numărul de candidați. */
  rataPromovare: number
  /** Ponderată cu numărul de candidați. */
  mediaExamen: number
  /** Ponderată cu numărul de candidați; null dacă niciun liceu nu are media pe anii de liceu. */
  diferenta: number | null
}

export function agregaSesiuni(sesiuni: Sesiune[], an: number): Agregat {
  let candidati = 0
  let promovati = 0
  let sumaMedii = 0
  let sumaDif = 0
  let candidatiDif = 0

  for (const s of sesiuni) {
    candidati += s.candidati
    promovati += s.promovati
    sumaMedii += s.mediaExamen * s.candidati
    if (s.diferenta !== null) {
      sumaDif += s.diferenta * s.candidati
      candidatiDif += s.candidati
    }
  }

  return {
    an,
    licee: sesiuni.length,
    candidati,
    promovati,
    rataPromovare: candidati ? (promovati / candidati) * 100 : 0,
    mediaExamen: candidati ? sumaMedii / candidati : 0,
    diferenta: candidatiDif ? sumaDif / candidatiDif : null,
  }
}

export function agregatNational(date: Dataset, an: number): Agregat {
  const sesiuni = date.licee.flatMap((l) => l.sesiuni.filter((s) => s.an === an))
  return agregaSesiuni(sesiuni, an)
}

export function evolutieNationala(date: Dataset): Agregat[] {
  return [...date.sesiuni].sort((a, b) => a - b).map((an) => agregatNational(date, an))
}

export interface Raion {
  nume: string
  licee: Liceu[]
}

export function raioane(date: Dataset): Raion[] {
  const grupe = new Map<string, Liceu[]>()
  for (const l of date.licee) {
    const lista = grupe.get(l.raion)
    if (lista) lista.push(l)
    else grupe.set(l.raion, [l])
  }
  return [...grupe]
    .map(([nume, licee]) => ({ nume, licee }))
    .sort((a, b) => b.licee.length - a.licee.length || a.nume.localeCompare(b.nume, 'ro'))
}

export function ultimulAn(date: Dataset): number {
  return Math.max(...date.sesiuni)
}

/** Institutions ranked by exam average in their latest session. */
export function clasament(licee: Liceu[]): Liceu[] {
  return [...licee].sort(
    (a, b) => (ultimaSesiune(b)?.mediaExamen ?? 0) - (ultimaSesiune(a)?.mediaExamen ?? 0),
  )
}

/** Romanian numeral agreement: 1 liceu, 19 licee, 20 de licee, 101 licee. */
export function acord(n: number, singular: string, plural: string): string {
  if (n === 1) return `1 ${singular}`
  const rest = n % 100
  const cuDe = rest === 0 ? n > 0 : rest >= 20
  return `${n} ${cuDe ? 'de ' : ''}${plural}`
}
