// A small stand-in for Telegram's `sdk`: a real SQLite database built from schema.js,
// and a Bot API that records every call. Only what the bot uses is here.
import { DatabaseSync } from 'node:sqlite'

/* ---- sql and schema ---- */

export function sql(parti, ...valori) {
  return { text: parti.reduce((t, p, i) => `${t}?${p}`), valori }
}

function coloana(tip) {
  return (nume) => {
    const c = { nume, ddl: `${nume} ${tip}` }
    c.primaryKey = (o) => { c.ddl += ` PRIMARY KEY${o?.autoIncrement ? ' AUTOINCREMENT' : ''}`; return c }
    c.notNull = () => { c.ddl += ' NOT NULL'; return c }
    c.default = (v) => {
      c.ddl += ` DEFAULT ${v?.text ?? (typeof v === 'string' ? `'${v}'` : Number(v))}`
      return c
    }
    return c
  }
}
export const integer = coloana('INTEGER')
export const text = coloana('TEXT')
export const boolean = coloana('INTEGER')
export const json = coloana('TEXT')
export const primaryKey = ({ columns }) => ({ ddl: `PRIMARY KEY (${columns.map((c) => c.nume).join(', ')})` })
export const index = (nume) => ({ on: (...c) => ({ index: nume, coloane: c.map((x) => x.nume).join(', ') }) })

export function table(nume, coloane, extra = () => ({})) {
  const reguli = Object.values(extra(coloane))
  const linii = [...Object.values(coloane), ...reguli.filter((r) => r.ddl)].map((x) => x.ddl)
  return {
    ddl: [
      `CREATE TABLE ${nume} (${linii.join(', ')})`,
      ...reguli.filter((r) => r.index).map((r) => `CREATE INDEX ${r.index} ON ${nume} (${r.coloane})`),
    ],
  }
}

/* ---- runtime ---- */

let baza
const contoare = new Map()
export const apeluri = []
export const coada = []
export const esecuri = new Map() // chat_id → error thrown by sends to that chat
let urmatorul = 100

export function reseteaza(schema) {
  baza = new DatabaseSync(':memory:')
  for (const t of Object.values(schema)) for (const ddl of t.ddl) baza.exec(ddl)
  contoare.clear()
  apeluri.length = 0
  coada.length = 0
  esecuri.clear()
}

const randuri = (q) => baza.prepare(q.text).all(...q.valori).map((r) => ({ ...r }))
export const db = {
  all: async (q) => randuri(q),
  get: async (q) => randuri(q)[0] ?? null,
  run: async (q) => {
    const r = baza.prepare(q.text).run(...q.valori)
    return { rowsAffected: Number(r.changes), lastInsertRowid: Number(r.lastInsertRowid), rows: [] }
  },
}

export class BotApiError extends Error {
  constructor(code, parameters = {}) {
    super(`Bot API ${code}`)
    Object.assign(this, { code, description: `eroare ${code}`, parameters })
  }
}

export const api = new Proxy({}, {
  get: (_, metoda) => async (p) => {
    const eroare = esecuri.get(p.chat_id)
    if (eroare && /^(send|copy)/.test(metoda)) throw eroare
    for (const rand of p.reply_markup?.inline_keyboard ?? []) {
      for (const b of rand) {
        // The limits Telegram enforces on buttons.
        if (b.callback_data && Buffer.byteLength(b.callback_data) > 64) throw new BotApiError(400)
        if (!b.callback_data && !b.url) throw new BotApiError(400)
      }
    }
    if ((p.text ?? '').length > 4096) throw new BotApiError(400)
    apeluri.push({ metoda, ...p })
    return /^(send|copy)/.test(metoda) ? { message_id: ++urmatorul } : true
  },
})

export const cache = {
  incr: async (cheie, d = 1) => {
    contoare.set(cheie, (contoare.get(cheie) ?? 0) + d)
    return contoare.get(cheie)
  },
}

export const tasks = { enqueue: async (nume, input, optiuni = {}) => { coada.push({ nume, input, optiuni }) } }
