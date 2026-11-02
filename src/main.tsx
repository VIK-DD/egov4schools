import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import './styles/app.css'
import App from './App'
import LimitaEroare from './components/LimitaEroare'

// Tokens-urile MUD și înregistrarea elementelor <mud-*> se fac din index.html,
// prin fișierele statice din public/mud/. Motivul e explicat în scripts/sync-mud.mjs:
// intrarea de bundler a pachetului lipsește din arhiva publicată în v1.1.9.

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    {/* Outermost net: also catches errors thrown while <Router> reads the URL. */}
    <LimitaEroare>
      <App />
    </LimitaEroare>
  </StrictMode>,
)
