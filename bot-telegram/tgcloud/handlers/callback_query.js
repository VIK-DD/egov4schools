import { api } from 'sdk'
import { eProprietar, inlocuieste } from '../lib/baza.js'
import { confirmaDifuzarea, eChatEchipa } from '../lib/echipa.js'
import { continuaDiscutia, incheie } from '../lib/rapoarte.js'
import {
  alegeDispozitiv, alegeRol, alegeTipul, cereDescrierea, citesteTester, meniu, noteazaMisiunea, salut, scriePas,
  sterge, urmatoareaMisiune,
} from '../lib/testeri.js'

export default async function (query) {
  // Stops the spinner on the button; an expired query must not block the action.
  await api.answerCallbackQuery({ callback_query_id: query.id }).catch(() => {})
  if (!query.message || !query.data) return
  const [actiune, a, b] = query.data.split(':')

  // Team and owner buttons: checked against the chat or the person, not only where they were shown.
  if (actiune === 'rezolvat' || actiune === 'inchide') {
    const stare = actiune === 'rezolvat' ? 'rezolvat' : 'inchis'
    if (await eChatEchipa(query.message.chat.id)) await incheie(query, Number(a), stare)
    return
  }
  if (actiune === 'difuzeaza') {
    if (await eProprietar(query.from.id)) await confirmaDifuzarea(query, Number(a))
    return
  }
  if (actiune === 'renunta') return inlocuieste(query, 'Nu am trimis nimic.')

  if (actiune === 'rol') return alegeRol(query, a, b)
  const tester = await citesteTester(query.from.id)
  if (!tester) return salut(query.from.id, '')
  if (actiune === 'disp') return alegeDispozitiv(query, a)

  await scriePas(tester.id, null)
  switch (actiune) {
    case 'misiune': return urmatoareaMisiune(tester)
    case 'rez': return noteazaMisiunea(query, tester, a, b)
    case 'problema': return alegeTipul(tester.id)
    case 'tip': return cereDescrierea(tester.id, a)
    case 'raspunde': return continuaDiscutia(tester, Number(a))
    case 'sterge': return a === 'da' ? sterge(query) : inlocuieste(query, 'Bine, nu am șters nimic.')
    default: return meniu(tester.id)
  }
}
