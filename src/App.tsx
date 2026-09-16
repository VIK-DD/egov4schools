import { useEffect, useState } from 'react'
import Antet from './components/Antet'
import Subsol from './components/Subsol'
import LiceeList from './pages/LiceeList'
import type { Dataset } from './lib/types'
import { useTema } from './lib/useTema'

type Stare =
  | { faza: 'incarcare' }
  | { faza: 'gata'; date: Dataset }
  | { faza: 'eroare'; mesaj: string }

export default function App() {
  const { tema, setTema } = useTema()
  const [stare, setStare] = useState<Stare>({ faza: 'incarcare' })

  useEffect(() => {
    let anulat = false
    fetch(`${import.meta.env.BASE_URL}data/licee.json`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`)
        return r.json() as Promise<Dataset>
      })
      .then((date) => {
        if (!anulat) setStare({ faza: 'gata', date })
      })
      .catch((e: unknown) => {
        if (!anulat) {
          setStare({
            faza: 'eroare',
            mesaj:
              e instanceof Error
                ? `${e.message} — rulează "npm run data:build" ca să generezi public/data/licee.json`
                : 'Eroare necunoscută',
          })
        }
      })
    return () => {
      anulat = true
    }
  }, [])

  return (
    <div className="app">
      {stare.faza === 'gata' && stare.date.provenienta === 'demo' && (
        <div className="avertisment">
          <div className="continut avertisment__interior">
            <strong>Date demonstrative.</strong>
            <span>
              Cifrele de mai jos sunt generate pentru dezvoltare și nu reprezintă rezultate reale.
              Rulează <code>npm run data:build</code> peste rapoartele ANCE pentru datele oficiale.
            </span>
          </div>
        </div>
      )}

      <Antet tema={tema} onTema={setTema} />

      <main>
        {stare.faza === 'incarcare' && (
          <div className="continut" style={{ padding: 'var(--spacing-80) 0' }}>
            Se încarcă datele…
          </div>
        )}

        {stare.faza === 'eroare' && (
          <div className="continut" style={{ padding: 'var(--spacing-80) 0' }}>
            <h1 className="titlu__h1">Datele nu au putut fi încărcate</h1>
            <p className="titlu__sub">{stare.mesaj}</p>
          </div>
        )}

        {stare.faza === 'gata' && <LiceeList date={stare.date} />}
      </main>

      <Subsol />
    </div>
  )
}
