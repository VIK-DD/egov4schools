import { db, api, tasks } from 'sdk'
import { sql } from 'sdk/db'
import { citesteSetare, trimite } from '../lib/baza.js'
import { dezactiveaza, meniu } from '../lib/testeri.js'

const PE_RUNDA = 20

/** Sends one batch, then queues itself for the next. `dupa` is the last tester id already handled. */
export default async function (input) {
  const { id } = input
  let { dupa } = input
  let trimise = 0
  let esuate = 0
  let pauza = 1
  const difuzare = await db.get(sql`SELECT * FROM difuzari WHERE id = ${id} AND stare = 'trimite'`)
  if (!difuzare) return
  const testeri = await db.all(
    sql`SELECT id FROM testeri WHERE activ = 1 AND id > ${dupa} ORDER BY id LIMIT ${PE_RUNDA}`)

  for (const tester of testeri) {
    try {
      if (difuzare.tip === 'lansare') {
        await meniu(tester.id, 'Open beta s-a deschis! Prima misiune durează un minut.')
      } else {
        await api.copyMessage({ chat_id: tester.id, from_chat_id: difuzare.din_chat, message_id: difuzare.mesaj_id })
      }
      trimise += 1
    } catch (e) {
      if (e.code === 429) {
        // Stop here and pick up from this same tester after the pause Telegram asks for.
        pauza = (e.parameters?.retry_after ?? 30) + 1
        break
      }
      if (e.code === 403) await dezactiveaza(tester.id)
      esuate += 1
    }
    dupa = tester.id
  }

  await db.run(sql`UPDATE difuzari SET trimise = trimise + ${trimise}, esuate = esuate + ${esuate} WHERE id = ${id}`)
  if (testeri.length) {
    await tasks.enqueue('difuzeaza', { id, dupa }, { delay: pauza })
    return
  }
  await db.run(sql`UPDATE difuzari SET stare = 'gata' WHERE id = ${id}`)
  await trimite(Number(await citesteSetare('proprietar')),
    `Gata: ${difuzare.trimise} au primit mesajul, la ${difuzare.esuate} nu a ajuns.`)
}
