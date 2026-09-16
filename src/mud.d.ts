/**
 * MUD este compilat cu Stencil în custom elements standard.
 * React 19 le acceptă nativ, dar TypeScript are nevoie de declarații JSX.
 * Aici declarăm doar elementele folosite în aplicație — adaugă altele la nevoie.
 */
import type { DetailedHTMLProps, HTMLAttributes } from 'react'

type El<T = Record<string, unknown>> = DetailedHTMLProps<
  HTMLAttributes<HTMLElement> & T,
  HTMLElement
>

declare module 'react' {
  namespace JSX {
    interface IntrinsicElements {
      'mud-button': El<{
        appearance?: 'primary' | 'secondary' | 'tertiary' | 'ghost'
        size?: 'sm' | 'md' | 'lg'
        label?: string
        disabled?: boolean
        loading?: boolean
        'full-width'?: boolean
        type?: 'button' | 'submit' | 'reset'
      }>
      'mud-checkbox': El<{
        label?: string
        checked?: boolean
        name?: string
        value?: string
        size?: 'sm' | 'md'
      }>
      'mud-tag': El<{
        label?: string
        semantic?: string
        size?: 'sm' | 'md'
        variant?: string
        type?: string
      }>
      'mud-search-input-rectangular': El<{
        label?: string
        placeholder?: string
        value?: string
        clearable?: boolean
        name?: string
      }>
      'mud-select-input': El<{
        label?: string
        placeholder?: string
        value?: string
        name?: string
      }>
      'mud-separator': El
      'mud-spinner': El<{ size?: string }>
    }
  }
}

export {}
