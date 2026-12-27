import assert from 'node:assert/strict'
import { beforeEach, test } from 'node:test'
import * as schema from '../tgcloud/schema.js'
import onMessage from '../tgcloud/handlers/message.js'
import onCallback from '../tgcloud/handlers/callback_query.js'
import difuzeaza from '../tgcloud/tasks/difuzeaza.js'
import { MISIUNI } from '../tgcloud/lib/config.js'
import { linkIssue } from '../tgcloud/lib/rapoarte.js'
import { BotApiError, apeluri, coada, db, esecuri, reseteaza, sql } from './sdk-fals.js'

const VIK = 1
const ANA = 2
const ION = 3
const GRUP = -100500
let mesaj = 1000

beforeEach(() => reseteaza(schema))

/** What was sent to a chat since the last look. */
function primite(chat) {
  const ale = apeluri.filter((a) => a.chat_id === chat && /^(send|copy)/.test(a.metoda))
  for (const a of ale) apeluri.splice(apeluri.indexOf(a), 1)
  return ale
}
const texte = (chat) => primite(chat).map((a) => a.text ?? `[copie ${a.message_id}]`).join('\n')
const butoane = (a) => (a.reply_markup?.inline_keyboard ?? []).flat()

const scrie = (de, text, extra = {}) => onMessage({
  message_id: ++mesaj, from: { id: de, is_bot: false }, chat: { id: de, type: 'private' }, text, ...extra,
})
const inGrup = (de, text, extra = {}) => scrie(de, text, { chat: { id: GRUP, type: 'supergroup' }, ...extra })
const apasa = (de, data, chat = de) => onCallback({
  id: 'q', from: { id: de }, data, message: { message_id: 5, chat: { id: chat } },
})

async function inscrie(id, dispozitiv = 'android', sursa = '') {
  await scrie(id, `/start ${sursa}`)
  await apasa(id, `rol:parinte:${sursa}`)
  await apasa(id, `disp:${dispozitiv}`)
}
async function lanseaza() {
  await scrie(VIK, '/revendica')
  await scrie(VIK, '/link https://beta.exemplu.md/')
  await scrie(VIK, '/lanseaza')
  await apasa(VIK, 'difuzeaza:1')
  await ruleazaCoada()
}
async function ruleazaCoada() {
  const pauze = []
  while (coada.length) {
    const { input, optiuni } = coada.shift()
    pauze.push(optiuni.delay)
    await difuzeaza(input)
  }
  return pauze
}

test('nothing is stored before the person picks a role', async () => {
  await scrie(ANA, '/start instagram')
  assert.equal((await db.all(sql`SELECT * FROM testeri`)).length, 0)
  const [salut] = primite(ANA)
  assert.match(salut.text, /\/sterge/)
  await apasa(ANA, butoane(salut)[0].callback_data)
  await apasa(ANA, 'disp:iphone')
  const t = await db.get(sql`SELECT * FROM testeri`)
  assert.deepEqual([t.id, t.rol, t.dispozitiv, t.sursa], [ANA, 'parinte', 'iphone', 'instagram'])
  assert.match(texte(ANA), /31 ianuarie 2027/)
})

test('a hostile start parameter is cleaned and still fits in a button', async () => {
  await scrie(ANA, `/start ${'a:b/ș'.repeat(40)}`)
  assert.match(butoane(primite(ANA)[0])[0].callback_data, /^rol:parinte:[ab]{24}$/)
})

test('before launch there are no missions, but ideas work', async () => {
  await inscrie(ANA)
  primite(ANA)
  await scrie(ANA, '/misiune')
  assert.match(texte(ANA), /începe pe/)
  await apasa(ANA, 'tip:idee')
  await scrie(ANA, 'Vreau hartă')
  assert.equal((await db.get(sql`SELECT tip FROM rapoarte`)).tip, 'idee')
})

test('only the first /revendica wins, and only the owner has owner commands', async () => {
  await scrie(VIK, '/revendica')
  await scrie(ION, '/revendica')
  await scrie(ION, '/link https://rau.exemplu.com')
  await inGrup(ION, '/echipa')
  await apasa(ION, 'difuzeaza:1')
  const setari = await db.all(sql`SELECT * FROM setari`)
  assert.deepEqual(setari, [{ cheie: 'proprietar', valoare: '1' }])
})

