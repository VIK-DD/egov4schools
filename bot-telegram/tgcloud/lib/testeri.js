import { db } from 'sdk'
import { sql } from 'sdk/db'
import { DATA_LANSARE, DISPOZITIVE, MISIUNI, REZULTATE, ROLURI, TIPURI } from './config.js'
import { buton, citesteSetare, inlocuieste, legatura, trimite } from './baza.js'

const PAS_EXPIRA = 3600

export async function citesteTester(id) {
  const rand = await db.get(sql`SELECT * FROM testeri WHERE id = ${id}`)
  if (!rand) return null
  const pas = rand.pas ? JSON.parse(rand.pas) : null
  return { ...rand, pas: pas && pas.la > Date.now() / 1000 - PAS_EXPIRA ? pas : null }
}

export async function scriePas(id, pas) {
  const valoare = pas ? JSON.stringify({ ...pas, la: Math.floor(Date.now() / 1000) }) : null
  await db.run(sql`UPDATE testeri SET pas = ${valoare} WHERE id = ${id}`)
}

export async function dezactiveaza(id) {
  await db.run(sql`UPDATE testeri SET activ = 0 WHERE id = ${id}`)
}

/* ---- joining ---- */

// Nothing is stored until the person taps a role, so the source travels in the button.
export async function salut(chatId, sursa) {
  const curat = String(sursa ?? '').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 24)
  const [parinte, elev, profesor, altcineva] = Object.entries(ROLURI)
    .map(([cheie, nume]) => buton(nume, `rol:${cheie}:${curat}`))
  await trimite(chatId,
    'Salut! Aici se înscriu testerii eGov4Schools, site-ul pe care părinții compară liceele din ' +
    'Moldova după rezultatele la BAC.\n\n' +
    'Durează cam 10 minute: încerci site-ul și îmi spui ce nu merge sau ce nu se înțelege. ' +
    'Proiectul e independent, nu aparține Ministerului Educației.\n\n' +
    'Ce păstrez: ID-ul tău de Telegram (ca să-ți pot răspunde), rolul, dispozitivul și ce îmi scrii ' +
    'despre site. Numele nu îl păstrez. Ștergi tot oricând, cu /sterge.\n\n' +
    'Dacă ești de acord, spune-mi cine ești:',
    [[parinte, elev], [profesor, altcineva]])
}

export async function alegeRol(query, rol, sursa) {
  if (!ROLURI[rol]) return
  await db.run(sql`INSERT INTO testeri (id, rol, sursa) VALUES (${query.from.id}, ${rol}, ${sursa || null})
    ON CONFLICT (id) DO UPDATE SET rol = excluded.rol, activ = 1`)
  await inlocuieste(query, 'Pe ce vei testa cel mai des?',
    [Object.entries(DISPOZITIVE).map(([cheie, nume]) => buton(nume, `disp:${cheie}`))])
}

export async function alegeDispozitiv(query, dispozitiv) {
  if (!DISPOZITIVE[dispozitiv]) return
  await db.run(sql`UPDATE testeri SET dispozitiv = ${dispozitiv} WHERE id = ${query.from.id}`)
  await inlocuieste(query, 'Gata, te-ai înscris. Mulțumesc!')
  await meniu(query.from.id)
}

export async function meniu(chatId, intro = 'Ce facem?') {
  const [link, lansat, canal] = await Promise.all(['link', 'lansat', 'canal'].map(citesteSetare))
  const butonCanal = canal ? [[legatura('📣 Canalul cu noutăți', `https://t.me/${canal}`)]] : []
  if (!lansat) {
    await trimite(chatId,
      `Open beta începe pe ${DATA_LANSARE}. Îți scriu aici, cu linkul, când se deschide. ` +
      'Până atunci îmi poți trimite o idee.',
      [[buton('💡 Am o idee', 'tip:idee')], ...butonCanal])
    return
  }
  await trimite(chatId, intro, [
    [legatura('🌐 Deschide site-ul', link)],
    [buton('🧪 Dă-mi o misiune', 'misiune')],
    [buton('🐞 Am găsit o problemă', 'problema'), buton('💡 Am o idee', 'tip:idee')],
    ...butonCanal,
  ])
}

