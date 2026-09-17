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

export interface Candidat {
  id: string
  denumire: string
  locatie: string
  sesiuni: string
  nrSesiuni: number
  candidati: number
  scor: number
  motiv: string
}

export interface RandRevizuire {
  id: string
  denumireBruta: string
  raion: string
  localitate: string
  /** Best candidate score, or null when the row matched nothing at all. */
  scor: number | null
  rand: number
  brut: string
  tip: string
  numeNormalizat: string
  motiv: string
  candidati: Candidat[]
}

export const DE_REVIZUIT: RandRevizuire[] = [
  {
    id: 'r1',
    denumireBruta: 'LT "M.EMINESCU"',
    raion: 'Bălți',
    localitate: 'Bălți',
    scor: 0.9,
    rand: 418,
    brut: 'BĂLŢI  BĂLŢI  INSTITUŢIA PUBLICĂ LICEUL TEORETIC "M.EMINESCU"  94  94  0  100,00  8,46  8,57  0,11',
    tip: 'Liceu teoretic',
    numeNormalizat: 'MEMINESCU',
    motiv: 'numele conține o inițială abreviată („M.”) care nu poate fi expandată cu certitudine.',
    candidati: [
      {
        id: 'c1',
        denumire: 'Liceul Teoretic „Mihai Eminescu”',
        locatie: 'Bălți, mun. Bălți',
        sesiuni: '2019, 2021, 2022, 2023, 2024',
        nrSesiuni: 5,
        candidati: 412,
        scor: 0.9,
        motiv: 'inițială expandată — M. → Mihai',
      },
      {
        id: 'c2',
        denumire: 'Liceul Teoretic „Mihail Kogălniceanu”',
        locatie: 'Bălți, mun. Bălți',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 338,
        scor: 0.62,
        motiv: 'prenume care începe cu M. — probabil altă instituție',
      },
    ],
  },
  {
    id: 'r2',
    denumireBruta: 'LICEUL "ORIZONT" FILIALA 2',
    raion: 'Chișinău',
    localitate: 'Chișinău',
    scor: 0.84,
    rand: 112,
    brut: 'CHIŞINĂU  CHIŞINĂU  LICEUL "ORIZONT" FILIALA 2  118  117  1  99,15  8,94  8,71  0,23',
    tip: 'Liceu teoretic',
    numeNormalizat: 'ORIZONTFILIALA2',
    motiv: 'denumirea conține un sufix de filială care nu apare în registru.',
    candidati: [
      {
        id: 'c3',
        denumire: 'Liceul Teoretic „Orizont” (Ciocana)',
        locatie: 'Chișinău, sect. Ciocana',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 640,
        scor: 0.84,
        motiv: 'aceeași denumire, filială nespecificată în registru',
      },
      {
        id: 'c4',
        denumire: 'Liceul Teoretic „Orizont” (Botanica)',
        locatie: 'Chișinău, sect. Botanica',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 705,
        scor: 0.81,
        motiv: 'aceeași rețea, alt sector',
      },
    ],
  },
  {
    id: 'r3',
    denumireBruta: 'GIMN.-LICEU "N. SULAC"',
    raion: 'Cimișlia',
    localitate: 'Cimișlia',
    scor: 0.81,
    rand: 203,
    brut: 'CIMIŞLIA  CIMIŞLIA  GIMN.-LICEU "N. SULAC"  46  41  5  89,13  7,62  7,80  -0,18',
    tip: 'Gimnaziu-liceu',
    numeNormalizat: 'NSULAC',
    motiv: 'forma „gimnaziu-liceu” și inițiala abreviată („N.”) nu se regăsesc identic în registru.',
    candidati: [
      {
        id: 'c5',
        denumire: 'Liceul Teoretic „Nicolae Sulac”',
        locatie: 'Cimișlia',
        sesiuni: '2021–2024',
        nrSesiuni: 4,
        candidati: 168,
        scor: 0.81,
        motiv: 'inițială expandată — N. → Nicolae',
      },
    ],
  },
  {
    id: 'r4',
    denumireBruta: 'IP LT "Ștefan cel Mare"',
    raion: 'Rezina',
    localitate: 'Rezina',
    scor: 0.88,
    rand: 297,
    brut: 'REZINA  REZINA  IP LT "Ştefan cel Mare"  72  66  6  91,67  7,95  8,10  -0,15',
    tip: 'Liceu teoretic',
    numeNormalizat: 'STEFANCELMARE',
    motiv: 'aceeași denumire apare în trei raioane; localitatea decide, dar scrierea diferă.',
    candidati: [
      {
        id: 'c6',
        denumire: 'Liceul Teoretic „Ștefan cel Mare”',
        locatie: 'Rezina',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 402,
        scor: 0.88,
        motiv: 'aceeași localitate, formă juridică eliminată',
      },
      {
        id: 'c7',
        denumire: 'Liceul Teoretic „Ștefan cel Mare”',
        locatie: 'Briceni',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 351,
        scor: 0.71,
        motiv: 'denumire identică, altă localitate',
      },
    ],
  },
  {
    id: 'r5',
    denumireBruta: 'LT "Vasile Alecsandri"',
    raion: 'Ungheni',
    localitate: 'Ungheni',
    scor: null,
    rand: 355,
    brut: 'UNGHENI  UNGHENI  LT "Vasile Alecsandri"  38  33  5  86,84  7,41  7,55  -0,14',
    tip: 'Liceu teoretic',
    numeNormalizat: 'VASILEALECSANDRI',
    motiv: 'nicio instituție din Ungheni nu se apropie de această denumire.',
    candidati: [],
  },
  {
    id: 'r6',
    denumireBruta: 'LICEUL TEORETIC UNGHENI NR.3',
    raion: 'Ungheni',
    localitate: 'Ungheni',
    scor: 0.79,
    rand: 356,
    brut: 'UNGHENI  UNGHENI  LICEUL TEORETIC UNGHENI NR.3  51  44  7  86,27  7,33  7,60  -0,27',
    tip: 'Liceu teoretic',
    numeNormalizat: 'UNGHENINR3',
    motiv: 'numerotarea din denumire nu se potrivește cu niciun liceu din registru.',
    candidati: [
      {
        id: 'c8',
        denumire: 'Liceul Teoretic Ungheni nr. 2',
        locatie: 'Ungheni',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 288,
        scor: 0.79,
        motiv: 'aceeași serie, alt număr — verifică raportul',
      },
    ],
  },
  {
    id: 'r7',
    denumireBruta: 'IPLT "Alexandru cel Bun"',
    raion: 'Călărași',
    localitate: 'Călărași',
    scor: 0.93,
    rand: 402,
    brut: 'CĂLĂRAŞI  CĂLĂRAŞI  IPLT "Alexandru cel Bun"  63  58  5  92,06  8,02  8,14  -0,12',
    tip: 'Liceu teoretic',
    numeNormalizat: 'ALEXANDRUCELBUN',
    motiv: 'abrevierea „IPLT” este lipită de denumire, fără spațiu.',
    candidati: [
      {
        id: 'c9',
        denumire: 'Liceul Teoretic „Alexandru cel Bun”',
        locatie: 'Călărași',
        sesiuni: '2019–2024',
        nrSesiuni: 6,
        candidati: 377,
        scor: 0.93,
        motiv: 'formă juridică eliminată, aceeași localitate',
      },
    ],
  },
]