test('launch needs a link, reaches everyone once and reports the count', async () => {
  for (let i = 10; i < 55; i++) await inscrie(i)
  await scrie(VIK, '/revendica')
  await scrie(VIK, '/lanseaza')
  assert.match(texte(VIK), /Pune întâi adresa/)
  await scrie(VIK, '/link https://beta.exemplu.md/')
  await scrie(VIK, '/lanseaza')
  assert.match(texte(VIK), /45 testeri/)
  apeluri.length = 0
  await apasa(VIK, 'difuzeaza:1')
  await apasa(VIK, 'difuzeaza:1')
  assert.equal(coada.length, 1)
  await ruleazaCoada()
  for (let i = 10; i < 55; i++) {
    const m = primite(i)
    assert.equal(m.length, 1)
    assert.equal(butoane(m[0])[0].url, 'https://beta.exemplu.md')
  }
  assert.match(texte(VIK), /Gata: 45 au primit mesajul, la 0/)
})

test('a broadcast waits out a 429 without skipping anyone, and drops who blocked the bot', async () => {
  await inscrie(ANA)
  await inscrie(ION)
  await inscrie(4)
  await scrie(VIK, '/revendica')
  await scrie(VIK, '/anunt', { reply_to_message: { message_id: 77 } })
  apeluri.length = 0
  esecuri.set(ANA, new BotApiError(403))
  esecuri.set(ION, new BotApiError(429, { retry_after: 7 }))
  await apasa(VIK, 'difuzeaza:1')
  await difuzeaza(coada.shift().input)
  assert.equal(coada[0].optiuni.delay, 8)
  esecuri.delete(ION)
  await ruleazaCoada()
  assert.equal(texte(ION), '[copie 77]')
  assert.equal(texte(4), '[copie 77]')
  assert.match(texte(VIK), /Gata: 2 au primit mesajul, la 1/)
  assert.equal((await db.get(sql`SELECT activ FROM testeri WHERE id = ${ANA}`)).activ, 0)
})

test('missions come in order, skip phone-only ones on a computer, and end', async () => {
  await lanseaza()
  await inscrie(ANA, 'calculator')
  primite(ANA)
  await scrie(ANA, '/misiune')
  const vazute = []
  for (let i = 0; i < 20; i++) {
    const m = primite(ANA).at(-1)
    const rez = butoane(m).find((b) => b.callback_data?.startsWith('rez:'))
    if (!rez) break
    vazute.push(rez.callback_data.split(':')[1])
    await apasa(ANA, rez.callback_data)
  }
  assert.deepEqual(vazute, MISIUNI.filter((m) => !m.doar).map((m) => m.id))
})

