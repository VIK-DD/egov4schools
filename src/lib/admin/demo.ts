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

export interface Coloana {
  dinFisier: string
  camp: string | null
  exemplu: string
}

export interface FisierImport {
  nume: string
  marime: string
  randuri: number
  sursa: string
}

export interface EtapaProcesare {
  nume: string
  detaliu: string
}

export const FISIER: FisierImport = {
  nume: 'bac2025_rezultate_finale_licee.pdf',
  marime: '2,4 MB',
  randuri: 361,
  sursa: 'ance.gov.md',
}

export const COLOANE: Coloana[] = [
  { dinFisier: 'Raion/ Municipiu', camp: 'raion', exemplu: 'BĂLȚI' },
  { dinFisier: 'Localitate', camp: 'localitate', exemplu: 'BĂLȚI' },
  { dinFisier: 'Instituția de învățământ', camp: 'denumire_bruta', exemplu: 'IP LT "M.EMINESCU"' },
  { dinFisier: 'Total candidați', camp: 'candidati_total', exemplu: '94' },
  { dinFisier: 'Rata de promovare (%)', camp: 'rata_promovare', exemplu: '100,00' },
  { dinFisier: 'Media pe examen', camp: 'media_examen', exemplu: '8,46' },
  { dinFisier: 'Media pe anii de liceu', camp: 'media_liceu', exemplu: '8,57' },
  { dinFisier: 'Diferența dintre medii', camp: 'diferenta_medii', exemplu: '0,11' },
  { dinFisier: 'Nr. d/o', camp: null, exemplu: '1' },
]

/** The stages a report goes through, in order; the screen walks them one by one. */
export const ETAPE_PROCESARE: EtapaProcesare[] = [
  { nume: 'Fișier citit', detaliu: `${FISIER.randuri} de rânduri detectate` },
  { nume: 'Coloane mapate', detaliu: '8 din 9 automat' },
  { nume: 'Potrivire instituții', detaliu: '338 potrivite · 23 la revizuire' },
  { nume: 'Publicare sesiune', detaliu: 'în așteptare' },
]

export const JURNAL: IntrareJurnal[] = [
  { id: 'j1', ora: '11:42', autor: OPERATOR.nume, actiune: 'a importat bac2025_rezultate_finale_licee.pdf' },
  { id: 'j2', ora: '11:39', autor: 'Sistem', actiune: 'a potrivit automat 338 de licee' },
  { id: 'j3', ora: '10:15', autor: OPERATOR.nume, actiune: 'a confirmat: LT „Ștefan cel Mare” = instituția #0412' },
  { id: 'j4', ora: '10:12', autor: OPERATOR.nume, actiune: 'a creat instituția nouă „Liceul Teoretic Ungheni nr. 3”' },
  { id: 'j5', ora: '09:58', autor: OPERATOR.nume, actiune: 'a publicat documentul „Ordin nr. 812 din 2025”' },
  { id: 'j6', ora: 'Ieri', autor: 'Sistem', actiune: 'a verificat sursele ANCE — nicio modificare' },
]
