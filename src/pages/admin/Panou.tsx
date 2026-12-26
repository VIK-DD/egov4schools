import Cadru from '../../components/admin/Cadru'
import { Eroare, Incarcare } from '../../components/admin/Poarta'
import { useTitlu } from '../../components/Pagina'
import { dataOra, useCerere, type IntrareJurnal, type PanouApi, type Stare } from '../../lib/admin/api'
import { STARI_IMPORT, descrie, ora } from '../../lib/admin/text'
import { numar } from '../../lib/format'
import { Legatura } from '../../lib/router'
import { acord } from '../../lib/statistici'
import type { Tema } from '../../lib/useTema'

export default function Panou({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  useTitlu('Panou · Administrare')
  const { stare, reincarca } = useCerere<PanouApi>('/api/panou')
  const { stare: jurnal } = useCerere<IntrareJurnal[]>('/api/jurnal?limita=8')

  return (
    <Cadru titlu="Panou" tema={tema} onTema={onTema}>
      {stare.faza === 'incarcare' && <Incarcare />}
      {stare.faza === 'eroare' && <Eroare mesaj={stare.mesaj} onReincearca={reincarca} />}
      {stare.faza === 'gata' && <Continut panou={stare.date} jurnal={jurnal} />}
    </Cadru>
  )
}

function Continut({ panou, jurnal }: { panou: PanouApi; jurnal: Stare<IntrareJurnal[]> }) {
  const sesiuni = panou.sesiuni_publicate
  const imp = panou.ultimul_import

  return (
    <>
      <div className="grila grila--kpi">
        <Stat
          valoare={numar(panou.institutii)}
          eticheta="instituții în registru"
          nota={panou.versiune_live ? `date publice: versiunea v${panou.versiune_live}` : 'nimic publicat încă'}
          slab
        />
        <Stat
          valoare={numar(sesiuni.length)}
          eticheta="sesiuni publicate"
          nota={
            sesiuni.length === 0
              ? 'niciuna încă'
              : sesiuni.length === 1
                ? `sesiunea ${sesiuni[0]}`
                : `${sesiuni[0]} – ${sesiuni[sesiuni.length - 1]}`
          }
          slab
        />
        <Stat
          valoare={numar(panou.randuri_nedecise)}
          eticheta="în coada de revizuire"
          nota="necesită decizie umană"
          ton={panou.randuri_nedecise ? 'atentie' : undefined}
          slab={!panou.randuri_nedecise}
        />
        <Stat
          valoare={numar(panou.importuri_in_revizuire)}
          eticheta="importuri în revizuire"
          nota="până la marcarea ca pregătite"
          slab
        />
      </div>

      <div className="grila grila--2">
        <section className="panou panou--mic" aria-labelledby="titlu-ultimul-import">
          <div className="admin__cap">
            <h2 id="titlu-ultimul-import" className="panou__subtitlu">
              Ultimul import
            </h2>
            {imp && (
              <span className={`insigna insigna--${STARI_IMPORT[imp.stare].ton}`}>{STARI_IMPORT[imp.stare].eticheta}</span>
            )}
          </div>
          {imp ? <UltimulImport imp={imp} /> : <p className="admin__meta">Niciun raport încărcat încă.</p>}
          {/* An empty queue has nothing to open; the documents list is where the import then lives. */}
          <Legatura
            className="buton buton--primar buton--lat"
            la={!imp ? '/admin/import' : panou.importuri_in_revizuire ? '/admin/revizuire' : '/admin/documente'}
          >
            {!imp
              ? 'Încarcă primul raport'
              : panou.importuri_in_revizuire
                ? `Deschide coada de revizuire (${numar(panou.randuri_nedecise)})`
                : 'Vezi documentele'}
          </Legatura>
        </section>

        <section className="panou panou--mic" aria-labelledby="titlu-jurnal">
          <h2 id="titlu-jurnal" className="panou__subtitlu">
            Jurnal de activitate
          </h2>
          {/* A failed or empty journal says so, instead of an empty box that looks like nothing happened. */}
          {jurnal.faza === 'eroare' && <p className="admin__meta">Jurnalul nu a putut fi încărcat: {jurnal.mesaj}</p>}
          {jurnal.faza === 'gata' && jurnal.date.length === 0 && <p className="admin__meta">Nicio acțiune înregistrată încă.</p>}
          <ol className="jurnal">
            {(jurnal.faza === 'gata' ? jurnal.date : []).map((j) => (
              <li key={j.id} className="jurnal__intrare">
                <span className="jurnal__ora">{ora(j.creat_la)}</span>
                <span className="jurnal__text">
                  <span className="jurnal__autor">{j.autor}</span>
                  <span className="jurnal__actiune">{descrie(j)}</span>
                </span>
              </li>
            ))}
          </ol>
          <Legatura className="buton buton--fantoma buton--mic" la="/admin/jurnal">
            Tot jurnalul
          </Legatura>
        </section>
      </div>
    </>
  )
}

function UltimulImport({ imp }: { imp: NonNullable<PanouApi['ultimul_import']> }) {
  const decise = imp.randuri - imp.nedecise - imp.excluse
  return (
    <>
      <p className="admin__fisier">{imp.document.nume_fisier}</p>
      <p className="admin__meta">
        Sesiunea {imp.sesiune_an} · încărcat {dataOra(imp.creat_la)}
      </p>
      {imp.mesaj_eroare && <p className="steag-atentie">{imp.mesaj_eroare}</p>}
      {imp.randuri > 0 && (
        <>
          <div
            className="bara-stivuita"
            role="img"
            aria-label={`Din ${acord(imp.randuri, 'rând', 'rânduri')}: ${decise} decise, ${imp.nedecise} așteaptă decizie, ${imp.excluse} excluse`}
          >
            <span className="bara-stivuita__seg bara-stivuita__seg--pozitiv" style={{ flexGrow: decise }} />
            <span className="bara-stivuita__seg bara-stivuita__seg--atentie" style={{ flexGrow: imp.nedecise }} />
            <span className="bara-stivuita__seg bara-stivuita__seg--negativ" style={{ flexGrow: imp.excluse }} />
          </div>
          <ul className="legenda">
            <RandLegenda ton="pozitiv" eticheta={`Decise (${numar(imp.automate)} automat)`} valoare={decise} />
            <RandLegenda ton="atentie" eticheta="Așteaptă decizie" valoare={imp.nedecise} />
            <RandLegenda ton="negativ" eticheta="Excluse" valoare={imp.excluse} />
          </ul>
        </>
      )}
    </>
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
