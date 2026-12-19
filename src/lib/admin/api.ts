/**
 * The admin panel's only way to the backend. Same origin, so the HttpOnly session cookie
 * travels by itself; problem+json errors become EroareApi with the Romanian `detail`.
 */
import { useCallback, useEffect, useState } from 'react'

export type Rol = 'operator' | 'administrator'
export type StareImport =
  | 'incarcat' | 'extragere' | 'eroare' | 'revizuire' | 'pregatit' | 'publicat' | 'inlocuit' | 'retras' | 'anulat'
export type Decizie = 'existenta' | 'noua' | 'exclus'

export interface Cont {
  email: string
  nume: string
  rol: Rol
}

export interface ImportApi {
  id: string
  sesiune_an: number
  stare: StareImport
  mesaj_eroare: string | null
  creat_la: string
  actualizat_la: string
  randuri: number
  probleme_blocante: number
  avertismente: number
  automate: number
  nedecise: number
  excluse: number
  document: { nume_fisier: string; sha256: string; dimensiune: number; url_sursa: string; descarcat_la: string }
}

export interface InstitutieScurta {
  id: string
  denumire: string
  localitate: string
}

export interface Problema {
  cod: string
  mesaj: string
  blocant: boolean
}

export interface RandApi {
  id: number
  pagina: number
  pozitie: number
  raion: string
  localitate: string
  denumire_bruta: string
  cheie: string
  valori: Record<string, number | null>
  probleme: Problema[]
  propunere: 'auto' | 'revizuire' | 'noua'
  scor: number | null
  motiv_potrivire: string | null
  sugestii: { institutie_id: string; scor: number; motiv: string; institutie: InstitutieScurta | null }[]
  decizie: Decizie | null
  institutie: InstitutieScurta | null
  decis_automat: boolean
}

export interface PanouApi {
  institutii: number
  sesiuni_publicate: number[]
  importuri_in_revizuire: number
  randuri_nedecise: number
  versiune_live: number | null
  ultimul_import: ImportApi | null
}

export interface ContApi {
  email: string
  nume: string
  rol: Rol
  activ: boolean
  blocat: boolean
  blocat_pana_la: string | null
  creat_la: string
}

export interface InstitutieApi {
  id: string
  denumire: string
  raion: string
  localitate: string
  tip: string | null
  profiluri: string[]
  limbi: string[]
}

export interface InstitutieDetaliuApi extends InstitutieApi {
  aliasuri: { text_brut: string; import_id: string | null; creat_la: string }[]
}

export interface PublicareApi {
  versiune: number
  import_id: string
  sesiune_an: number
  nume_fisier: string
  live: boolean
  import_inlocuit_id: string | null
  creat_la: string
  sha256: string
  nota: string | null
  retrasa: boolean
}

export interface IntrareJurnal {
  id: number
  creat_la: string
  autor: string
  actiune: string
  entitate: string
  entitate_id: string | null
  detalii: Record<string, unknown>
}

export class EroareApi extends Error {
  constructor(
    readonly stare: number,
    mesaj: string,
  ) {
    super(mesaj)
  }
}

interface Optiuni {
  metoda?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  corp?: unknown
  formular?: FormData
  semnal?: AbortSignal
}

export async function cere<T>(cale: string, { metoda = 'GET', corp, formular, semnal }: Optiuni = {}): Promise<T> {
  const r = await fetch(cale, {
    method: metoda,
    signal: semnal,
    credentials: 'same-origin',
    headers: { Accept: 'application/json', ...(corp !== undefined && { 'Content-Type': 'application/json' }) },
    body: formular ?? (corp !== undefined ? JSON.stringify(corp) : undefined),
  })
  if (r.status === 204) return undefined as T
  const text = await r.text()
  const date: unknown = text ? JSON.parse(text) : undefined
  if (!r.ok) {
    const detaliu = (date as { detail?: unknown } | undefined)?.detail
    throw new EroareApi(r.status, typeof detaliu === 'string' ? detaliu : `Eroare HTTP ${r.status}`)
  }
  return date as T
}

export type Stare<T> =
  | { faza: 'incarcare' }
  | { faza: 'gata'; date: T }
  | { faza: 'eroare'; mesaj: string; stare?: number }

/** GET a path and keep the answer; `reincarca` asks again, `null` waits. */
export function useCerere<T>(cale: string | null): { stare: Stare<T>; reincarca: () => void } {
  const [stare, setStare] = useState<Stare<T>>({ faza: 'incarcare' })
  const [runda, setRunda] = useState(0)
  const reincarca = useCallback(() => setRunda((n) => n + 1), [])

  useEffect(() => {
    if (cale === null) return
    const control = new AbortController()
    cere<T>(cale, { semnal: control.signal })
      .then((date) => setStare({ faza: 'gata', date }))
      .catch((e: unknown) => {
        if (control.signal.aborted) return
        setStare(
          e instanceof EroareApi
            ? { faza: 'eroare', mesaj: e.message, stare: e.stare }
            : { faza: 'eroare', mesaj: 'Serverul nu răspunde. Verifică dacă API-ul rulează.' },
        )
      })
    return () => control.abort()
  }, [cale, runda])

  return { stare, reincarca }
}

export function marime(octeti: number): string {
  if (octeti < 1024 * 1024) return `${Math.max(1, Math.round(octeti / 1024))} KB`
  return `${(octeti / (1024 * 1024)).toFixed(1).replace('.', ',')} MB`
}

export function dataOra(iso: string): string {
  return new Date(iso).toLocaleString('ro-MD', { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}
