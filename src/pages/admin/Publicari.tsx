import { useState, type FormEvent } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare, useCont } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, dataOra, useCerere, type PublicareApi } from '../../lib/admin/api'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

export default function Publicari({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Publicări · Administrare')
  const { stare, reincarca } = useCerere<PublicareApi[]>('/api/publicari?limita=200')

  return (
    <Cadru titlu="Publicări" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Lista publicari={stare.date} onRetrasa={reincarca} />}
    </Cadru>
  )
}

function eticheta(p: PublicareApi): { text: string; ton: string } {
  if (p.live) return { text: 'live pe site', ton: 'pozitiv' }
  if (p.retrasa) return { text: 'retrasă', ton: 'negativ' }
  return { text: 'versiune anterioară', ton: 'neutru' }
}

function Lista({ publicari, onRetrasa }: { publicari: PublicareApi[]; onRetrasa: () => void }) {
  const { cont } = useCont()
  const live = publicari.find((p) => p.live)

  return (
    <>
      <p className="admin__meta">
        {live
          ? `Site-ul public servește versiunea v${live.versiune} (sesiunea ${live.sesiune_an}). Fiecare versiune cuprinde toate sesiunile publicate până la ea.`
          : 'Nicio versiune nu e live: site-ul public arată datele demonstrative, cu banda de avertisment.'}
      </p>

      <section className="panou panou--tabel admin__tabel" aria-label="Versiunile publicate">
        <div className="admin__derulare">
          <table className="tabel-admin">
            <thead>
              <tr>
                <th scope="col">Versiune</th>
                <th scope="col">Sesiune și raport</th>
                <th scope="col">Publicată</th>
                <th scope="col">Stare</th>
                <th scope="col">Amprentă</th>
              </tr>
            </thead>
            <tbody>
              {publicari.map((p) => {
                const e = eticheta(p)
                return (
                  <tr key={p.versiune}>
                    <th scope="row">v{p.versiune}</th>
                    <td>
                      {p.sesiune_an} · <span className="tabel-admin__slab">{p.nume_fisier}</span>
                      {p.nota && <div className="admin__meta">{p.nota}</div>}
                    </td>
                    <td className="tabel-admin__slab">{dataOra(p.creat_la)}</td>
                    <td>
                      <span className={`insigna insigna--${e.ton}`}>{e.text}</span>
                    </td>
                    <td className="tabel-admin__slab" title={p.sha256}>
                      {p.sha256.slice(0, 12)}…
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        {publicari.length === 0 && <p className="gol">Nimic publicat încă. Se publică din coada de revizuire, după „Marchează pregătit”.</p>}
      </section>

      {/* Keyed by version: once one is retired, the next one starts closed, not as an open form. */}
      {live && cont.rol === 'administrator' && (
        <Retragere
          key={live.versiune}
          live={live}
          // The newest version still standing once this one goes; none means the demo data comes back.
          urmatoarea={publicari.find((p) => !p.retrasa && p.versiune < live.versiune)?.versiune ?? null}
          onRetrasa={onRetrasa}
        />
      )}

      <p className="admin__subsol">
        <span>{acord(publicari.length, 'versiune', 'versiuni')} · se retrage doar versiunea live; cea dinainte revine pe site</span>
      </p>
    </>
  )
}

function Retragere({
  live,
  urmatoarea,
  onRetrasa,
}: {
  live: PublicareApi
  urmatoarea: number | null
  onRetrasa: () => void
}) {
  const [deschis, setDeschis] = useState(false)
  const [eroare, setEroare] = useState<string | null>(null)
  const [ocupat, setOcupat] = useState(false)

  async function laTrimitere(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setOcupat(true)
    setEroare(null)
    try {
      await cere('/api/publicari/retragere', { metoda: 'POST', corp: { motiv: new FormData(e.currentTarget).get('motiv') } })
      onRetrasa()
    } catch (err) {
      setEroare(err instanceof EroareApi ? err.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
      setOcupat(false)
    }
  }

  if (!deschis) {
    return (
      <div className="admin__actiuni">
        <button type="button" className="buton buton--secundar" onClick={() => setDeschis(true)}>
          Retrage versiunea v{live.versiune}
        </button>
      </div>
    )
  }
  return (
    <form className="panou panou--mic formular" onSubmit={laTrimitere} aria-labelledby="titlu-retragere">
      <h2 id="titlu-retragere" className="panou__subtitlu">
        Retrage v{live.versiune}
      </h2>
      <p className="admin__meta">
        Importul sesiunii {live.sesiune_an} trece în „retras”; dacă a înlocuit un import mai vechi, acela redevine publicat.
        {urmatoarea !== null
          ? `Site-ul revine la versiunea v${urmatoarea}.`
          : 'Nu rămâne nicio altă versiune: site-ul revine la datele demonstrative, cu banda de avertisment.'}
      </p>
      <label className="formular__camp">
        <span className="formular__eticheta">Motivul retragerii (apare în jurnal)</span>
        <input className="camp" name="motiv" maxLength={1000} required autoFocus />
      </label>
      {eroare && (
        <p className="steag-atentie" role="alert">
          {eroare}
        </p>
      )}
      <div className="admin__actiuni">
        <button type="submit" className="buton buton--primar" disabled={ocupat}>
          {ocupat ? 'Se retrage…' : 'Retrage definitiv'}
        </button>
        {/* Once sent, the retraction happens whatever this form does; cancelling would only hide it. */}
        <button
          type="button"
          className="buton buton--fantoma"
          disabled={ocupat}
          onClick={() => {
            setDeschis(false)
            setEroare(null)
          }}
        >
          Renunță
        </button>
      </div>
    </form>
  )
}
