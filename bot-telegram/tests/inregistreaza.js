import { registerHooks } from 'node:module'

// On Telegram's platform `sdk` is built in. Here it points at the in-memory stand-in.
registerHooks({
  resolve(specifier, context, next) {
    if (specifier === 'sdk' || specifier.startsWith('sdk/')) {
      return { url: new URL('./sdk-fals.js', import.meta.url).href, shortCircuit: true }
    }
    return next(specifier, context)
  },
})
