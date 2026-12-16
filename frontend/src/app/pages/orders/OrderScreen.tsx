import { useEffect, useRef, useState } from 'react'
import type { LoyaltyPolicy } from '../../../application/loyalty/loyalty'
import type { WalletBalance } from '../../../application/wallet/wallet'
import { RequestError } from '../../../application/requestError'
import type { OrderingRepository } from '../../../application/ordering/ordering'
import type { Order } from '../../../application/ordering/orderDetails'
import { OrderDetails } from '../../../presentation/features/ordering/OrderDetails'
import type { PaymentRepository } from '../../../application/payments/payments'
import type { PaymentAttempt } from '../../../domain/payments/paymentAttempt'
import { PaymentPanel } from '../../../presentation/features/payments/PaymentPanel'

import type { DownloadGiftCard } from '../../../presentation/features/cards/GiftCardPrintDialog'

type Props = {
  downloadGiftCard: DownloadGiftCard
  orderId: string
  token: string
  ordering: OrderingRepository
  payments: PaymentRepository
  walletBalance: WalletBalance | null
  onWalletChanged: () => Promise<void>
  onTopUp: () => void
  loyaltyPolicy: LoyaltyPolicy | null
  productName: (id: string) => string
  onSessionExpired: () => void
  onPaymentChanged: () => void
}

export function OrderScreen({
  downloadGiftCard,
  orderId, token, ordering, payments, walletBalance, loyaltyPolicy, productName,
  onWalletChanged, onTopUp, onSessionExpired, onPaymentChanged,
}: Props) {
  const [order, setOrder] = useState<Order | null>(null)
  const [attempts, setAttempts] = useState<PaymentAttempt[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [reload, setReload] = useState(0)
  const locked = useRef(false)

  useEffect(() => {
    const controller = new AbortController()
    Promise.all([
      ordering.getOrder(token, orderId, controller.signal),
      payments.list(token, orderId, controller.signal),
    ]).then(([nextOrder, nextAttempts]) => {
      if (controller.signal.aborted) return
      setOrder(nextOrder)
      setAttempts(nextAttempts)
    }).catch((failure: unknown) => {
      if (controller.signal.aborted) return
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setError(failure instanceof Error ? failure.message : 'Could not load this order.')
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false)
    })
    return () => controller.abort()
  }, [orderId, token, ordering, payments, onSessionExpired, reload])

  async function runAction(action: () => Promise<void>) {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')

    try {
      await action()
    } catch (failure) {
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setError(failure instanceof Error ? failure.message : 'Could not update the payment.')
    } finally {
      locked.current = false
      setBusy(false)
    }
  }

  function changePayment(attemptId?: string) {
    return runAction(async () => {
      const updated = attemptId
        ? await payments.verify(token, orderId, attemptId)
        : await payments.payWithWallet(token, orderId)
      setAttempts((current) => [...current.filter((attempt) => attempt.id !== updated.id), updated])
      onPaymentChanged()
      if (updated.status === 'succeeded') {
        setOrder(await ordering.getOrder(token, orderId))
      }
      await onWalletChanged()
    })
  }

  return (
    <>
      {error && (
        <div className="mb-5 space-y-3">
          <p role="alert" className="error-message">{error}</p>
          <div className="flex flex-wrap gap-2">
            <button type="button" className="secondary-button" disabled={busy || loading} onClick={() => {
              setError('')
              setLoading(true)
              setReload((current) => current + 1)
            }}>Reload order</button>
            <a href="#/" className="secondary-button">Start a new order</a>
          </div>
        </div>
      )}
      {loading && <p role="status" className="text-muted">Loading order…</p>}
      {order && (
        <OrderDetails downloadGiftCard={downloadGiftCard} order={order} productName={productName} payment={
          <PaymentPanel attempts={attempts} wallet={walletBalance} total={order.total}
            earnedPoints={loyaltyPolicy ? Math.floor((order.total - order.giftNoteFee) / loyaltyPolicy.tomansPerEarnedPoint) : null}
            paid={order.status === 'paid'} processing={busy} disabled={loading || Boolean(error)}
            onPay={() => void changePayment()} onTopUp={onTopUp}
            onVerify={(attemptId) => void changePayment(attemptId)} />
        } />
      )}
    </>
  )
}
