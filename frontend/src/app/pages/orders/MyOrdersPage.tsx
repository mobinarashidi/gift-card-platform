import { useEffect, useState } from 'react'
import type { OrderingRepository } from '../../../application/ordering/ordering'
import { RequestError } from '../../../application/requestError'
import type { OrderSummary } from '../../../application/ordering/orderDetails'
import { formatAmount } from '../../../presentation/formatters/formatAmount'

type Props = {
  token: string
  ordering: OrderingRepository
  onSessionExpired: () => void
}

export function MyOrdersPage({ token, ordering, onSessionExpired }: Props) {
  const [orders, setOrders] = useState<OrderSummary[] | null>(null)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    ordering.listOrders(token, controller.signal).then((items) => {
      if (!controller.signal.aborted) setOrders(items)
    }).catch((failure: unknown) => {
      if (controller.signal.aborted) return
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setError(failure instanceof Error ? failure.message : 'Could not load your orders.')
    })
    return () => controller.abort()
  }, [ordering, token, onSessionExpired, refresh])

  return (
    <section>
      <h1 className="page-title mb-6">My orders</h1>
      {error ? (
        <div className="surface space-y-3">
          <p role="alert" className="error-message">{error}</p>
          <button type="button" className="secondary-button" onClick={() => {
            setError('')
            setRefresh((current) => current + 1)
          }}>Reload orders</button>
        </div>
      ) : orders === null ? (
        <p role="status" className="text-muted">Loading your orders…</p>
      ) : orders.length === 0 ? (
        <div className="surface space-y-3">
          <p>You haven’t placed any orders yet.</p>
          <a href="#/" className="primary-button">Browse gift cards</a>
        </div>
      ) : (
        <ul className="divide-y divide-line rounded-xl border border-line bg-white">
          {orders.map((order) => {
            const paid = order.status === 'paid'
            return (
              <li key={order.id}>
                <a href={'#/orders/' + encodeURIComponent(order.id)}
                  className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-2 rounded-lg px-4 py-4 hover:bg-brand/5 sm:grid-cols-[minmax(0,1fr)_auto_auto] sm:gap-x-5 sm:px-5">
                  <div className="min-w-0">
                    <p className="break-all font-semibold">Order #{order.id.slice(0, 8).toUpperCase()}</p>
                    <p className="mt-1 text-xs text-muted">{order.cardCount} {order.cardCount === 1 ? 'card' : 'cards'}</p>
                  </div>
                  <span className={'justify-self-start rounded-full px-2.5 py-1 text-xs font-semibold ' +
                    (paid ? 'bg-green-100 text-green-900' : 'bg-amber-100 text-amber-900')}>
                    {paid ? 'Paid' : 'Unpaid'}
                  </span>
                  <div className="col-span-2 flex items-center justify-between gap-3 text-sm font-semibold tabular-nums sm:col-span-1">
                    <span>{formatAmount(order.total)}</span>
                    <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
                      strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4 shrink-0 text-brand">
                      <path d="m9 6 6 6-6 6" />
                    </svg>
                  </div>
                </a>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