test('a failed mission becomes a report the team can answer, and the tester can reply', async () => {
  await lanseaza()
  await inGrup(VIK, '/echipa')
  await inscrie(ANA)
  await apasa(ANA, 'rez:S1:nu')
  primite(GRUP)
  await scrie(ANA, 'Căutarea nu găsește nimic')
  const [raport] = primite(GRUP)
  assert.match(raport.text, /^#1 🚫 Ceva nu merge\nPărinte · Android · misiunea S1\n\nCăutarea/)
  assert.doesNotMatch(JSON.stringify(raport), /"from"|username/)

  const { mesaj_id: idMesaj } = await db.get(sql`SELECT mesaj_id FROM legaturi`)
  primite(ANA)
  await inGrup(ION, 'Ce ai scris în căutare?', { reply_to_message: { message_id: idMesaj } })
  const raspuns = primite(ANA)
  assert.match(raspuns[0].text, /numărul 1/)
  await apasa(ANA, butoane(raspuns[1])[0].callback_data)
  await scrie(ANA, 'Spiru Haret')
  const [antet, copie] = primite(GRUP)
  assert.equal(antet.text, 'Completare la #1:')
  assert.equal(copie.from_chat_id, ANA)
})

test('chatter in the group that is not a reply to a report goes nowhere', async () => {
  await lanseaza()
  await inGrup(VIK, '/echipa')
  await inscrie(ANA)
  primite(ANA)
  await inGrup(ION, 'salut', { reply_to_message: { message_id: 424242 } })
  assert.equal(texte(ANA), '')
})

test('resolved thanks the tester once; closed says nothing; outsiders cannot press', async () => {
  await lanseaza()
  await inscrie(ANA)
  for (const t of ['unu', 'doi']) {
    await apasa(ANA, 'tip:aspect')
    await scrie(ANA, t)
  }
  primite(ANA)
  await apasa(ION, 'rezolvat:1')
  assert.equal(texte(ANA), '')
  await apasa(VIK, 'rezolvat:1')
  await apasa(VIK, 'rezolvat:1')
  assert.equal(primite(ANA).length, 1)
  await apasa(VIK, 'inchide:2')
  assert.equal(texte(ANA), '')
  await scrie(VIK, '/rapoarte')
  assert.match(texte(VIK), /Nu e niciun raport deschis/)
})

test('a tester cannot continue somebody else\'s report', async () => {
  await lanseaza()
  await inscrie(ANA)
  await inscrie(ION)
  await apasa(ANA, 'tip:neclar')
  await scrie(ANA, 'text')
  await apasa(ION, 'raspunde:1')
  assert.equal((await db.get(sql`SELECT pas FROM testeri WHERE id = ${ION}`)).pas, null)
})

test('a screenshot without words asks for words; with a caption it reaches the team', async () => {
  await lanseaza()
  await inscrie(ANA)
  await apasa(ANA, 'tip:aspect')
  primite(ANA)
  await scrie(ANA, undefined, { photo: [{}] })
  assert.match(texte(ANA), /în cuvinte/)
  primite(VIK)
  await scrie(ANA, undefined, { photo: [{}], caption: 'Butonul iese din ecran' })
  assert.match(texte(VIK), /Butonul iese[\s\S]*Completare la #1[\s\S]*\[copie/)
})

test('/sterge removes the person and keeps the report anonymous', async () => {
  await lanseaza()
  await inscrie(ANA)
  await apasa(ANA, 'rez:S1:nu')
  await scrie(ANA, 'text')
  await apasa(ANA, 'sterge:da')
  assert.equal(await db.get(sql`SELECT * FROM testeri WHERE id = ${ANA}`), null)
  assert.equal(await db.get(sql`SELECT * FROM rezultate`), null)
  assert.equal((await db.get(sql`SELECT tester_id FROM rapoarte`)).tester_id, null)
  await scrie(VIK, 'răspuns', { reply_to_message: { message_id: (await db.get(sql`SELECT mesaj_id FROM legaturi`)).mesaj_id } })
  assert.match(texte(VIK), /și-a șters datele/)
})

test('a very long report still fits in one team message, a flood is stopped', async () => {
  await lanseaza()
  await inscrie(ANA)
  for (let i = 0; i < 20; i++) {
    await apasa(ANA, 'tip:aspect')
    await scrie(ANA, 'ș'.repeat(4096))
  }
  assert.equal((await db.get(sql`SELECT count(*) AS n FROM rapoarte`)).n, 15)
  assert.equal(primite(VIK).filter((m) => /Arată ciudat/.test(m.text)).length, 15)
})

test('the group keeps working after Telegram turns it into a supergroup', async () => {
  await lanseaza()
  await scrie(VIK, '/echipa', { chat: { id: -5, type: 'group' } })
  await onMessage({ message_id: 1, chat: { id: -5, type: 'group' }, migrate_to_chat_id: GRUP })
  await inGrup(ION, '/statistici')
  assert.match(texte(GRUP), /Testeri: 0/)
})

test('statistics count sources, missions and open reports', async () => {
  await lanseaza()
  await inscrie(ANA, 'android', 'instagram')
  await inscrie(ION)
  await apasa(ANA, 'rez:S1:ok')
  await apasa(ION, 'rez:S1:greu')
  await scrie(ION, 'greu')
  primite(VIK)
  await scrie(VIK, '/statistici')
  const t = texte(VIK)
  assert.match(t, /Testeri: 2 \(activi: 2\)/)
  assert.match(t, /instagram 1/)
  assert.match(t, /Rapoarte: 1 \(deschise: 1\)/)
  assert.match(t, /S1: 1 \/ 1 \/ 0/)
})

test('issue links match the form fields in .github/ISSUE_TEMPLATE', async () => {
  const { readFileSync } = await import('node:fs')
  for (const tip of ['idee', 'cifra', 'nu_merge']) {
    const url = new URL(linkIssue({ tip, text: 'ș'.repeat(4000), dispozitiv: 'iphone', misiune: 'S1' }))
    assert.ok(url.href.length < 2048)
    const campuri = [...url.searchParams.keys()].filter((k) => k !== 'template')
    const sablon = readFileSync(new URL(`../../.github/ISSUE_TEMPLATE/${url.searchParams.get('template')}`, import.meta.url), 'utf8')
    for (const c of campuri) assert.match(sablon, new RegExp(`id: ${c}\\n`))
  }
})
