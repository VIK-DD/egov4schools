import { useCallback, useLayoutEffect, useState } from 'react'

export type Tema = 'light' | 'dark'

const CHEIE = 'egov4schools:tema'

function temaInitiala(): Tema {
  try {
    const salvata = localStorage.getItem(CHEIE)
    if (salvata === 'light' || salvata === 'dark') return salvata
  } catch {
    // localStorage poate fi blocat; cădem pe preferința sistemului
  }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

/**
 * MUD livrează tema închisă ca suprascriere de tokens sub [data-theme='dark'].
 * Tot ce trebuie făcut este să punem atributul pe <html>.
 */
export function useTema() {
  const [tema, setTema] = useState<Tema>(temaInitiala)

  // Layout effect: the attribute must land inside the view-transition update callback.
  useLayoutEffect(() => {
    document.documentElement.setAttribute('data-theme', tema)
    try {
      localStorage.setItem(CHEIE, tema)
    } catch {
      // preferința nu se păstrează, dar aplicația funcționează
    }
  }, [tema])

  const comuta = useCallback(() => setTema((t) => (t === 'dark' ? 'light' : 'dark')), [])

  return { tema, setTema, comuta }
}
