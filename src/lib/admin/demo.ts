/**
 * Stand-in data for the admin panel, so the screens can be built and shown
 * before the backend exists. Etapa 7 replaces this module with real calls;
 * nothing here touches the public site or the ANCE dataset.
 */

export interface Operator {
  nume: string
  directie: string
}

export type StareImport = 'finalizat' | 'procesare' | 'revizuire' | 'eroare'

export interface Import {
  id: string
  fisier: string
  sesiune: number
  stare: StareImport
  incarcatDe: string
  incarcatLa: string
  randuri: { automate: number; revizuire: number; respinse: number }
}

export interface IntrareJurnal {
  id: string
  ora: string
  autor: string
  actiune: string
}

export interface PanouDate {
  sesiune: number
  institutii: { total: number; noi: number }
  sesiuniImportate: { total: number; de: number; pana: number }
  revizuire: number
  documente: { total: number; ultimul: string }
}

export const OPERATOR: Operator = {
  nume: 'Operator MEC',
  directie: 'Direcția învățământ',
}

export const PANOU: PanouDate = {
  sesiune: 2025,
  institutii: { total: 361, noi: 23 },
  sesiuniImportate: { total: 7, de: 2019, pana: 2025 },
  revizuire: 23,
  documente: { total: 148, ultimul: '4 septembrie' },
}

export const ULTIMUL_IMPORT: Import = {
  id: 'imp-2025-09-08',
  fisier: 'bac2025_rezultate_finale_licee.pdf',
  sesiune: 2025,
  stare: 'finalizat',
  incarcatDe: OPERATOR.nume,
  incarcatLa: '8 septembrie 2025, 11:42',
  randuri: { automate: 338, revizuire: 23, respinse: 0 },
}

export const JURNAL: IntrareJurnal[] = [
  { id: 'j1', ora: '11:42', autor: OPERATOR.nume, actiune: 'a importat bac2025_rezultate_finale_licee.pdf' },
  { id: 'j2', ora: '11:39', autor: 'Sistem', actiune: 'a potrivit automat 338 de licee' },
  { id: 'j3', ora: '10:15', autor: OPERATOR.nume, actiune: 'a confirmat: LT „Ștefan cel Mare” = instituția #0412' },
  { id: 'j4', ora: '10:12', autor: OPERATOR.nume, actiune: 'a creat instituția nouă „Liceul Teoretic Ungheni nr. 3”' },
  { id: 'j5', ora: '09:58', autor: OPERATOR.nume, actiune: 'a publicat documentul „Ordin nr. 812 din 2025”' },
  { id: 'j6', ora: 'Ieri', autor: 'Sistem', actiune: 'a verificat sursele ANCE — nicio modificare' },
]