export async function intreabaStergerea(chatId) {
  await trimite(chatId,
    'Șterg înscrierea și misiunile tale. Rapoartele trimise rămân, dar fără nicio legătură cu tine, ' +
    'deci nu îți mai pot răspunde la ele. Continui?',
    [[buton('Da, șterge', 'sterge:da'), buton('Nu', 'sterge:nu')]])
}

export async function sterge(query) {
  const id = query.from.id
  await db.run(sql`UPDATE rapoarte SET tester_id = NULL WHERE tester_id = ${id}`)
  await db.run(sql`DELETE FROM rezultate WHERE tester_id = ${id}`)
  await db.run(sql`DELETE FROM testeri WHERE id = ${id}`)
  await inlocuieste(query, 'Gata, am șters tot. Dacă te răzgândești, scrie /start.')
}

/* ---- missions ---- */

export async function urmatoareaMisiune(tester) {
  if (!(await citesteSetare('lansat'))) return meniu(tester.id)
  const facute = new Set((await db.all(sql`SELECT misiune FROM rezultate WHERE tester_id = ${tester.id}`))
    .map((r) => r.misiune))
  const potrivite = MISIUNI.filter((m) => !m.doar || m.doar.includes(tester.dispozitiv))
  const misiune = potrivite.find((m) => !facute.has(m.id))
  if (!misiune) {
    return trimite(tester.id,
      'Ai făcut toate misiunile. Mulțumesc mult! Dacă mai observi ceva, apasă mai jos.',
      [[buton('🐞 Am găsit o problemă', 'problema'), buton('💡 Am o idee', 'tip:idee')]])
  }
  const site = await citesteSetare('link')
  const facuteAici = potrivite.filter((m) => facute.has(m.id)).length
  await trimite(tester.id,
    `Misiunea ${facuteAici + 1} din ${potrivite.length}\n\n${misiune.text}\n\n` +
    'Dacă vezi banda galbenă pe site, cifrele sunt demonstrative, nu reale.',
    [
      [legatura('🌐 Deschide pagina', site + misiune.cale)],
      Object.entries(REZULTATE).map(([cheie, nume]) => buton(nume, `rez:${misiune.id}:${cheie}`)),
    ])
}

export async function noteazaMisiunea(query, tester, id, rezultat) {
  const misiune = MISIUNI.find((m) => m.id === id)
  if (!misiune || !REZULTATE[rezultat]) return
  await db.run(sql`INSERT INTO rezultate (tester_id, misiune, rezultat) VALUES (${tester.id}, ${id}, ${rezultat})
    ON CONFLICT (tester_id, misiune) DO UPDATE SET rezultat = excluded.rezultat`)
  await inlocuieste(query, `${misiune.text}\n\nRăspunsul tău: ${REZULTATE[rezultat]}`)
  if (rezultat === 'ok') return urmatoareaMisiune(tester)
  await scriePas(tester.id, { fel: 'descriere', tip: rezultat === 'nu' ? 'nu_merge' : 'neclar', misiune: id })
  await trimite(tester.id, 'Ce s-a întâmplat? Scrie-mi într-un singur mesaj, cu cuvintele tale.',
    [[buton('Sari peste', 'misiune')]])
}

/* ---- starting a report ---- */

export async function alegeTipul(chatId) {
  if (!(await citesteSetare('lansat'))) return meniu(chatId)
  await trimite(chatId, 'Ce fel de problemă e?',
    Object.entries(TIPURI).filter(([cheie]) => cheie !== 'idee').map(([cheie, nume]) => [buton(nume, `tip:${cheie}`)]))
}

export async function cereDescrierea(chatId, tip) {
  if (!TIPURI[tip]) return
  await scriePas(chatId, { fel: 'descriere', tip })
  const intrebari = {
    idee: 'Spune-mi ideea într-un singur mesaj. Ce ți-ar fi de folos?',
    cifra: 'Scrie-mi într-un singur mesaj: liceul, anul și ce cifră pare greșită. Dacă știi, și ce ar trebui să fie.',
  }
  await trimite(chatId, intrebari[tip] ??
    'Scrie-mi într-un singur mesaj: pe ce pagină erai, ce ai făcut și ce s-a întâmplat. Poți pune și o captură de ecran.')
}
