import { createContext, useContext, useState, type FormEvent, type ReactNode } from 'react'
import { EroareApi, cere, useCerere, type Cont } from '../../lib/admin/api'

interface ContextCont {
  cont: Cont
  iesire: () => Promise<void>
}

const Context = createContext<ContextCont | null>(null)

export function useCont(): ContextCont {
  const c = useContext(Context)
  if (!c) throw new Error('useCont în afara porții de autentificare')
  return c
}

/** Nothing of the panel renders until the API says who is signed in. */
export default function Poarta({ children }: { children: ReactNode }) {
  const { stare, reincarca } = useCerere<Cont>('/api/autentificare')

  if (stare.faza === 'incarcare') return null
  if (stare.faza === 'eroare') {
    return stare.stare === 401 ? <Conectare onConectat={reincarca} /> : <Indisponibil mesaj={stare.mesaj} onReincearca={reincarca} />
  }

  async function iesire() {
    await cere('/api/autentificare', { metoda: 'DELETE' }).catch(() => undefined)
    reincarca()
  }

  return <Context.Provider value={{ cont: stare.date, iesire }}>{children}</Context.Provider>
}

function Conectare({ onConectat }: { onConectat: () => void }) {
  const [eroare, setEroare] = useState<string | null>(null)
  const [trimite, setTrimite] = useState(false)

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const date = new FormData(e.currentTarget)
    setTrimite(true)
    setEroare(null)
    try {
      await cere('/api/autentificare', { metoda: 'POST', corp: { email: date.get('email'), parola: date.get('parola') } })
      onConectat()
    } catch (err) {
      setEroare(err instanceof EroareApi ? err.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
      setTrimite(false)
    }
  }

  return (
    <main className="procesare procesare--pagina">
      <form className="panou procesare__card formular" onSubmit={laTrimitere} aria-labelledby="titlu-conectare">
        <div>
          <h1 id="titlu-conectare" className="procesare__titlu">
            Administrare eGov4Schools
          </h1>
          <p className="admin__meta">Conturile se creează doar din linia de comandă, de un administrator.</p>
        </div>
        <label className="formular__camp">
          <span className="formular__eticheta">E-mail</span>
          <input className="camp" name="email" type="email" autoComplete="username" maxLength={320} required />
        </label>
        <label className="formular__camp">
          <span className="formular__eticheta">Parolă</span>
          <input className="camp" name="parola" type="password" autoComplete="current-password" maxLength={1024} required />
        </label>
        {eroare && (
          <p className="steag-atentie" role="alert">
            {eroare}
          </p>
        )}
        <button type="submit" className="buton buton--primar buton--lat" disabled={trimite}>
          {/* Hashing takes a moment on the server; the label says the click was taken. */}
          {trimite ? 'Se verifică…' : 'Intră în cont'}
        </button>
      </form>
    </main>
  )
}

function Indisponibil({ mesaj, onReincearca }: { mesaj: string; onReincearca: () => void }) {
  return (
    <main className="procesare procesare--pagina">
      <section className="panou procesare__card" role="alert">
        <h1 className="procesare__titlu">Panoul nu poate porni</h1>
        <p className="admin__meta">{mesaj}</p>
        <button type="button" className="buton buton--secundar" onClick={onReincearca}>
          Încearcă din nou
        </button>
      </section>
    </main>
  )
}

export function Incarcare() {
  return <p className="admin__meta" role="status">Se încarcă…</p>
}

export function Eroare({ mesaj, onReincearca }: { mesaj: string; onReincearca?: () => void }) {
  return (
    <div className="gol" role="alert">
      <p>{mesaj}</p>
      {onReincearca && (
        <button type="button" className="buton buton--secundar" onClick={onReincearca}>
          Încearcă din nou
        </button>
      )}
    </div>
  )
}

