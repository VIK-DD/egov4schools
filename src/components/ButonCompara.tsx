import { MAX_COMPARATIE, comuta, useSelectie } from '../lib/comparatie'
import type { Liceu } from '../lib/types'

export default function ButonCompara({ liceu, mare = false }: { liceu: Liceu; mare?: boolean }) {
  const selectie = useSelectie()
  const ales = selectie.includes(liceu.id)
  const plin = !ales && selectie.length >= MAX_COMPARATIE

  return (
    <button
      type="button"
      className={`buton buton--comparare ${mare ? 'buton--mare buton--lat' : 'buton--mic'}`}
      aria-pressed={ales}
      aria-disabled={plin || undefined}
      title={plin ? `Poți compara cel mult ${MAX_COMPARATIE} licee` : undefined}
      onClick={() => {
        if (!plin) comuta(liceu.id)
      }}
    >
      <span className="buton__bifa" aria-hidden="true" />
      {mare ? (ales ? 'Adăugat la comparație' : 'Adaugă la comparație') : ales ? 'Adăugat' : 'Compară'}
      <span className="sr-only">
        {' '}
        {liceu.denumire}
        {/* `title` is not read by most screen readers, so the reason the button does nothing is said here too. */}
        {plin && `, indisponibil: poți compara cel mult ${MAX_COMPARATIE} licee`}
      </span>
    </button>
  )
}
