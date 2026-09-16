import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, open: false },
  build: { outDir: 'dist', sourcemap: true },
  // Stencil emite custom elements; Vite nu trebuie să încerce să le pre-bundle-uiască agresiv
  optimizeDeps: { exclude: ['@egov-moldova/mud'] },
})
