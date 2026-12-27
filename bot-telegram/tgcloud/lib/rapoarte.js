import { db, api, cache } from 'sdk'
import { sql } from 'sdk/db'
import { DISPOZITIVE, REPO, ROLURI, TIPURI } from './config.js'
import { buton, chatEchipa, legatura, trimite } from './baza.js'
import { dezactiveaza, scriePas } from './testeri.js'

const MAX_PE_ORA = 15

const areFisier = (m) => Boolean(m.photo || m.video || m.document || m.animation || m.voice || m.video_note)

async function leaga(chatId, mesajId, raportId) {
  await db.run(sql`INSERT INTO legaturi (chat_id, mesaj_id, raport_id) VALUES (${chatId}, ${mesajId}, ${raportId})
    ON CONFLICT (chat_id, mesaj_id) DO UPDATE SET raport_id = excluded.raport_id`)
}

/** A prefilled issue form. The issue is public, so a person opens and submits it, never the bot. */
export function linkIssue(raport) {
  const text = [...raport.text].slice(0, 250).join('')
  const dispozitiv = DISPOZITIVE[raport.dispozitiv] ?? ''
  const campuri = {
    idee: { template: 'idee.yml', propunere: text },
    cifra: { template: 'cifra-gresita.yml', detalii: text },
  }[raport.tip] ?? {
    template: 'problema-testare.yml', unde: 'Site-ul public', scenariu: raport.misiune ?? '', real: text, dispozitiv,
  }
  return `${REPO}/issues/new?` +
    Object.entries(campuri).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&')
}

export async function trimiteEchipei(raport) {
  const chat = await chatEchipa()
  if (chat === null) return
  const cine = [ROLURI[raport.rol], DISPOZITIVE[raport.dispozitiv], raport.misiune && `misiunea ${raport.misiune}`]
    .filter(Boolean).join(' · ')
  const mesaj = await trimite(chat,
    `#${raport.id} ${TIPURI[raport.tip]}\n${cine}\n\n${[...raport.text].slice(0, 3500).join('')}`,
    [[buton('✅ Rezolvat', `rezolvat:${raport.id}`), buton('Închide', `inchide:${raport.id}`),
      legatura('GitHub', linkIssue(raport))]])
  await leaga(chat, mesaj.message_id, raport.id)
}

async function copiazaEchipei(message, raportId) {
  const chat = await chatEchipa()
  if (chat === null) return
  const antet = await trimite(chat, `Completare la #${raportId}:`)
  const copie = await api.copyMessage({ chat_id: chat, from_chat_id: message.chat.id, message_id: message.message_id })
  await leaga(chat, antet.message_id, raportId)
  await leaga(chat, copie.message_id, raportId)
}

/** The tester's message while a report is being written. */
export async function primesteDescrierea(message, tester) {
  const text = (message.text ?? message.caption ?? '').trim()
  if (!text) {
    return trimite(tester.id, 'Scrie-mi și în cuvinte ce ai observat, ca să înțeleg. Captura o poți trimite după.')
  }
  if ((await cache.incr(`rapoarte:${tester.id}`, 1, { ttl: 3600 })) > MAX_PE_ORA) {
    return trimite(tester.id, 'Ai trimis multe rapoarte în ultima oră. Mai încearcă puțin mai târziu, te rog.')
  }
  const { tip, misiune = null } = tester.pas
  const { lastInsertRowid: id } = await db.run(sql`INSERT INTO rapoarte (tester_id, tip, misiune, text, rol, dispozitiv)
    VALUES (${tester.id}, ${tip}, ${misiune}, ${text}, ${tester.rol}, ${tester.dispozitiv})`)
  await scriePas(tester.id, { fel: 'completare', raport: id })
  try {
    await trimiteEchipei({ id, tip, misiune, text, rol: tester.rol, dispozitiv: tester.dispozitiv })
    if (areFisier(message)) await copiazaEchipei(message, id)
  } catch (e) {
    // The report is saved; /rapoarte sends it again.
    console.error(e)
  }
  await trimite(tester.id,
    `Mulțumesc! Am notat, cu numărul ${id}. Dacă ai o captură de ecran sau mai vrei să adaugi ceva, trimite acum.`,
    [[buton('Am terminat', misiune ? 'misiune' : 'meniu')]])
}

