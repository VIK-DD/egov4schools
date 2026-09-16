/**
 * Copiază dist/mud/ din pachetul @egov-moldova/mud în public/mud/.
 *
 * DE CE: în versiunea 1.1.9 pachetul declară în "exports" patru intrări care
 * nu există în arhiva publicată — dist/index.js, dist/index.cjs.js,
 * dist/esm/loader.js (ținta lui "@egov-moldova/mud/loader") și
 * dist/components/index.js. Singurul lucru livrat efectiv este dist/mud/,
 * adică exact ce documentează INTEGRATION.md: trei linii în <head>.
 *
 * Așa că nu importăm pachetul din cod, ci îl servim ca fișiere statice.
 * Este și varianta recomandată de Stencil: încărcătorul își găsește
 * chunk-urile și SVG-urile prin import.meta.url, relativ la mud.esm.js,
 * deci întregul folder trebuie să rămână împreună.
 *
 * Când Agenția repară împachetarea, se poate reveni la:
 *   import { defineCustomElements } from '@egov-moldova/mud/loader'
 */
import { cp, rm, stat } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'

const aici = dirname(fileURLToPath(import.meta.url))
const radacina = resolve(aici, '..')
const sursa = resolve(radacina, 'node_modules/@egov-moldova/mud/dist/mud')
const tinta = resolve(radacina, 'public/mud')

try {
  await stat(sursa)
} catch {
  console.error('Nu găsesc @egov-moldova/mud/dist/mud. Rulează întâi: npm install')
  process.exit(1)
}

await rm(tinta, { recursive: true, force: true })
await cp(sursa, tinta, { recursive: true })
console.log('MUD sincronizat în public/mud/')
