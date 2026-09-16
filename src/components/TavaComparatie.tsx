import { MAX_COMPARATIE, goleste, useSelectie } from '../lib/comparatie'
import { Legatura, useRuta } from '../lib/router'

export default function TavaComparatie() {
  const selectie = useSelectie()
  const { ruta } = useRuta()

  if (selectie.length === 0 || ruta.nume === 'comparatie') return null

  return (
    <aside className="tava" aria-label="Licee selectate pentru comparație">
      <span className="tava__numar" aria-live="polite">
        <strong>{selectie.length}</strong> din {MAX_COMPARATIE} licee selectate
      </span>
      <button type="button" className="tava__goleste" onClick={goleste}>
        Golește
      </button>
      <Legatura className="buton buton--primar" la={`/comparatie?licee=${selectie.map(encodeURIComponent).join(',')}`}>
        Compară →
      </Legatura>
    </aside>
  )
}
