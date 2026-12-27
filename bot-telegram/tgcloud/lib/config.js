export const DATA_LANSARE = '31 ianuarie 2027'
export const REPO = 'https://github.com/VIK-DD/egov4schools'

export const ROLURI = {
  parinte: 'Părinte',
  elev: 'Elev',
  profesor: 'Profesor',
  altcineva: 'Altcineva',
}

export const DISPOZITIVE = {
  iphone: 'iPhone',
  android: 'Android',
  calculator: 'Calculator',
}

export const TIPURI = {
  cifra: '🔢 O cifră pare greșită',
  nu_merge: '🚫 Ceva nu merge',
  neclar: '🤔 E greu de înțeles',
  aspect: '🎨 Arată ciudat',
  idee: '💡 Idee',
}

export const REZULTATE = { ok: 'A mers', greu: 'A fost greu', nu: 'Nu a mers' }

// The public-site scenarios from docs/qa/ghid-tester.md, in the order a new tester meets them.
export const MISIUNI = [
  { id: 'S1', cale: '/', text: 'Caută un liceu pe care îl cunoști, după nume. L-ai găsit repede?' },
  { id: 'S4', cale: '/comparatie', text: 'Compară liceul tău cu alte două. Ai înțelege din tabel pe care l-ai alege și de ce?' },
  { id: 'S3', cale: '/licee', text: 'Deschide pagina unui liceu. Se înțeleg graficul și diferența dintre nota de la școală și cea de la examen?' },
  { id: 'S2', cale: '/licee', text: 'Filtrează liceele după raion și sortează-le după media BAC. Lista arată cum te așteptai?' },
  { id: 'S6', cale: '/', doar: ['iphone', 'android'], text: 'Plimbă-te prin site pe telefon. Iese ceva din ecran, se suprapune sau e prea mic?' },
  { id: 'S7', cale: '/', text: 'Schimbă tema cu butonul ☾. Se citește tot textul și se văd toate butoanele?' },
  { id: 'S5', cale: '/national', text: 'Deschide situația națională. Se înțeleg graficele fără alte explicații?' },
  { id: 'S9', cale: '/metodologie', text: 'Citește pagina despre date. E clar de unde vin cifrele și ce nu pot spune ele?' },
]
