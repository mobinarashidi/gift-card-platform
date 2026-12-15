import { useSyncExternalStore } from 'react'

export type Route =
  | { page: 'catalog' }
  | { page: 'cart' }
  | { page: 'cards' }
  | { page: 'orders' }
  | { page: 'account' }
  | { page: 'order'; orderId: string }

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

function currentHash() {
  return window.location.hash
}

export function useRoute(): Route {
  const hash = useSyncExternalStore(subscribe, currentHash)
  if (hash === '#/account') return { page: 'account' }
  if (hash === '#/cart') return { page: 'cart' }
  if (hash === '#/cards') return { page: 'cards' }
  if (hash === '#/orders') return { page: 'orders' }
  const orderId = /^#\/orders\/([\w-]+)$/.exec(hash)?.[1]
  return orderId ? { page: 'order', orderId } : { page: 'catalog' }
}

export function navigate(hash: string) {
  window.location.hash = hash
}

export function visibleRoute(route: Route, signedIn: boolean): Route {
  if (!signedIn) return { page: 'account' }
  return route.page === 'account' ? { page: 'catalog' } : route
}
