import type { ReactNode } from 'react'
import { formatAmount } from '../../formatters/formatAmount'
import { CheckoutSteps } from './CheckoutSteps'
import { cardColors } from '../../components/GiftCardFace'
import type { DownloadGiftCard } from '../cards/GiftCardPrintDialog'
import { PurchasedCardTile } from '../cards/PurchasedCardTile'
import type { Order } from '../../../application/ordering/orderDetails'

type Props = {
  downloadGiftCard: DownloadGiftCard
  order: Order
  productName: (id: string) => string
  payment: ReactNode
}

export function OrderDetails({ order, productName, payment, downloadGiftCard }: Props) {
  const paid = order.status === 'paid'

  return (
    <section className="space-y-6">
      <a href="#/orders" className="inline-flex items-center gap-1 text-sm font-medium text-muted hover:text-ink">
        <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
          strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4"><path d="m15 6-6 6 6 6" /></svg>
        My orders
      </a>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <h1 className="page-title">{paid ? 'Order details' : 'Review and pay'}</h1>
          {paid && (
            <span className="rounded-full bg-green-100 px-3 py-1 text-sm font-semibold text-green-900">Paid</span>
          )}
        </div>
        <CheckoutSteps current={paid ? 'complete' : 'payment'} />
      </div>
      <div className="grid items-start gap-5 md:grid-cols-[minmax(0,1.55fr)_minmax(18rem,1fr)]">
        <section className="surface" aria-label="Order items">
          <h2 className="mb-4 text-lg font-semibold">Items in this order</h2>
          <ul className="divide-y divide-line">
            {order.items.map((item) => (
              <li className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3 first:pt-0 last:pb-0" key={item.productId}>
                <span aria-hidden className={'h-10 w-16 shrink-0 rounded-md ' + cardColors(item.productId, item.designId)} />
                <span className="min-w-0 flex-1 basis-40 break-words">{productName(item.productId)} × {item.quantity}</span>
                <span className="font-semibold whitespace-nowrap tabular-nums">{formatAmount((item.unitPrice + item.designFee) * item.quantity)}</span>
              </li>
            ))}
          </ul>
          {!paid && (order.giftNote || order.giftRecipient) && (
            <div className="mt-4 rounded-lg bg-paper p-3">
              {order.giftRecipient && (
                <p className="text-sm font-semibold">Gift for <bdi>{order.giftRecipient}</bdi></p>
              )}
              {order.giftNote && <p dir="auto" className="mt-1 whitespace-pre-wrap break-words text-sm">{order.giftNote}</p>}
            </div>
          )}
        </section>
        <section className="surface space-y-5" aria-label="Payment summary">
          <h2 className="text-lg font-semibold">Payment summary</h2>
          <dl className="space-y-2 text-sm tabular-nums">
            <div className="flex justify-between gap-3"><dt>Subtotal</dt><dd>{formatAmount(order.subtotal)}</dd></div>
            {order.discount > 0 && (
              <div className="flex justify-between gap-3">
                <dt>Discount ({order.pointsToRedeem} points)</dt>
                <dd>−{formatAmount(order.discount)}</dd>
              </div>
            )}
            {order.designFeeTotal > 0 && (
              <div className="flex justify-between gap-3"><dt>Card design</dt><dd>{formatAmount(order.designFeeTotal)}</dd></div>
            )}
            {order.giftNoteFee > 0 && (
              <div className="flex justify-between gap-3"><dt>Gift note fee</dt><dd>{formatAmount(order.giftNoteFee)}</dd></div>
            )}
            <div className="flex justify-between gap-3 border-t border-dashed border-line pt-3 text-base font-bold">
              <dt>{paid ? 'Total paid' : 'Total to pay'}</dt>
              <dd>{formatAmount(order.total)}</dd>
            </div>
          </dl>
          {payment}
        </section>
      </div>
      {order.cards.length > 0 && (
        <section aria-labelledby="issued-cards">
          <h2 id="issued-cards" className="mb-4 text-xl font-semibold tracking-tight">Your gift cards</h2>
          <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {order.cards.map((card) => (
              <li key={card.code}>
                <PurchasedCardTile card={card} title={productName(card.productId)} heading="h3" downloadGiftCard={downloadGiftCard} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </section>
  )
}
