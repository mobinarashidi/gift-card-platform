import { useEffect, useState } from 'react'
import type { OrderingRepository } from '../../../../application/ordering/ordering'
import { RequestError } from '../../../../application/requestError'
import type { Cart } from '../../../../domain/ordering/cart'
import type { CartQuote } from '../../../../application/ordering/orderDetails'

export function useCartQuote(
  ordering: OrderingRepository,
  token: string | null,
  cart: Cart | null,
  points: number | null,
  onSessionExpired: () => void,
) {
  const [result, setResult] = useState<{
    cart: Cart
    token: string
    points: number | null
    quote: CartQuote | null
  } | null>(null)

  useEffect(() => {
    if (!token || !cart?.items.length) return
    const controller = new AbortController()
    ordering.getQuote(token, cart.id, controller.signal).then((quote) => {
      if (!controller.signal.aborted) setResult({ cart, token, points, quote })
    }).catch((failure: unknown) => {
      if (controller.signal.aborted) return
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setResult({ cart, token, points, quote: null })
    })
    return () => controller.abort()
  }, [ordering, token, cart, points, onSessionExpired])

  if (!cart?.items.length || !token) return { quote: null, quoteLoading: false, quoteFailed: false }
  if (result?.cart !== cart || result.token !== token || result.points !== points) {
    return { quote: null, quoteLoading: true, quoteFailed: false }
  }
  return { quote: result.quote, quoteLoading: false, quoteFailed: result.quote === null }
}
