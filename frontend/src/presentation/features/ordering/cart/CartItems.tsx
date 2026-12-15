import type { CartItem } from '../../../../domain/ordering/cart'
import { cardColors } from '../../../components/GiftCardFace'
import { formatAmount } from '../../../formatters/formatAmount'

type Props = {
  items: CartItem[]
  productName: (id: string) => string
  priceOf?: (id: string) => number | undefined
  hasSaleEnded?: (id: string) => boolean
  busy: boolean
  onQuantity: (productId: string, quantity: number) => void
  onRemove: (productId: string) => void
}

const stepButton = 'size-10 text-lg hover:bg-paper disabled:cursor-not-allowed disabled:opacity-40'

export function CartItems({ items, productName, priceOf, hasSaleEnded, busy, onQuantity, onRemove }: Props) {
  return (
    <section className="surface" aria-labelledby="cart-items-heading">
      <h2 id="cart-items-heading" className="mb-4 text-lg font-semibold">Items</h2>
      <ul className="divide-y divide-line">
        {items.map(({ productId, quantity }) => {
          const name = productName(productId)
          const price = priceOf?.(productId)
          const saleEnded = hasSaleEnded?.(productId) ?? false
          return (
            <li key={productId} className="flex flex-wrap items-center gap-x-4 gap-y-3 py-4 first:pt-0 last:pb-0">
              <span aria-hidden className={'h-10 w-16 shrink-0 rounded-md ' + cardColors(productId)} />
              <div className="min-w-0 flex-1 basis-40">
                <p className="font-semibold break-words">{name}</p>
                {saleEnded ? (
                  <p className="text-sm font-semibold text-amber-900">Sale ended</p>
                ) : price !== undefined && (
                  <p className="text-sm text-muted">{formatAmount(price)} each</p>
                )}
                <button type="button" className="-ml-2 rounded px-2 py-1 text-sm text-muted underline hover:text-ink"
                  aria-label={`Remove ${name}`} disabled={busy} onClick={() => onRemove(productId)}>
                  Remove
                </button>
              </div>
              <div role="group" aria-label={`Quantity of ${name}`}
                className="inline-flex items-center overflow-hidden rounded-lg border border-line bg-white">
                <button type="button" className={stepButton} aria-label={`Decrease quantity of ${name}`}
                  disabled={busy || saleEnded || quantity <= 1} onClick={() => onQuantity(productId, quantity - 1)}>−</button>
                <span className="min-w-8 text-center tabular-nums">{quantity}</span>
                <button type="button" className={stepButton} aria-label={`Increase quantity of ${name}`}
                  disabled={busy || saleEnded} onClick={() => onQuantity(productId, quantity + 1)}>+</button>
              </div>
              {price !== undefined && (
                <span className="min-w-28 text-right font-semibold whitespace-nowrap tabular-nums">{formatAmount(price * quantity)}</span>
              )}
            </li>
          )
        })}
      </ul>
      <a href="#/" className="mt-4 inline-flex text-sm font-semibold text-brand underline underline-offset-4">Continue shopping</a>
    </section>
  )
}
