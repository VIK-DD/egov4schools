import { TitluPagina, useTitlu } from '../components/Pagina'
import { Legatura } from '../lib/router'

export default function Negasit() {
  useTitlu('Pagină negăsită')

  return (
    <>
      <TitluPagina
        fir={[{ eticheta: 'Pagină negăsită' }]}
        titlu="Pagina nu există"
        sub="Adresa poate fi greșită sau pagina a fost mutată."
      />
      <div className="continut sectiune">
        <Legatura className="buton buton--primar" la="/">
          Înapoi la pagina principală
        </Legatura>
      </div>
    </>
  )
}
