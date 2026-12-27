import { table, integer, text, boolean, json, index, primaryKey, sql } from 'sdk/db'

// The only personal data here is the numeric Telegram id (testeri.id), needed to write back.
// Names and @usernames are never stored. /sterge removes the row and unlinks the reports.
export const testeri = table('testeri', {
  id: integer('id').primaryKey(),
  rol: text('rol').notNull(),
  dispozitiv: text('dispozitiv'),
  sursa: text('sursa'),
  activ: boolean('activ').notNull().default(true),
  pas: json('pas'),
  creatLa: integer('creat_la').notNull().default(sql`(unixepoch())`),
})

export const rapoarte = table('rapoarte', {
  id: integer('id').primaryKey({ autoIncrement: true }),
  testerId: integer('tester_id'),
  tip: text('tip').notNull(),
  misiune: text('misiune'),
  text: text('text').notNull(),
  rol: text('rol'),
  dispozitiv: text('dispozitiv'),
  stare: text('stare').notNull().default('deschis'),
  creatLa: integer('creat_la').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  stareIdx: index('idx_rapoarte_stare').on(t.stare),
}))

// Which team message belongs to which report, so a reply finds its tester.
// Keyed by chat too: message ids restart when a group becomes a supergroup.
export const legaturi = table('legaturi', {
  chatId: integer('chat_id').notNull(),
  mesajId: integer('mesaj_id').notNull(),
  raportId: integer('raport_id').notNull(),
}, (t) => ({
  pk: primaryKey({ columns: [t.chatId, t.mesajId] }),
}))

export const rezultate = table('rezultate', {
  testerId: integer('tester_id').notNull(),
  misiune: text('misiune').notNull(),
  rezultat: text('rezultat').notNull(),
  creatLa: integer('creat_la').notNull().default(sql`(unixepoch())`),
}, (t) => ({
  pk: primaryKey({ columns: [t.testerId, t.misiune] }),
}))

export const difuzari = table('difuzari', {
  id: integer('id').primaryKey({ autoIncrement: true }),
  tip: text('tip').notNull(),
  dinChat: integer('din_chat'),
  mesajId: integer('mesaj_id'),
  stare: text('stare').notNull().default('pregatita'),
  trimise: integer('trimise').notNull().default(0),
  esuate: integer('esuate').notNull().default(0),
})

export const setari = table('setari', {
  cheie: text('cheie').primaryKey(),
  valoare: text('valoare').notNull(),
})
