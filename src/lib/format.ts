/**
 * 18204 → "18 204", with a no-break space. Built by hand because browsers
 * disagree on the ro-MD group separator (some emit a dot).
 */
export function numar(n: number): string {
  const [intreg, zecimal] = String(Math.abs(n)).split('.')
  const grupat = intreg.replace(/\B(?=(\d{3})+(?!\d))/g, ' ')
  return `${n < 0 ? '−' : ''}${grupat}${zecimal ? `,${zecimal}` : ''}`
}

/** 8.456 → "8,46" */
export function medie(n: number | null): string {
  if (n === null || Number.isNaN(n)) return '—'
  return n.toFixed(2).replace('.', ',')
}

/** 64.48 → "64,5%" */
export function procent(n: number, zecimale = 1): string {
  // A rate over zero candidates is NaN; like a missing average, it reads as a dash.
  if (!Number.isFinite(n)) return '—'
  return `${n.toFixed(zecimale).replace('.', ',')}%`
}

/** 0.11 → "+0,11"; −0.06 → "−0,06" (minus tipografic, nu cratimă). */
export function diferenta(n: number | null): string {
  if (n === null || Number.isNaN(n)) return '—'
  // Sign the value as shown: 0.004 rounds to "0,00", which is neither more nor less.
  const rotunjit = Math.round(n * 100) / 100
  const s = Math.abs(rotunjit).toFixed(2).replace('.', ',')
  if (rotunjit > 0) return `+${s}`
  if (rotunjit < 0) return `−${s}`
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
