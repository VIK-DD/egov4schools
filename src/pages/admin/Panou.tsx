import Cadru from '../../components/admin/Cadru'
import { useTitlu } from '../../components/Pagina'
import { JURNAL, PANOU, ULTIMUL_IMPORT, type StareImport } from '../../lib/admin/demo'
import { numar } from '../../lib/format'
import { Legatura } from '../../lib/router'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

const STARI: Record<StareImport, { eticheta: string; ton: string }> = {
  finalizat: { eticheta: 'finalizat', ton: 'pozitiv' },
  procesare: { eticheta: 'în procesare', ton: 'atentie' },
  revizuire: { eticheta: 'așteaptă revizuire', ton: 'atentie' },
  eroare: { eticheta: 'eroare', ton: 'negativ' },
}

export default function Panou({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Panou · Administrare')

  const r = ULTIMUL_IMPORT.randuri
  const total = r.automate + r.revizuire + r.respinse
  const stare = STARI[ULTIMUL_IMPORT.stare]

  return (
    <Cadru titlu="Panou" tema={tema} onTema={onTema}>
      <div className="grila grila--kpi">
        <Stat
          valoare={numar(PANOU.institutii.total)}
          eticheta="instituții în registru"
          nota={`↑ +${PANOU.institutii.noi} în sesiunea ${PANOU.sesiune}`}
        />
        <Stat
          valoare={numar(PANOU.sesiuniImportate.total)}
          eticheta="sesiuni importate"
          nota={`${PANOU.sesiuniImportate.de} – ${PANOU.sesiuniImportate.pana}`}
          slab
        />
        <Stat
          valoare={numar(PANOU.revizuire)}
          eticheta="în coada de revizuire"
          nota="necesită decizie umană"
          ton="atentie"
        />
        <Stat
          valoare={numar(PANOU.documente.total)}
          eticheta="documente MEC"
          nota={`ultimul: ${PANOU.documente.ultimul}`}
          slab
        />
      </div>

      <div className="grila grila--2">
        <section className="panou panou--mic" aria-labelledby="titlu-ultimul-import">
          <div className="admin__cap">
            <h2 id="titlu-ultimul-import" className="panou__subtitlu">
              Ultimul import
            </h2>
            <span className={`insigna insigna--${stare.ton}`}>{stare.eticheta}</span>
          </div>

          <p className="admin__fisier">{ULTIMUL_IMPORT.fisier}</p>
          <p className="admin__meta">
            Încărcat de {ULTIMUL_IMPORT.incarcatDe} · {ULTIMUL_IMPORT.incarcatLa}
          </p>

          <div
            className="bara-stivuita"
            role="img"
            aria-label={`Din ${acord(total, 'rând', 'rânduri')}: ${r.automate} potrivite automat, ${r.revizuire} la revizuire, ${r.respinse} respinse`}
          >
            <span className="bara-stivuita__seg bara-stivuita__seg--pozitiv" style={{ flexGrow: r.automate }} />
            <span className="bara-stivuita__seg bara-stivuita__seg--atentie" style={{ flexGrow: r.revizuire }} />
            <span className="bara-stivuita__seg bara-stivuita__seg--negativ" style={{ flexGrow: r.respinse }} />
          </div>

          <ul className="legenda">
            <RandLegenda ton="pozitiv" eticheta="Potrivite automat" valoare={r.automate} />
            <RandLegenda ton="atentie" eticheta="Trimise la revizuire" valoare={r.revizuire} />
            <RandLegenda ton="negativ" eticheta="Respinse (rânduri invalide)" valoare={r.respinse} />
          </ul>

          <Legatura className="buton buton--primar buton--lat" la="/admin/revizuire">
            Deschide coada de revizuire ({PANOU.revizuire})
          </Legatura>
        </section>

        <section className="panou panou--mic" aria-labelledby="titlu-jurnal">
          <h2 id="titlu-jurnal" className="panou__subtitlu">
            Jurnal de activitate
          </h2>
          <ol className="jurnal">
            {JURNAL.map((j) => (
              <li key={j.id} className="jurnal__intrare">
                <span className="jurnal__ora">{j.ora}</span>
                <span className="jurnal__text">
                  <span className="jurnal__autor">{j.autor}</span>
                  <span className="jurnal__actiune">{j.actiune}</span>
                </span>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </Cadru>
  )
}

function Stat({
  valoare,
  eticheta,
  nota,
  ton,
  slab = false,
}: {
  valoare: string
  eticheta: string
  nota: string
  ton?: 'atentie'
  slab?: boolean
}) {
  return (
    <div className="kpi">
      <span className="kpi__valoare">{valoare}</span>
      <span className="kpi__eticheta">{eticheta}</span>
      <span className={`kpi__nota${ton === 'atentie' ? ' kpi__nota--atentie' : slab ? ' kpi__nota--slab' : ''}`}>
        {nota}
      </span>
    </div>
  )
}

function RandLegenda({ ton, eticheta, valoare }: { ton: string; eticheta: string; valoare: number }) {
  return (
    <li className="legenda__rand">
      <span className={`legenda__punct legenda__punct--${ton}`} aria-hidden="true" />
      <span className="legenda__eticheta">{eticheta}</span>
      <span className="legenda__valoare">{numar(valoare)}</span>
    </li>
  )
}