export interface DocumentMec {
  id: string
  titlu: string
  marime: string
  categorie: string
  aplicabil: string
  publicat: string | null
  sursa: string | null
  ciorna?: boolean
}

export const DOCUMENTE: DocumentMec[] = [
  {
    id: 'd1',
    titlu: 'Ordin nr. 812 — organizarea sesiunii BAC 2025',
    marime: '1,2 MB',
    categorie: 'Ordin',
    aplicabil: 'Toate instituțiile',
    publicat: '04.09.2025',
    sursa: 'mec.gov.md',
  },
  {
    id: 'd2',
    titlu: 'Regulament BAC — ediția 2025',
    marime: '3,8 MB',
    categorie: 'Regulament',
    aplicabil: 'Toate instituțiile',
    publicat: '28.08.2025',
    sursa: 'ance.gov.md',
  },
  {
    id: 'd3',
    titlu: 'Ghid metodologic — evaluarea la matematică',
    marime: '2,1 MB',
    categorie: 'Ghid',
    aplicabil: 'Liceu, profil real',
    publicat: '12.07.2025',
    sursa: 'mec.gov.md',
  },
  {
    id: 'd4',
    titlu: 'Circulară — calendarul admiterii 2025–2026',
    marime: '480 KB',
    categorie: 'Circulară',
    aplicabil: 'Toate instituțiile',
    publicat: '02.07.2025',
    sursa: 'mec.gov.md',
  },
  {
    id: 'd5',
    titlu: 'Raport de activitate ANCE 2024',
    marime: '6,4 MB',
    categorie: 'Raport',
    aplicabil: 'Informativ',
    publicat: '19.03.2025',
    sursa: 'ance.gov.md',
  },
  {
    id: 'd6',
    titlu: 'Ordin nr. 655 — reorganizarea LT „Evrica”',
    marime: '340 KB',
    categorie: 'Ordin',
    aplicabil: 'LT „Evrica”, Chișinău',
    publicat: '11.02.2025',
    sursa: 'mec.gov.md',
  },
  {
    id: 'd7',
    titlu: 'Notă informativă — rezultate preliminare',
    marime: '890 KB',
    categorie: 'Notă',
    aplicabil: 'Informativ',
    publicat: null,
    sursa: null,
    ciorna: true,
  },
]

export const JURNAL: IntrareJurnal[] = [
  { id: 'j1', ora: '11:42', autor: OPERATOR.nume, actiune: 'a importat bac2025_rezultate_finale_licee.pdf' },
  { id: 'j2', ora: '11:39', autor: 'Sistem', actiune: 'a potrivit automat 338 de licee' },
  { id: 'j3', ora: '10:15', autor: OPERATOR.nume, actiune: 'a confirmat: LT „Ștefan cel Mare” = instituția #0412' },
  { id: 'j4', ora: '10:12', autor: OPERATOR.nume, actiune: 'a creat instituția nouă „Liceul Teoretic Ungheni nr. 3”' },
  { id: 'j5', ora: '09:58', autor: OPERATOR.nume, actiune: 'a publicat documentul „Ordin nr. 812 din 2025”' },
  { id: 'j6', ora: 'Ieri', autor: 'Sistem', actiune: 'a verificat sursele ANCE — nicio modificare' },
]
