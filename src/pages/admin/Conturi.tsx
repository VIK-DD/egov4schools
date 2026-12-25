import { useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare, useCont } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, dataOra, useCerere, type ContApi, type Rol } from '../../lib/admin/api'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const ROLURI: Record<Rol, string> = { operator: 'Operator', administrator: 'Administrator' }

export default function Conturi({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Conturi · Administrare')
  const { stare, reincarca } = useCerere<ContApi[]>('/api/conturi')

  return (
    <Cadru titlu="Conturi" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Lista conturi={stare.date} onSchimbat={reincarca} />}
    </Cadru>
  )
}

/** The hour alone, or the date and hour when the lock ends on another day (just before midnight). */
function panaLa(iso: string): string {
  const d = new Date(iso)
  return d.toDateString() === new Date().toDateString()
    ? d.toLocaleTimeString('ro-MD', { hour: '2-digit', minute: '2-digit' })
    : dataOra(iso)
}

function Lista({ conturi, onSchimbat }: { conturi: ContApi[]; onSchimbat: () => void }) {
  const { cont: eu } = useCont()
  const [eroare, setEroare] = useState<string | null>(null)
  const [ocupat, setOcupat] = useState<string | null>(null)

  async function actiune(email: string, cale: string, corp?: unknown) {
    setOcupat(email)
    setEroare(null)
    try {
      await cere(`/api/conturi/${encodeURIComponent(email)}${cale}`, { metoda: corp ? 'PATCH' : 'POST', corp })
      onSchimbat()
    } catch (e) {
      setEroare(e instanceof EroareApi ? e.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
    } finally {
      setOcupat(null)
    }
  }

  const active = conturi.filter((c) => c.activ).length

  return (
    <>
      <p className="admin__meta">
        Un cont nou se creează din linia de comandă, ca parola s-o tasteze doar omul care o va folosi:{' '}
        <code>python -m app.cli creeaza-utilizator --email … --nume … --rol operator</code>. Aici îl dezactivezi, îi schimbi
        rolul sau îl deblochezi după prea multe parole greșite.
      </p>
      {eroare && (
        <p className="steag-atentie" role="alert">
          {eroare}
        </p>
      )}

      <section className="panou panou--tabel admin__tabel" aria-label="Conturile panoului">
        <div className="admin__derulare">
          <table className="tabel-admin">
            <thead>
              <tr>
                <th scope="col">Cont</th>
                <th scope="col">Rol</th>
                <th scope="col">Stare</th>
                <th scope="col">Creat</th>
                <th scope="col">Acțiuni</th>
              </tr>
            </thead>
            <tbody>
              {conturi.map((c) => {
                const sine = c.email === eu.email
                const blocat = ocupat === c.email
                return (
                  <tr key={c.email}>
                    <th scope="row">
                      {c.nume}
                      {sine && <span className="admin__meta"> (tu)</span>}
                      <div className="admin__meta">{c.email}</div>
                    </th>
                    <td>
                      <AlegeRol
                        // Reset to the saved role whenever it changes on the server.
                        key={c.rol}
                        cont={c}
                        dezactivat={sine || blocat}
                        sine={sine}
                        onSalveaza={(rol) => void actiune(c.email, '', { rol })}
                      />
                    </td>
                    <td>
                      {!c.activ ? (
                        <span className="insigna insigna--neutru">dezactivat</span>
                      ) : c.blocat ? (
                        <span className="insigna insigna--atentie">
                          blocat până la {panaLa(c.blocat_pana_la ?? '')}
                        </span>
                      ) : (
                        <span className="insigna insigna--pozitiv">activ</span>
                      )}
                    </td>
                    <td className="tabel-admin__slab">{dataOra(c.creat_la)}</td>
                    <td>
                      <div className="admin__actiuni">
                        {c.blocat && c.activ && (
                          <button type="button" className="buton buton--secundar buton--mic" disabled={blocat} onClick={() => void actiune(c.email, '/deblocare')}>
                            Deblochează<span className="sr-only"> contul lui {c.nume}</span>
                          </button>
                        )}
                        {c.activ ? (
                          !sine && (
                            <button type="button" className="buton buton--fantoma buton--mic" disabled={blocat} onClick={() => void actiune(c.email, '/dezactivare')}>
                              Dezactivează<span className="sr-only"> contul lui {c.nume}</span>
                            </button>
                          )
                        ) : (
                          <button type="button" className="buton buton--secundar buton--mic" disabled={blocat} onClick={() => void actiune(c.email, '/activare')}>
                            Reactivează<span className="sr-only"> contul lui {c.nume}</span>
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </section>

      <p className="admin__subsol">
        <span>
          {acord(conturi.length, 'cont', 'conturi')} · {acord(active, 'activ', 'active')} · un cont dezactivat iese imediat din
          toate sesiunile
        </span>
      </p>
    </>
  )
}

/**
 * The role changes only on "Salvează". Saving on every change of the select meant that moving
 * through it with the arrow keys, which some browsers report as changes, granted or removed
 * administrator rights one keystroke at a time.
 */
function AlegeRol({
  cont,
  dezactivat,
  sine,
  onSalveaza,
}: {
  cont: ContApi
  dezactivat: boolean
  sine: boolean
  onSalveaza: (rol: Rol) => void
}) {
  const [rol, setRol] = useState<Rol>(cont.rol)
  return (
    <div className="admin__actiuni">
      <label className="filtru-admin">
        <span className="sr-only">Rolul lui {cont.nume}</span>
        <select
          className="camp camp--select"
          value={rol}
          disabled={dezactivat}
          title={sine ? 'Rolul tău îl schimbă alt administrator' : undefined}
          onChange={(e) => setRol(e.target.value as Rol)}
        >
          {Object.entries(ROLURI).map(([cod, eticheta]) => (
            <option key={cod} value={cod}>
              {eticheta}
            </option>
          ))}
        </select>
      </label>
      {rol !== cont.rol && (
        <button type="button" className="buton buton--secundar buton--mic" disabled={dezactivat} onClick={() => onSalveaza(rol)}>
          Salvează<span className="sr-only"> rolul lui {cont.nume}</span>
        </button>
      )}
    </div>
  )
}
