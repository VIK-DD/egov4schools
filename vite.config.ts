import { defineConfig, type ProxyOptions } from 'vite'
import react from '@vitejs/plugin-react'

// API_DEV points a second dev server at a second API, e.g. to try a branch beside the main one.
const API = process.env.API_DEV ?? 'http://localhost:8000'

// With the API stopped, Vite's proxy answers a bare 500 and the panel can only say "HTTP 500".
// Answer like the API does instead (problem+json, in Romanian), saying what to start.
const proxyApi: ProxyOptions = {
  target: API,
  configure(proxy) {
    proxy.on('error', (_eroare, _cerere, raspuns) => {
      if (!('writeHead' in raspuns) || raspuns.headersSent) return
      raspuns.writeHead(503, { 'Content-Type': 'application/problem+json' })
      raspuns.end(
        JSON.stringify({
          type: 'about:blank',
          title: 'API indisponibil',
          status: 503,
          detail: `API-ul nu rulează pe ${API}. Pornește-l cu „npm run api:dev” (cere .env și baza de date: „npm run db:up”).`,
        }),
      )
    })
  },
}

export default defineConfig({
  plugins: [react()],
  // The admin panel talks to the API on the same origin, as in production behind nginx:
  // the session cookie (Path=/api) and the Origin check work unchanged.
  server: { port: 5173, open: false, proxy: { '/api': proxyApi } },
  build: { outDir: 'dist', sourcemap: true },
  // Stencil emite custom elements; Vite nu trebuie să încerce să le pre-bundle-uiască agresiv
  optimizeDeps: { exclude: ['@egov-moldova/mud'] },
})
