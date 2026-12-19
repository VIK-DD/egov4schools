import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type AnchorHTMLAttributes,
  type MouseEvent,
  type ReactNode,
} from 'react'
import { flushSync } from 'react-dom'

export type Ruta =
  | { nume: 'acasa' }
  | { nume: 'licee' }
  | { nume: 'comparatie' }
  | { nume: 'liceu'; id: string }
  | { nume: 'national' }
  | { nume: 'metodologie' }
  | { nume: 'admin' }
  | { nume: 'admin-import' }
  | { nume: 'admin-revizuire' }
  | { nume: 'admin-documente' }
  | { nume: 'admin-institutii' }
  | { nume: 'admin-publicari' }
  | { nume: 'admin-jurnal' }
  | { nume: 'admin-conturi' }
  | { nume: 'negasit' }

/** The admin panel is a separate shell: no public header, footer or compare tray. */
export function esteAdmin(r: Ruta): boolean {
  return r.nume.startsWith('admin')
}

const BAZA = import.meta.env.BASE_URL.replace(/\/$/, '')

/**
 * The admin screens need the API next to them, so the public static build leaves them out:
 * they exist in dev and in a build made with VITE_ADMIN=1. This is not access
 * control — sign-in is enforced by the API, server-side.
 */
const ADMIN_ACTIV = import.meta.env.DEV || import.meta.env.VITE_ADMIN === '1'

function potriveste(cale: string): Ruta {
  const p = cale.slice(BAZA.length).replace(/\/+$/, '') || '/'
  if (!ADMIN_ACTIV && (p === '/admin' || p.startsWith('/admin/'))) return { nume: 'negasit' }
  if (p === '/') return { nume: 'acasa' }
  if (p === '/licee') return { nume: 'licee' }
  if (p === '/comparatie') return { nume: 'comparatie' }
  if (p === '/national') return { nume: 'national' }
  if (p === '/metodologie') return { nume: 'metodologie' }
  if (p === '/admin') return { nume: 'admin' }
  if (p === '/admin/import') return { nume: 'admin-import' }
  if (p === '/admin/revizuire') return { nume: 'admin-revizuire' }
  if (p === '/admin/documente') return { nume: 'admin-documente' }
  if (p === '/admin/institutii') return { nume: 'admin-institutii' }
  if (p === '/admin/publicari') return { nume: 'admin-publicari' }
  if (p === '/admin/jurnal') return { nume: 'admin-jurnal' }
  if (p === '/admin/conturi') return { nume: 'admin-conturi' }
  const m = /^\/liceu\/([^/]+)$/.exec(p)
  if (m) {
    // A malformed escape (/liceu/%E0) throws URIError; treat it as an unknown address.
    try {
      return { nume: 'liceu', id: decodeURIComponent(m[1]) }
    } catch {
      return { nume: 'negasit' }
    }
  }
  return { nume: 'negasit' }
}

interface Locatie {
  ruta: Ruta
  cautare: URLSearchParams
  /** Bumps on every navigation, so pages can reset local state even when the path is unchanged. */
  versiune: number
}

let versiune = 0

function citeste(): Locatie {
  versiune += 1
  return {
    ruta: potriveste(location.pathname),
    cautare: new URLSearchParams(location.search),
    versiune,
  }
}

/** Mirrors UI state into the query string without triggering a navigation. */
export function scrieParametri(parametri: URLSearchParams) {
  const qs = parametri.toString()
  const url = `${location.pathname}${qs ? `?${qs}` : ''}${location.hash}`
  if (url !== `${location.pathname}${location.search}${location.hash}`) {
    history.replaceState(history.state, '', url)
  }
}

type Navigheaza = (tinta: string, optiuni?: { inlocuieste?: boolean }) => void

const Context = createContext<(Locatie & { navigheaza: Navigheaza }) | null>(null)

export function href(cale: string): string {
  return `${BAZA}${cale}`
}

export type TipTranzitie = 'pagina' | 'tema'

/**
 * Runs a DOM update inside a view transition when the browser supports it.
 * `tip` is exposed as html[data-tranzitie] so CSS can style each kind separately;
 * `origine` is where the theme reveal circle starts.
 */
export function cuTranzitie(
  actualizare: () => void,
  tip: TipTranzitie = 'pagina',
  origine?: { x: number; y: number },
) {
  // Reduced motion still gets the transition; CSS turns it into a plain cross-fade.
  if (!document.startViewTransition) {
    actualizare()
    return
  }

  const html = document.documentElement
  html.dataset.tranzitie = tip
  if (origine) {
    const raza = Math.hypot(
      Math.max(origine.x, innerWidth - origine.x),
      Math.max(origine.y, innerHeight - origine.y),
    )
    html.style.setProperty('--tranzitie-x', `${origine.x}px`)
    html.style.setProperty('--tranzitie-y', `${origine.y}px`)
    html.style.setProperty('--tranzitie-raza', `${raza}px`)
  }

  const tranzitie = document.startViewTransition(() => flushSync(actualizare))
  tranzitie.finished.finally(() => {
    delete html.dataset.tranzitie
  })
}

export function Router({ children }: { children: ReactNode }) {
  const [locatie, setLocatie] = useState(citeste)

  useEffect(() => {
    const laPopstate = () => cuTranzitie(() => setLocatie(citeste()))
    window.addEventListener('popstate', laPopstate)
    return () => window.removeEventListener('popstate', laPopstate)
  }, [])

  const navigheaza = useCallback<Navigheaza>((tinta, optiuni) => {
    const url = new URL(tinta, location.href)
    const aceeasiPagina = url.pathname === location.pathname
    if (optiuni?.inlocuieste) history.replaceState(null, '', url)
    else history.pushState(null, '', url)

    const aplica = () => setLocatie(citeste())
    if (aceeasiPagina) {
      aplica()
      return
    }
    cuTranzitie(() => {
      aplica()
      window.scrollTo({ top: 0, behavior: 'instant' })
    })
  }, [])

  const valoare = useMemo(() => ({ ...locatie, navigheaza }), [locatie, navigheaza])
  return <Context.Provider value={valoare}>{children}</Context.Provider>
}

export function useRuta() {
  const ctx = useContext(Context)
  if (!ctx) throw new Error('useRuta trebuie folosit în <Router>')
  return ctx
}

type LegaturaProps = AnchorHTMLAttributes<HTMLAnchorElement> & { la: string }

/** Internal link: keeps a real href (new tab, copy link) and navigates client-side. */
export function Legatura({ la, onClick, ...rest }: LegaturaProps) {
  const { navigheaza } = useRuta()

  function laClick(e: MouseEvent<HTMLAnchorElement>) {
    onClick?.(e)
    if (
      e.defaultPrevented ||
      e.button !== 0 ||
      e.metaKey ||
      e.ctrlKey ||
      e.shiftKey ||
      e.altKey ||
      rest.target === '_blank'
    ) {
      return
    }
    e.preventDefault()
    navigheaza(href(la))
  }

  return <a {...rest} href={href(la)} onClick={laClick} />
}
