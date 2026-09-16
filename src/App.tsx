import Antet from './components/Antet'
import BandaDemo from './components/BandaDemo'
import Subsol from './components/Subsol'
import { DateProvider } from './lib/date'
import { Router, useRuta } from './lib/router'
import { useTema } from './lib/useTema'
import Acasa from './pages/Acasa'
import LiceeList from './pages/LiceeList'
import Negasit from './pages/Negasit'

export default function App() {
  const { tema, setTema } = useTema()

  return (
    <Router>
      <DateProvider>
        <div className="app">
          <a className="sari-la-continut" href="#continut">
            Sari la conținut
          </a>
          <BandaDemo />
          <Antet tema={tema} onTema={setTema} />
          <main id="continut" className="pagina">
            <Pagina />
          </main>
          <Subsol />
        </div>
      </DateProvider>
    </Router>
  )
}

function Pagina() {
  const { ruta, cautare } = useRuta()

  switch (ruta.nume) {
    case 'acasa':
      return <Acasa />
    case 'licee':
      return <LiceeList key={cautare.toString()} />
    default:
      return <Negasit />
  }
}
