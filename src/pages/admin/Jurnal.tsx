import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { dataOra, useCerere, type IntrareJurnal } from '../../lib/admin/api'
import { descrie } from '../../lib/admin/text'
import type { Tema } from '../../lib/useTema'

// The API caps one request at 100 entries.
const LIMITA = 100

export default function Jurnal({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Jurnal de activitate · Administrare')
  const { stare, reincarca } = useCerere<IntrareJurnal[]>(`/api/jurnal?limita=${LIMITA}`)

  return (
    <Cadru titlu="Jurnal de activitate" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Lista intrari={stare.date} />}
    </Cadru>
  )
}

function Lista({ intrari }: { intrari: IntrareJurnal[] }) {
  return (
    <>
      <p className="admin__meta">
        Fiecare acțiune din panou rămâne aici: importuri, decizii, corecții, publicări, autentificări. Jurnalul se poate
        doar completa, nu și modifica.
      </p>

      <section className="panou panou--tabel admin__tabel" aria-label="Intrările din jurnal">
        <div className="admin__derulare">
          <table className="tabel-admin">
            <thead>
              <tr>
                <th scope="col">Când</th>
                <th scope="col">Cine</th>
                <th scope="col">Ce</th>
              </tr>
            </thead>
            <tbody>
              {intrari.map((j) => (
                <tr key={j.id}>
                  <td className="tabel-admin__slab">{dataOra(j.creat_la)}</td>
                  <td>{j.autor}</td>
                  <td>{descrie(j)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {intrari.length === 0 && <p className="gol">Nicio acțiune înregistrată încă.</p>}
      </section>

      <p className="admin__subsol">
        <span>
          {intrari.length === LIMITA
            ? `Ultimele ${LIMITA} de intrări, cele mai noi întâi`
            : 'Toate intrările, cele mai noi întâi'}
        </span>
      </p>
    </>
  )
}
