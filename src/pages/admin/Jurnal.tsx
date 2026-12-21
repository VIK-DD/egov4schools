import { useState } from 'react'
import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { EroareApi, cere, dataOra, useCerere, type IntrareJurnal } from '../../lib/admin/api'
import { descrie } from '../../lib/admin/text'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

// The API caps one request at 100 entries; older ones come a page at a time.
const LIMITA = 100

export default function Jurnal({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Jurnal de activitate · Administrare')
  const { stare, reincarca } = useCerere<IntrareJurnal[]>(`/api/jurnal?limita=${LIMITA}`)

  return (
    <Cadru titlu="Jurnal de activitate" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Lista primele={stare.date} />}
    </Cadru>
  )
}

function Lista({ primele }: { primele: IntrareJurnal[] }) {
  const [vechi, setVechi] = useState<IntrareJurnal[]>([])
  // A short page means there is nothing older; a full one may be followed by more.
  const [maiSunt, setMaiSunt] = useState(primele.length === LIMITA)
  const [ocupat, setOcupat] = useState(false)
  const [eroare, setEroare] = useState<string | null>(null)
  const intrari = [...primele, ...vechi]

  async function incarcaMaiVechi() {
    const ultima = intrari.at(-1)
    if (!ultima) return
    setOcupat(true)
    setEroare(null)
    try {
      const pagina = await cere<IntrareJurnal[]>(`/api/jurnal?limita=${LIMITA}&inainte_de=${ultima.id}`)
      setVechi((v) => [...v, ...pagina])
      setMaiSunt(pagina.length === LIMITA)
    } catch (e: unknown) {
      setEroare(e instanceof EroareApi ? e.message : 'Serverul nu răspunde. Verifică dacă API-ul rulează.')
    } finally {
      setOcupat(false)
    }
  }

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
        <span role="status">
          {maiSunt
            ? `Ultimele ${acord(intrari.length, 'intrare', 'intrări')}, cele mai noi întâi`
            : 'Toate intrările, cele mai noi întâi'}
          {eroare && ` · ${eroare}`}
        </span>
        {maiSunt && (
          <button type="button" className="buton buton--secundar buton--mic" disabled={ocupat} onClick={() => void incarcaMaiVechi()}>
            {ocupat ? 'Se încarcă…' : 'Intrări mai vechi'}
          </button>
        )}
      </p>
    </>
  )
}
