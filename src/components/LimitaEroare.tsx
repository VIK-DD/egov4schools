import { Component, type ReactNode } from 'react'

interface Props {
  children: ReactNode
  /** When this changes (on navigation), a caught error is cleared and the children render again. */
  cheie?: unknown
}

interface State {
  eroare: boolean
}

/**
 * Catches render errors so one broken page does not blank the whole site.
 * React already logs the error to the console; this only replaces the UI.
 * The link is a plain <a> on purpose: it works outside <Router> and reloads a clean app.
 */
export default class LimitaEroare extends Component<Props, State> {
  state: State = { eroare: false }

  static getDerivedStateFromError(): State {
    return { eroare: true }
  }

  componentDidUpdate(anterior: Props) {
    if (this.state.eroare && anterior.cheie !== this.props.cheie) this.setState({ eroare: false })
  }

  render() {
    if (!this.state.eroare) return this.props.children

    return (
      <div className="continut stare" role="alert">
        <h1 className="titlu__h1">Pagina nu a putut fi afișată</h1>
        <p className="titlu__sub">A apărut o eroare neașteptată. Reîncarcă pagina sau întoarce-te la pagina principală.</p>
        <a className="buton buton--primar" href={import.meta.env.BASE_URL}>
          Înapoi la pagina principală
        </a>
      </div>
    )
  }
}
