import { useState } from 'react'
import type { FormEvent } from 'react'
import type { Cart, CartItem } from '../../../domain/ordering/cart'
import type { CartQuote } from '../../../application/ordering/orderDetails'
import type { CheckoutOptions } from '../../../application/ordering/ordering'
import type { LoyaltyPolicy } from '../../../application/loyalty/loyalty'
import { CheckoutSteps } from '../../../presentation/features/ordering/CheckoutSteps'
import { CartItems } from '../../../presentation/features/ordering/cart/CartItems'
import { GiftOptions } from '../../../presentation/features/ordering/cart/GiftOptions'
import { CartSummary } from '../../../presentation/features/ordering/cart/CartSummary'

type Props = {
  cart: Cart | null
  points: number | null
  quote?: CartQuote | null
  quoteLoading?: boolean
  quoteFailed?: boolean
  loyaltyPolicy?: LoyaltyPolicy | null
  walletBalance?: number | null
  productName: (id: string) => string
  priceOf?: (id: string) => number | undefined
  hasSaleEnded?: (id: string) => boolean
  busy: boolean
  loading: boolean
  loadError: string
  onReload: () => void
  onQuantity: (productId: string, quantity: number) => void
  onRemove: (productId: string) => void
  onCheckout: (options: CheckoutOptions) => void
  onTopUp?: () => void
}

// Display only: the server calculates the real totals when the order is placed.
function subtotalOf(items: CartItem[], priceOf?: (id: string) => number | undefined): number | null {
  let total = 0
  for (const { productId, quantity } of items) {
    const price = priceOf?.(productId)
    if (price === undefined) return null
    total += price * quantity
  }
  return total
}

export function CartPage({
  cart, points, quote, quoteLoading, quoteFailed, loyaltyPolicy, walletBalance, productName, priceOf, hasSaleEnded,
  busy, loading, loadError, onReload, onQuantity, onRemove, onCheckout, onTopUp,
}: Props) {
  const [redeem, setRedeem] = useState(false)
  const [includeNote, setIncludeNote] = useState(false)
  const [note, setNote] = useState('')
  const [recipient, setRecipient] = useState('')
  const hasEndedSales = cart?.items.some(({ productId }) => hasSaleEnded?.(productId)) ?? false
  const subtotal = quote?.subtotal ?? (cart ? subtotalOf(cart.items, priceOf) : null)
  const useLoyalty = redeem && (quote?.pointsToRedeem ?? 0) > 0
  const waitingForQuote = redeem && !quote
  const giftNote = includeNote ? note.trim() : null
  const noteFee = includeNote ? quote?.giftNoteOptionFee ?? 0 : 0
  const checkoutBlocked = busy || hasEndedSales || waitingForQuote
    || (includeNote && (!giftNote || !quote || giftNote.length > quote.maxGiftNoteLength))
  const discount = useLoyalty ? quote?.discount ?? 0 : 0
  const cardTotal = useLoyalty ? quote?.total ?? null : subtotal
  const estimatedTotal = cardTotal === null ? null : cardTotal + noteFee
  const estimatedPoints = quote && loyaltyPolicy && cardTotal !== null
    ? Math.floor(cardTotal / loyaltyPolicy.tomansPerEarnedPoint) : null
  const walletShortfall = walletBalance != null && estimatedTotal !== null
    ? Math.max(0, estimatedTotal - walletBalance) : 0

  function checkout(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!checkoutBlocked) onCheckout({ useLoyalty, giftNote, giftRecipient: recipient.trim() || null })
  }

  return (
    <section>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
        <h1 className="page-title">Your cart</h1>
        <CheckoutSteps current="cart" />
      </div>
      {loading ? (
        <p role="status" className="text-muted">Loading your cart…</p>
      ) : loadError ? (
        <div className="surface space-y-4">
          <p role="alert" className="error-message">{loadError}</p>
          <button type="button" className="secondary-button" onClick={onReload}>Reload cart</button>
        </div>
      ) : !cart?.items.length ? (
        <div className="surface space-y-4">
          <p>Your cart is empty.</p>
          <a href="#/" className="primary-button">Browse gift cards</a>
        </div>
      ) : (
        <form onSubmit={checkout} className="grid items-start gap-5 md:grid-cols-[minmax(0,1.6fr)_minmax(19rem,1fr)]">
          <div className="space-y-5">
            <CartItems items={cart.items} productName={productName} priceOf={priceOf}
              hasSaleEnded={hasSaleEnded} busy={busy} onQuantity={onQuantity} onRemove={onRemove} />
            <GiftOptions quote={quote} recipient={recipient} includeNote={includeNote} note={note}
              busy={busy} onRecipientChange={setRecipient} onIncludeNoteChange={setIncludeNote} onNoteChange={setNote} />
          </div>

          <CartSummary quote={quote} quoteLoading={quoteLoading} quoteFailed={quoteFailed}
            loyaltyPolicy={loyaltyPolicy} points={points} redeem={redeem} useLoyalty={useLoyalty}
            hasEndedSales={hasEndedSales} busy={busy} checkoutBlocked={checkoutBlocked}
            subtotal={subtotal} discount={discount} noteFee={noteFee} estimatedTotal={estimatedTotal}
            estimatedPoints={estimatedPoints} walletShortfall={walletShortfall}
            onRedeemChange={setRedeem} onTopUp={onTopUp} />
        </form>
      )}
    </section>
  )
}
