import { useCallback, useEffect, useRef, useState } from 'react'
import { RequestError } from '../../../../application/requestError'
import type { Session } from '../../../../domain/identity/session'
import type { ReadLoyaltyBalance } from '../../../../application/loyalty/loyalty'
import type { CheckoutOptions, OrderingRepository } from '../../../../application/ordering/ordering'
import type { Cart } from '../../../../domain/ordering/cart'
import { useCustomerPoints } from './useCustomerPoints'

export type CustomerStorage = {
  readSession: () => Session | null
  saveSession: (session: Session | null) => void
  cartStorage: (username: string) => {
    read: () => string | null
    save: (id: string) => void
    clear: () => void
  }
}

type CustomerDependencies = CustomerStorage & {
  ordering: OrderingRepository
  readBalance: ReadLoyaltyBalance
  onOrderPlaced: (orderId: string) => void
}

export function useCustomer({
  ordering, readBalance, readSession, saveSession, cartStorage, onOrderPlaced,
}: CustomerDependencies) {
  const [session, setSession] = useState(readSession)
  const [cart, setCart] = useState<Cart | null>(null)
  const [loadingCart, setLoadingCart] = useState(Boolean(session))
  const [cartLoadError, setCartLoadError] = useState('')
  const [cartRequest, setCartRequest] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const currentSession = useRef(session)
  const locked = useRef(false)

  const changeSession = useCallback((next: Session | null) => {
    saveSession(next)
    currentSession.current = next
    locked.current = false
    setSession(next)
    setCart(null)
    setLoadingCart(Boolean(next))
    setCartLoadError('')
    setBusy(false)
    setError('')
    setNotice('')
  }, [saveSession])

  const handleError = useCallback((failure: unknown, owner: Session, fallback: string) => {
    if (currentSession.current !== owner) return
    if (failure instanceof RequestError && failure.kind === 'unauthenticated') {
      changeSession(null)
      setNotice('Your session expired. Sign in again to continue.')
      return
    }
    setError(failure instanceof Error ? failure.message : fallback)
  }, [changeSession])

  const { points, refreshPoints } = useCustomerPoints(session, currentSession, readBalance, handleError)

  useEffect(() => {
    if (!session) return
    const savedCart = cartStorage(session.username)
    const cartId = savedCart.read()
    if (!cartId) {
      setLoadingCart(false)
      return
    }
    const controller = new AbortController()
    function stillCurrent() {
      return !controller.signal.aborted && currentSession.current === session
    }
    ordering.getCart(session.token, cartId, controller.signal).then((loaded) => {
      if (stillCurrent()) setCart(loaded)
    }).catch((failure: unknown) => {
      if (!stillCurrent()) return
      if (failure instanceof RequestError && failure.kind === 'not_found') {
        savedCart.clear()
        setCart(null)
      } else if (failure instanceof RequestError && failure.kind === 'unauthenticated') {
        handleError(failure, session, 'Could not load your cart.')
      } else {
        setCartLoadError(failure instanceof Error ? failure.message : 'Could not load your cart.')
      }
    }).finally(() => {
      if (stillCurrent()) setLoadingCart(false)
    })
    return () => controller.abort()
  }, [session, ordering, handleError, cartRequest, cartStorage])

  function reloadCart() {
    setError('')
    setLoadingCart(true)
    setCartLoadError('')
    setCartRequest((previous) => previous + 1)
  }

  async function updateCart(operation: (owner: Session) => Promise<void>) {
    if (!session || loadingCart || cartLoadError || locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    setNotice('')
    try {
      await operation(session)
    } catch (failure) {
      handleError(failure, session, 'Could not update your cart.')
    } finally {
      if (currentSession.current === session) {
        locked.current = false
        setBusy(false)
      }
    }
  }

  function addProduct(productId: string) {
    void updateCart(async (owner) => {
      const current = cart ?? await ordering.createCart(owner.token)
      if (currentSession.current !== owner) return
      if (!cart) {
        cartStorage(owner.username).save(current.id)
        setCart(current)
      }
      const quantity = current.items.find((item) => item.productId === productId)?.quantity ?? 0
      const updated = await ordering.setQuantity(owner.token, current.id, productId, quantity + 1)
      if (currentSession.current !== owner) return
      setCart(updated)
      setNotice('Added to your cart.')
    })
  }

  function setQuantity(productId: string, quantity: number) {
    if (!cart) return
    void updateCart(async (owner) => {
      const updated = await ordering.setQuantity(owner.token, cart.id, productId, quantity)
      if (currentSession.current === owner) setCart(updated)
    })
  }

  function removeProduct(productId: string) {
    if (!cart) return
    void updateCart(async (owner) => {
      const updated = await ordering.removeItem(owner.token, cart.id, productId)
      if (currentSession.current === owner) setCart(updated)
    })
  }

  function checkout(options: CheckoutOptions) {
    if (!cart) return
    void updateCart(async (owner) => {
      const order = await ordering.placeOrder(owner.token, cart.id, options)
      if (currentSession.current !== owner) return
      setCart({ ...cart, items: [] })
      onOrderPlaced(order.id)
    })
  }

  const expireSession = useCallback(() => {
    if (session) handleError(new RequestError('unauthenticated', ''), session, '')
  }, [session, handleError])

  return {
    session, changeSession, expireSession, cart, points, loadingCart, cartLoadError,
    reloadCart, busy, error, notice, addProduct, setQuantity, removeProduct, checkout, refreshPoints,
  }
}
