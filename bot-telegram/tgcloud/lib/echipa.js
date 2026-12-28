import { db, api, tasks } from 'sdk'
import { sql } from 'sdk/db'
import { MISIUNI, REZULTATE } from './config.js'
import { buton, chatEchipa, citesteSetare, inlocuieste, scrieSetare, trimite } from './baza.js'
import { trimiteEchipei } from './rapoarte.js'

const AJUTOR = [
  '/link https://… – adresa site-ului pentru testeri',
  '/canal @nume – canalul cu noutăți',
  '/lanseaza – deschide beta și trimite linkul tuturor testerilor',
  '/anunt – ca răspuns la un mesaj de-al tău: îl trimite tuturor testerilor',
  '/statistici – testeri, surse, misiuni, rapoarte',
  '/rapoarte – retrimite rapoartele deschise',
  '/echipa – scris într-un grup: rapoartele ajung acolo, nu aici',
].join('\n')

/** The first person to ask becomes the owner, once. Run it right after the first deploy. */
export async function revendica(message) {
  const { rowsAffected } = await db.run(sql`INSERT INTO setari (cheie, valoare)
    VALUES ('proprietar', ${String(message.from.id)}) ON CONFLICT (cheie) DO NOTHING`)
  if (!rowsAffected && (await citesteSetare('proprietar')) !== String(message.from.id)) return false
  await api.setMyCommands({
    scope: { type: 'all_private_chats' },
    commands: [
      { command: 'misiune', description: 'Primește o misiune' },
      { command: 'problema', description: 'Raportează o problemă' },
      { command: 'idee', description: 'Trimite o idee' },
      { command: 'start', description: 'Meniul' },
      { command: 'sterge', description: 'Șterge datele mele' },
    ],
  })
  await api.setMyShortDescription({ short_description: 'Testează eGov4Schools și spune ce nu merge. Proiect independent.' })
  await trimite(message.chat.id, `Botul e al tău. Rapoartele ajung aici până faci un grup.\n\n${AJUTOR}`)
  return true
}

