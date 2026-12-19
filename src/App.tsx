import { lazy, Suspense } from 'react'
import Antet from './components/Antet'
import BandaDemo from './components/BandaDemo'
import LimitaEroare from './components/LimitaEroare'
import Subsol from './components/Subsol'
import TavaComparatie from './components/TavaComparatie'
import { DateProvider } from './lib/date'
import { Router, esteAdmin, useRuta } from './lib/router'
import { useTema, type Tema } from './lib/useTema'
import Acasa from './pages/Acasa'
import Comparatie from './pages/Comparatie'
import FisaLiceu from './pages/FisaLiceu'
import LiceeList from './pages/LiceeList'
import Metodologie from './pages/Metodologie'
import Negasit from './pages/Negasit'
import Situatia from './pages/Situatia'

// Admin screens load on first visit to /admin, so public visitors never download them.
const Documente = lazy(() => import('./pages/admin/Documente'))
const Import = lazy(() => import('./pages/admin/Import'))
const Institutii = lazy(() => import('./pages/admin/Institutii'))
const Jurnal = lazy(() => import('./pages/admin/Jurnal'))
const Conturi = lazy(() => import('./pages/admin/Conturi'))
const Publicari = lazy(() => import('./pages/admin/Publicari'))
const Panou = lazy(() => import('./pages/admin/Panou'))
const Revizuire = lazy(() => import('./pages/admin/Revizuire'))
const Poarta = lazy(() => import('./components/admin/Poarta'))

export default function App() {
  const { tema, setTema } = useTema()

  return (
    <Router>
      <DateProvider>
        <Aplicatie tema={tema} setTema={setTema} />
      </DateProvider>
    </Router>
  )
}

function Aplicatie({ tema, setTema }: { tema: Tema; setTema: (t: Tema) => void }) {
  const { ruta, versiune } = useRuta()

  // The admin panel brings its own sidebar shell; the public chrome stays out of it.
  if (esteAdmin(ruta)) {
    return (
      <LimitaEroare cheie={versiune}>
        <Suspense fallback={null}>
          <Poarta>
            <PaginaAdmin tema={tema} onTema={setTema} />
          </Poarta>
        </Suspense>
      </LimitaEroare>
    )
  }

  return (
    <div className="app">
      <a className="sari-la-continut" href="#continut">
        Sari la conținut
      </a>
      <BandaDemo />
      <Antet tema={tema} onTema={setTema} />
      <main id="continut" className="pagina">
        {/* A page that throws keeps the header and footer; navigating away clears the error. */}
        <LimitaEroare cheie={versiune}>
          <PaginaPublica />
        </LimitaEroare>
      </main>
      <Subsol />
      <TavaComparatie />
    </div>
  )
}

function PaginaPublica() {
  const { ruta, versiune } = useRuta()

  switch (ruta.nume) {
    case 'acasa':
      return <Acasa />
    case 'licee':
      return <LiceeList key={versiune} />
    case 'comparatie':
      return <Comparatie />
    case 'liceu':
      return <FisaLiceu key={ruta.id} id={ruta.id} />
    case 'national':
      return <Situatia />
    case 'metodologie':
      return <Metodologie />
    default:
      return <Negasit />
  }
}

function PaginaAdmin({ tema, onTema }: { tema: Tema; onTema: (t: Tema) => void }) {
  const { ruta, versiune } = useRuta()

  switch (ruta.nume) {
    case 'admin-import':
      return <Import key={versiune} tema={tema} onTema={onTema} />
    case 'admin-revizuire':
      return <Revizuire tema={tema} onTema={onTema} />
    case 'admin-publicari':
      return <Publicari tema={tema} onTema={onTema} />
    case 'admin-institutii':
      return <Institutii tema={tema} onTema={onTema} />
    case 'admin-documente':
      return <Documente tema={tema} onTema={onTema} />
    case 'admin-jurnal':
      return <Jurnal tema={tema} onTema={onTema} />
    case 'admin-conturi':
      return <Conturi tema={tema} onTema={onTema} />
    default:
      return <Panou tema={tema} onTema={onTema} />
  }
}
