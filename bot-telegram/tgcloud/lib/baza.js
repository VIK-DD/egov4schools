import { db, api } from 'sdk'
import { sql } from 'sdk/db'

export async function citesteSetare(cheie) {
  const rand = await db.get(sql`SELECT valoare FROM setari WHERE cheie = ${cheie}`)
  return rand ? rand.valoare : null
}

export async function scrieSetare(cheie, valoare) {
  await db.run(sql`INSERT INTO setari (cheie, valoare) VALUES (${cheie}, ${String(valoare)})
    ON CONFLICT (cheie) DO UPDATE SET valoare = excluded.valoare`)
}

/** Reports go to the team group, or to the owner's private chat until there is one. */
export async function chatEchipa() {
  const id = (await citesteSetare('echipa')) ?? (await citesteSetare('proprietar'))
  return id === null ? null : Number(id)
}

export async function eProprietar(id) {
  return (await citesteSetare('proprietar')) === String(id)
}

export function trimite(chatId, text, butoane) {
  const mesaj = { chat_id: chatId, text, link_preview_options: { is_disabled: true } }
  if (butoane) mesaj.reply_markup = { inline_keyboard: butoane }
  return api.sendMessage(mesaj)
}

export const buton = (text, data) => ({ text, callback_data: data })
export const legatura = (text, url) => ({ text, url })

/** Replaces the message a button sits on; an old or deleted one gets a new message instead. */
export async function inlocuieste(query, text, butoane = []) {
  try {
    await api.editMessageText({
      chat_id: query.message.chat.id,
      message_id: query.message.message_id,
      text,
      reply_markup: { inline_keyboard: butoane },
    })
  } catch {
    await trimite(query.from.id, text, butoane)
  }
}
