import { numar } from './format'
import type { Dataset, Liceu, Sesiune } from './types'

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
  // Only sessions with an exam average weigh in it; a school where nobody passed has none.
  let candidatiMedie = 0
  let sumaDif = 0
  let candidatiDif = 0

  for (const s of sesiuni) {
    candidati += s.candidati
    promovati += s.promovati
    if (s.mediaExamen !== null) {
      sumaMedii += s.mediaExamen * s.candidati
      candidatiMedie += s.candidati
    }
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
    mediaExamen: candidatiMedie ? sumaMedii / candidatiMedie : 0,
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

/**
 * Institutions ranked by exam average in one session. A school's latest session can be
 * older than `an` (it closed, or missed a report), and one without an average has no place
 * in a ranking by it, so both are left out.
 */
export function clasament(licee: Liceu[], an: number): { liceu: Liceu; sesiune: Sesiune }[] {
  return licee
    .flatMap((liceu) => {
      const sesiune = liceu.sesiuni.find((s) => s.an === an)
      return sesiune && sesiune.mediaExamen !== null ? [{ liceu, sesiune }] : []
    })
    .sort(
      (a, b) =>
        (b.sesiune.mediaExamen ?? 0) - (a.sesiune.mediaExamen ?? 0) ||
        // Equal averages keep a fixed order, so a ranking reads the same on every visit.
        a.liceu.denumire.localeCompare(b.liceu.denumire, 'ro', { numeric: true }),
    )
}

/** Candidate-weighted national average per subject for one session. */
export function mediiPeDiscipline(date: Dataset, an: number): Map<string, number> {
  const sume = new Map<string, { suma: number; ponderi: number }>()
  for (const l of date.licee) {
    const s = l.sesiuni.find((x) => x.an === an)
    // A session with no candidates has no weight; letting it in would divide by zero.
    if (!s?.discipline || s.candidati === 0) continue
    for (const d of s.discipline) {
      const acum = sume.get(d.disciplina) ?? { suma: 0, ponderi: 0 }
      acum.suma += d.medie * s.candidati
      acum.ponderi += s.candidati
      sume.set(d.disciplina, acum)
    }
  }
  return new Map([...sume].map(([nume, { suma, ponderi }]) => [nume, suma / ponderi]))
}

/** 1-based national rank by exam average in a session; ties share the better rank. */
export function locInClasament(date: Dataset, id: string, an: number): { loc: number; din: number } | null {
  const medii = date.licee.flatMap((l) => {
    const s = l.sesiuni.find((x) => x.an === an)
    // Ranked on the average as printed (two decimals): two schools both shown at 7,35 share a place.
    return s && s.mediaExamen !== null ? [{ id: l.id, medie: Math.round(s.mediaExamen * 100) }] : []
  })
  // Without an exam average a school has no place in a ranking by it.
  const proprie = medii.find((m) => m.id === id)
  if (!proprie) return null
  return { loc: medii.filter((m) => m.medie > proprie.medie).length + 1, din: medii.length }
}

/** Romanian numeral agreement: 1 liceu, 19 licee, 20 de licee, 101 licee. */
export function acord(n: number, singular: string, plural: string): string {
  if (n === 1) return `1 ${singular}`
  const rest = n % 100
  const cuDe = rest === 0 ? n > 0 : rest >= 20
  return `${numar(n)} ${cuDe ? 'de ' : ''}${plural}`
}
