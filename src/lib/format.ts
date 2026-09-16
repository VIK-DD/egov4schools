const nf = new Intl.NumberFormat('ro-MD')

/** 18204 → "18 204" (Intl folosește spațiu îngust; îl normalizăm). */
export function numar(n: number): string {
  return nf.format(n).replace(/ | /g, ' ')
}

/** 8.456 → "8,46" */
export function medie(n: number | null): string {
  if (n === null || Number.isNaN(n)) return '—'
  return n.toFixed(2).replace('.', ',')
}

/** 64.48 → "64,5%" */
export function procent(n: number, zecimale = 1): string {
  return `${n.toFixed(zecimale).replace('.', ',')}%`
}

/** 0.11 → "+0,11"; −0.06 → "−0,06" (minus tipografic, nu cratimă). */
export function diferenta(n: number | null): string {
  if (n === null || Number.isNaN(n)) return '—'
  const s = Math.abs(n).toFixed(2).replace('.', ',')
  if (n > 0) return `+${s}`
  if (n < 0) return `−${s}`
  return s
}

/** Normalizare pentru căutare: fără diacritice, litere mici. */
export function cheieCautare(s: string): string {
  return s
    .replace(/ş/g, 'ș')
    .replace(/ţ/g, 'ț')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .trim()
}
