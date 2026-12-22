import { useDate } from '../lib/date'

export default function BandaDemo() {
  const stare = useDate()
  if (stare.faza !== 'gata' || stare.date.provenienta !== 'demo') return null

  return (
    <div className="avertisment" role="note">
      <div className="continut avertisment__interior">
        <strong>Date demonstrative.</strong>
        <span>
          Cifrele sunt generate pentru dezvoltare și nu reprezintă rezultate reale.{' '}
          {/* The build command is for developers; visitors only need to know the figures are not real. */}
          {import.meta.env.DEV ? (
            <>
              Rulează <code>npm run data:build</code> peste rapoartele ANCE pentru datele oficiale.
            </>
          ) : (
            'Nu le folosi pentru a alege un liceu.'
          )}
        </span>
      </div>
    </div>
  )
}
