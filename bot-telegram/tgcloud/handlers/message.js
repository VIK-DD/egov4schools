import { chatEchipa, eProprietar, trimite } from '../lib/baza.js'
import {
  comandaEchipa, comandaProprietar, eChatEchipa, mutaGrupul, revendica, seteazaGrupul,
} from '../lib/echipa.js'
import { primesteCompletarea, primesteDescrierea, raspundeTesterului } from '../lib/rapoarte.js'
import {
  alegeTipul, cereDescrierea, citesteTester, intreabaStergerea, meniu, salut, scriePas, urmatoareaMisiune,
} from '../lib/testeri.js'

function citesteComanda(text) {
  const m = /^\/([a-z_]+)(?:@\w+)?(?:\s+([\s\S]*))?$/i.exec(text ?? '')
  return m ? { comanda: m[1].toLowerCase(), argument: (m[2] ?? '').trim() } : null
}

export default async function (message) {
  if (message.migrate_to_chat_id) return mutaGrupul(message.chat.id, message.migrate_to_chat_id)
  if (!message.from || message.from.is_bot) return
  const cmd = citesteComanda(message.text)
  if (message.chat.type === 'private') return inPrivat(message, cmd)
  return inGrup(message, cmd)
}

async function inGrup(message, cmd) {
  if (cmd?.comanda === 'echipa') {
    if (await eProprietar(message.from.id)) await seteazaGrupul(message)
    return
  }
  if (!(await eChatEchipa(message.chat.id))) return
  if (cmd) await comandaEchipa(cmd.comanda, message.chat.id)
  else if (message.reply_to_message) await raspundeTesterului(message)
}

async function inPrivat(message, cmd) {
  const id = message.from.id
  if (cmd?.comanda === 'revendica' && (await revendica(message))) return

  if (await eProprietar(id)) {
    if (cmd && (await comandaProprietar(cmd.comanda, cmd.argument, message))) return
    if (cmd && (await comandaEchipa(cmd.comanda, id))) return
    if (!cmd && message.reply_to_message && (await chatEchipa()) === id && (await raspundeTesterului(message))) return
  }

  const tester = await citesteTester(id)
  if (!tester?.dispozitiv) return salut(id, cmd?.comanda === 'start' ? cmd.argument : '')

  if (cmd) {
    await scriePas(id, null)
    switch (cmd.comanda) {
      case 'misiune': return urmatoareaMisiune(tester)
      case 'problema': return alegeTipul(id)
      case 'idee': return cereDescrierea(id, 'idee')
      case 'sterge': return intreabaStergerea(id)
      default: return meniu(id)
    }
  }
  if (tester.pas?.fel === 'descriere') return primesteDescrierea(message, tester)
  if (tester.pas?.fel === 'completare') return primesteCompletarea(message, tester)
  await trimite(id, 'Ca să ajungă mesajul unde trebuie, alege întâi ce vrei să faci.')
  await meniu(id)
}
