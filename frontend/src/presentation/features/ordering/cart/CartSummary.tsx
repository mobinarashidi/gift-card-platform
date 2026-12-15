import type { FormEvent } from 'react'
import type { LoyaltyPolicy } from '../../../../application/loyalty/loyalty'
import type { CartQuote } from '../../../../application/ordering/orderDetails'
import { formatAmount, formatPoints } from '../../../formatters/formatAmount'

type Props = {
  quote?: CartQuote | null
  quoteLoading?: boolean
  quoteFailed?: boolean
  loyaltyPolicy?: LoyaltyPolicy | null
  points: number | null
  redeem: boolean
  useLoyalty: boolean
  hasEndedSales: boolean
  busy: boolean
  checkoutBlocked: boolean
  subtotal: number | null
  discount: number
  noteFee: number
  estimatedTotal: number | null
  estimatedPoints: number | null
  walletShortfall: number
  onRedeemChange: (value: boolean) => void
  onCheckout: (event: FormEvent<HTMLFormElement>) => void
  onTopUp?: () => void
}

export function CartSummary({
  quote, quoteLoading, quoteFailed, loyaltyPolicy, points, redeem, useLoyalty, hasEndedSales,
  busy, checkoutBlocked, subtotal, discount, noteFee, estimatedTotal, estimatedPoints, walletShortfall,
  onRedeemChange, onCheckout, onTopUp,
}: Props) {
  return (
    <form onSubmit={onCheckout} className="surface space-y-5 md:sticky md:top-6">
      <h2 className="text-lg font-semibold">Order summary</h2>
      <div className="space-y-1">
        <div className="flex items-center justify-between gap-3">
          <label htmlFor="redeem-points" className="text-sm font-medium">Use loyalty points</label>
          <input id="redeem-points" aria-describedby="loyalty-note" type="checkbox" role="switch" className="switch"
            checked={redeem && (!quote || useLoyalty)}
            disabled={busy || hasEndedSales || (!redeem && !quote?.pointsToRedeem)}
            onChange={(event) => onRedeemChange(event.target.checked)} />
        </div>
        {points !== null && <p className="text-xs font-semibold text-brand">{formatPoints(points)} available</p>}
        <p id="loyalty-note" className="text-xs text-muted">
          {hasEndedSales ? 'Remove expired items to check your discount.'
            : quoteLoading ? 'Checking your eligible discount…'
            : quoteFailed ? 'Loyalty quote unavailable. You can continue without points.'
            : useLoyalty && quote ? `${formatPoints(quote.pointsToRedeem)} will be used.`
            : quote && !quote.pointsToRedeem ? 'No points can be applied to this order.'
            : loyaltyPolicy ? `Up to ${loyaltyPolicy.maxDiscountPercent}% off. Pay at least ${formatAmount(loyaltyPolicy.minPaymentAfterDiscount)} after a discount.`
            : 'Applies your maximum eligible discount.'}
        </p>
      </div>
      {subtotal !== null && (
        <dl className="space-y-2 border-t border-line pt-5 text-sm tabular-nums">
          <div className="flex justify-between gap-3"><dt>Subtotal</dt><dd>{formatAmount(subtotal)}</dd></div>
          {discount > 0 && (
            <div className="flex justify-between gap-3 text-emerald-800">
              <dt>Loyalty discount</dt><dd>−{formatAmount(discount)}</dd>
            </div>
          )}
          {noteFee > 0 && (
            <div className="flex justify-between gap-3"><dt>Gift note</dt><dd>{formatAmount(noteFee)}</dd></div>
          )}
          {estimatedTotal !== null && (
            <div className="flex justify-between gap-3 border-t border-dashed border-line pt-3 text-base font-bold">
              <dt>Estimated total</dt><dd>{formatAmount(estimatedTotal)}</dd>
            </div>
          )}
        </dl>
      )}
      {estimatedPoints !== null && estimatedPoints > 0 && (
        <p className="text-sm font-semibold text-emerald-800">Earn {formatPoints(estimatedPoints)} after payment</p>
      )}
      {walletShortfall > 0 && (
        <div className="space-y-2 rounded-lg bg-amber-50 p-3 text-sm text-amber-950">
          <p>Your wallet is short by {formatAmount(walletShortfall)}.</p>
          {onTopUp && <button type="button" className="secondary-button w-full" onClick={onTopUp}>Top up wallet</button>}
        </div>
      )}
      {hasEndedSales && <p role="status" className="error-message">Remove expired items to continue.</p>}
      <button className="primary-button w-full" disabled={checkoutBlocked}>
        {busy ? 'Working…' : 'Continue to payment'}
      </button>
      <p className="text-center text-xs text-muted">You pay from your wallet on the next step.</p>
    </form>
  )
}
