import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // The admin panel talks to the API on the same origin, as in production behind nginx:
  // the session cookie (Path=/api) and the Origin check work unchanged.
  server: { port: 5173, open: false, proxy: { '/api': 'http://localhost:8000' } },
  build: { outDir: 'dist', sourcemap: true },
  // Stencil emite custom elements; Vite nu trebuie să încerce să le pre-bundle-uiască agresiv
  optimizeDeps: { exclude: ['@egov-moldova/mud'] },
})