export async function primesteCompletarea(message, tester) {
  if ((await cache.incr(`completari:${tester.id}`, 1, { ttl: 3600 })) > MAX_PE_ORA * 2) {
    return trimite(tester.id, 'Ai trimis multe mesaje în ultima oră. Mai încearcă puțin mai târziu, te rog.')
  }
  try {
    await copiazaEchipei(message, tester.pas.raport)
  } catch (e) {
    console.error(e)
    return trimite(tester.id, 'Nu am putut trimite asta. Mai încearcă o dată, te rog.')
  }
  await trimite(tester.id, 'Am adăugat la raport.')
}

/** A team member replied to a report: the answer goes to the tester, without the member's name. */
export async function raspundeTesterului(message) {
  const legat = await db.get(sql`SELECT r.id, r.tester_id FROM legaturi l JOIN rapoarte r ON r.id = l.raport_id
    WHERE l.chat_id = ${message.chat.id} AND l.mesaj_id = ${message.reply_to_message.message_id}`)
  if (!legat) return false
  if (!legat.tester_id) {
    await trimite(message.chat.id, 'Testerul și-a șters datele, nu îi mai pot scrie.')
    return true
  }
  try {
    await trimite(legat.tester_id, `Răspuns la raportul tău cu numărul ${legat.id}:`)
    await api.copyMessage({
      chat_id: legat.tester_id,
      from_chat_id: message.chat.id,
      message_id: message.message_id,
      reply_markup: { inline_keyboard: [[buton('💬 Răspunde', `raspunde:${legat.id}`)]] },
    })
  } catch (e) {
    if (e.code === 403) await dezactiveaza(legat.tester_id)
    await trimite(message.chat.id, e.code === 403
      ? 'Testerul a blocat botul, răspunsul nu a ajuns.'
      : `Răspunsul nu a ajuns: ${e.description ?? e.message}`)
    return true
  }
  await api.setMessageReaction({
    chat_id: message.chat.id, message_id: message.message_id, reaction: [{ type: 'emoji', emoji: '👍' }],
  }).catch(() => {})
  return true
}

/** The tester answers back; only their own reports can be continued. */
export async function continuaDiscutia(tester, raportId) {
  const al = await db.get(sql`SELECT id FROM rapoarte WHERE id = ${raportId} AND tester_id = ${tester.id}`)
  if (!al) return
  await scriePas(tester.id, { fel: 'completare', raport: raportId })
  await trimite(tester.id, 'Scrie-mi răspunsul.')
}

/** „Rezolvat” thanks the tester; „Închide” (duplicate, won't do) only leaves the open list. */
export async function incheie(query, raportId, stare) {
  const { rowsAffected } = await db.run(
    sql`UPDATE rapoarte SET stare = ${stare} WHERE id = ${raportId} AND stare = 'deschis'`)
  const raport = await db.get(sql`SELECT * FROM rapoarte WHERE id = ${raportId}`)
  if (!raport) return
  await api.editMessageReplyMarkup({
    chat_id: query.message.chat.id,
    message_id: query.message.message_id,
    reply_markup: { inline_keyboard: [[legatura(raport.stare === 'rezolvat' ? '✅ Rezolvat · GitHub' : 'Închis · GitHub', linkIssue(raport))]] },
  }).catch(() => {})
  if (!rowsAffected || stare !== 'rezolvat' || !raport.tester_id) return
  const text = raport.tip === 'idee'
    ? `Ideea ta cu numărul ${raportId} a ajuns pe site. Mulțumesc!`
    : `Problema ta cu numărul ${raportId} e rezolvată. Mulțumesc că ai semnalat-o!`
  await trimite(raport.tester_id, text).catch(async (e) => {
    if (e.code === 403) await dezactiveaza(raport.tester_id)
  })
}
