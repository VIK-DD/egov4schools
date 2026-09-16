import { useDate } from '../lib/date'

export default function BandaDemo() {
  const stare = useDate()
  if (stare.faza !== 'gata' || stare.date.provenienta !== 'demo') return null

  return (
    <div className="avertisment" role="note">
      <div className="continut avertisment__interior">
        <strong>Date demonstrative.</strong>
        <span>
          Cifrele sunt generate pentru dezvoltare și nu reprezintă rezultate reale. Rulează{' '}
          <code>npm run data:build</code> peste rapoartele ANCE pentru datele oficiale.
        </span>
      </div>
    </div>
  )
}
