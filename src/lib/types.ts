export type Profil = 'real' | 'umanist' | 'arte' | 'sport'
export type Limba = 'romana' | 'rusa'

export interface Sesiune {
  /** Anul sesiunii de bacalaureat. */
  an: number
  candidati: number
  promovati: number
  respinsi: number
  /** Procent, 0–100. */
  rataPromovare: number
  /** null când n-a promovat nimeni: ANCE lasă celula goală, iar noi nu inventăm o valoare. */
  mediaExamen: number | null
  /** Media pe anii de liceu, dacă raportul o conține. */
  mediaLiceu: number | null
  /** mediaExamen − mediaLiceu. Indicator de inflație a notelor. */
  diferenta: number | null
  /** Media pe fiecare probă, dacă raportul o conține. */
  discipline?: Disciplina[]
  /** Procentul candidaților cu media 9 sau 10, dacă raportul îl conține. */
  note910?: number
}

export interface Disciplina {
  disciplina: string
  medie: number
}

export interface Liceu {
  /** Identificator stabil, generat de pipeline. Nu se schimbă între sesiuni. */
  id: string
  denumire: string
  raion: string
  localitate: string
  profiluri: Profil[]
  limbi: Limba[]
  sesiuni: Sesiune[]
}

export interface Dataset {
  /** "demo" cât timp datele nu vin din rapoarte reale. */
  provenienta: 'demo' | 'ance'
  generatLa: string
  sesiuni: number[]
  note: string
  licee: Liceu[]
}

/** Sesiunea cea mai recentă a unui liceu. */
export function ultimaSesiune(l: Liceu): Sesiune | undefined {
  return l.sesiuni.reduce<Sesiune | undefined>(
    (best, s) => (!best || s.an > best.an ? s : best),
    undefined,
  )
}

/** "Ialoveni" for a municipality's own school, "Costești, Ialoveni" otherwise. */
export function undeEste(l: Liceu, separator = ', '): string {
  return l.localitate === l.raion ? l.raion : `${l.localitate}${separator}${l.raion}`
}

export const ETICHETE_PROFIL: Record<Profil, string> = {
  real: 'Real',
  umanist: 'Umanist',
  arte: 'Arte',
  sport: 'Sport',
}

export const ETICHETE_LIMBA: Record<Limba, string> = {
  romana: 'Română',
  rusa: 'Rusă',
}
