/** Romanian labels for what the API returns as codes. */
import { acord } from '../statistici'
import type { IntrareJurnal, StareImport } from './api'

export const STARI_IMPORT: Record<StareImport, { eticheta: string; ton: 'pozitiv' | 'atentie' | 'negativ' | 'neutru' }> = {
  incarcat: { eticheta: 'încărcat', ton: 'neutru' },
  extragere: { eticheta: 'în procesare', ton: 'atentie' },
  eroare: { eticheta: 'eroare', ton: 'negativ' },
  revizuire: { eticheta: 'așteaptă revizuire', ton: 'atentie' },
  pregatit: { eticheta: 'pregătit de publicare', ton: 'pozitiv' },
  publicat: { eticheta: 'publicat', ton: 'pozitiv' },
  inlocuit: { eticheta: 'înlocuit', ton: 'neutru' },
  retras: { eticheta: 'retras', ton: 'neutru' },
  anulat: { eticheta: 'anulat', ton: 'neutru' },
}

const ACTIUNI: Record<string, (d: Record<string, unknown>, id: string | null) => string> = {
  import_creat: (d) => `a încărcat ${String(d.nume_fisier ?? 'un raport')}`,
  extragere_pornita: () => 'a pornit extragerea unui raport',
  extragere_incheiata: (d) =>
    typeof d.randuri === 'number' ? `a extras ${acord(d.randuri, 'rând', 'rânduri')} dintr-un raport` : 'a extras un raport',
  extragere_esuata: (d) => `extragerea a eșuat: ${String(d.mesaj ?? '')}`,
  extragere_reluata: () => 'a reluat extragerea unui raport',
  rand_decis: (d) =>
    d.decizie === 'exclus' ? 'a exclus un rând' : d.decizie === 'noua' ? 'a decis: instituție nouă' : `a confirmat: ${String(d.institutie_id)}`,
  rand_corectat: (d) => `a corectat ${String(d.camp)}: ${String(d.original)} → ${String(d.nou)}`,
  institutie_creata: (d) => `a creat instituția „${String(d.denumire)}”`,
  institutie_stearsa: (_, id) => `a șters instituția ${id ?? ''}, rămasă fără rânduri`,
  institutie_editata: (_, id) => `a editat instituția ${id ?? ''}`,
  import_pregatit: () => 'a marcat un import pregătit de publicare',
  publicare: (_, id) => `a publicat versiunea v${id ?? ''}`,
  publicare_retrasa: (d, id) => `a retras versiunea v${id ?? ''}: ${String(d.motiv ?? '')}`,
  autentificare: () => 'a intrat în cont',
  autentificare_esuata: () => 'încercare de autentificare eșuată',
  import_anulat: (d) => `a anulat un import: ${String(d.motiv ?? '')}`,
  cont_creat: (d) => `a creat contul ${String(d.email ?? '')}`,
  rol_schimbat: (d) => `a schimbat rolul contului ${String(d.email ?? '')}`,
  parola_schimbata: (d) => `a schimbat parola contului ${String(d.email ?? '')}`,
  cont_dezactivat: (d) => `a dezactivat contul ${String(d.email ?? '')}`,
  cont_reactivat: (d) => `a reactivat contul ${String(d.email ?? '')}`,
  cont_deblocat: (d) => `a deblocat contul ${String(d.email ?? '')}`,
}

export function descrie(i: IntrareJurnal): string {
  return ACTIUNI[i.actiune]?.(i.detalii, i.entitate_id) ?? i.actiune.replaceAll('_', ' ')
}

export function ora(iso: string): string {
  const d = new Date(iso)
  const acum = new Date()
  if (acum.toDateString() === d.toDateString()) return d.toLocaleTimeString('ro-MD', { hour: '2-digit', minute: '2-digit' })
  // "5 dec." alone could be any year; an entry from another year says which.
  return d.toLocaleDateString('ro-MD', {
    day: 'numeric',
    month: 'short',
    ...(d.getFullYear() === acum.getFullYear() ? {} : { year: 'numeric' }),
  })
}

/** The institution types normalize.py recognises; `null` means it could not tell. */
export const TIPURI_INSTITUTIE: Record<string, string> = {
  liceu_teoretic: 'Liceu teoretic',
  liceu_teoretic_republican: 'Liceu teoretic republican',
  liceu_creativitate: 'Liceu de creativitate și inventică',
  gimnaziu_liceu: 'Gimnaziu-liceu',
  colegiu: 'Colegiu',
  liceu: 'Liceu',
}