/** Commands only the owner may use, in the private chat. Returns false for any other command. */
export async function comandaProprietar(comanda, argument, message) {
  const chat = message.chat.id
  switch (comanda) {
    case 'ajutor':
      await trimite(chat, AJUTOR)
      return true
    case 'link': {
      if (!/^https:\/\/[^\s/]+\.[^\s/]+(\/\S*)?$/.test(argument)) {
        await trimite(chat, 'Scrie adresa întreagă, de exemplu: /link https://exemplu.md')
        return true
      }
      const link = argument.replace(/\/+$/, '')
      await scrieSetare('link', link)
      await trimite(chat, `Testerii vor primi: ${link}`)
      return true
    }
    case 'canal': {
      const nume = argument.replace(/^(https:\/\/)?t\.me\//, '').replace(/^@/, '')
      if (!/^[A-Za-z][A-Za-z0-9_]{3,31}$/.test(nume)) {
        await trimite(chat, 'Scrie numele public al canalului, de exemplu: /canal @egov4schools')
        return true
      }
      await scrieSetare('canal', nume)
      await trimite(chat, `Canalul testerilor: https://t.me/${nume}`)
      return true
    }
    case 'lanseaza': {
      const link = await citesteSetare('link')
      if (!link) await trimite(chat, 'Pune întâi adresa site-ului: /link https://…')
      else if (await citesteSetare('lansat')) await trimite(chat, 'Beta e deja deschisă. Pentru un mesaj nou, folosește /anunt.')
      else {
        await pregateste(chat, 'lansare', null,
          `Deschid beta și trimit linkul ${link} la {n}. Ai verificat că site-ul se deschide de pe telefon?`)
      }
      return true
    }
    case 'anunt':
      if (!message.reply_to_message) {
        await trimite(chat, 'Scrie întâi anunțul, apoi răspunde la el cu /anunt.')
      } else {
        await pregateste(chat, 'anunt', message.reply_to_message.message_id, 'Trimit mesajul de mai sus la {n}?')
      }
      return true
    default:
      return false
  }
}

/** Commands for whoever is in the team chat. */
export async function comandaEchipa(comanda, chat) {
  if (comanda === 'statistici') await trimite(chat, await statistici())
  else if (comanda === 'rapoarte') await retrimiteDeschise(chat)
  else return false
  return true
}

async function retrimiteDeschise(chat) {
  const total = (await db.get(sql`SELECT count(*) AS n FROM rapoarte WHERE stare = 'deschis'`)).n
  if (!total) return trimite(chat, 'Nu e niciun raport deschis.')
  const deschise = await db.all(sql`SELECT * FROM rapoarte WHERE stare = 'deschis' ORDER BY id LIMIT 10`)
  await trimite(chat, `Rapoarte deschise: ${total}. ${total > 10 ? 'Le trimit pe cele mai vechi 10.' : ''}`.trim())
  for (const raport of deschise) await trimiteEchipei(raport)
}

export async function statistici() {
  const testeri = await db.get(sql`SELECT count(*) AS total, coalesce(sum(activ), 0) AS activi FROM testeri`)
  const surse = await db.all(sql`SELECT coalesce(sursa, 'fără sursă') AS sursa, count(*) AS n FROM testeri GROUP BY 1 ORDER BY n DESC LIMIT 8`)
  const rapoarte = await db.get(sql`SELECT count(*) AS total, coalesce(sum(stare = 'deschis'), 0) AS deschise FROM rapoarte`)
  const note = await db.all(sql`SELECT misiune, rezultat, count(*) AS n FROM rezultate GROUP BY misiune, rezultat`)
  const cate = (misiune, rezultat) => note.find((r) => r.misiune === misiune && r.rezultat === rezultat)?.n ?? 0
  const misiuni = MISIUNI
    .map((m) => [m.id, Object.keys(REZULTATE).map((r) => cate(m.id, r))])
    .filter(([, n]) => n.some(Boolean))
    .map(([id, n]) => `${id}: ${n.join(' / ')}`)
  return [
    `Testeri: ${testeri.total} (activi: ${testeri.activi})`,
    `Surse: ${surse.map((s) => `${s.sursa} ${s.n}`).join(', ') || '–'}`,
    `Rapoarte: ${rapoarte.total} (deschise: ${rapoarte.deschise})`,
    ...(misiuni.length ? ['', `Misiuni (${Object.values(REZULTATE).join(' / ').toLowerCase()}):`, ...misiuni] : []),
  ].join('\n')
}

/* ---- messages to every tester ---- */

async function pregateste(chat, tip, mesajId, intrebare) {
  const { n } = await db.get(sql`SELECT count(*) AS n FROM testeri WHERE activ = 1`)
  const { lastInsertRowid: id } = await db.run(
    sql`INSERT INTO difuzari (tip, din_chat, mesaj_id) VALUES (${tip}, ${chat}, ${mesajId})`)
  await trimite(chat, intrebare.replace('{n}', n === 1 ? 'un tester' : `${n} testeri`),
    [[buton('Da, trimite', `difuzeaza:${id}`), buton('Nu', 'renunta')]])
}

export async function confirmaDifuzarea(query, id) {
  // The state check makes a double tap harmless.
  const { rowsAffected } = await db.run(
    sql`UPDATE difuzari SET stare = 'trimite' WHERE id = ${id} AND stare = 'pregatita'`)
  if (!rowsAffected) return
  const { tip } = await db.get(sql`SELECT tip FROM difuzari WHERE id = ${id}`)
  if (tip === 'lansare') await scrieSetare('lansat', '1')
  await tasks.enqueue('difuzeaza', { id, dupa: 0 })
  await inlocuieste(query, 'Trimit. Îți scriu când termin.')
}

/** Points the reports at the group where the owner wrote /echipa. */
export async function seteazaGrupul(message) {
  await scrieSetare('echipa', message.chat.id)
  await trimite(message.chat.id,
    'De acum rapoartele ajung aici. Răspunde la un raport ca să-i scrii testerului; el nu vede cine a răspuns.')
}

export async function mutaGrupul(vechi, nou) {
  if ((await citesteSetare('echipa')) === String(vechi)) await scrieSetare('echipa', nou)
}

export async function eChatEchipa(chatId) {
  return (await chatEchipa()) === chatId
}
