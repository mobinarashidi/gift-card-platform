import type { WalletBalance } from '../../../application/wallet/wallet'
import type { PaymentAttempt } from '../../../domain/payments/paymentAttempt'
import { formatAmount, formatPoints } from '../../formatters/formatAmount'

type Props = {
  attempts: PaymentAttempt[]
  wallet: WalletBalance | null
  total: number
  earnedPoints: number | null
  paid: boolean
  processing?: boolean
  disabled?: boolean
  onPay: () => void
  onVerify: (attemptId: string) => void
  onTopUp?: () => void
}

export function PaymentPanel({
  attempts, wallet, total, earnedPoints, paid, processing = false, disabled = false, onPay, onVerify, onTopUp,
}: Props) {
  const last = attempts.at(-1)
  const busy = processing || disabled

  if (paid) {
    return (
      <div role="status" className="space-y-1 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
        <p className="flex items-center gap-2 font-bold">
          <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"
            strokeLinecap="round" strokeLinejoin="round" className="size-4.5 shrink-0"><path d="m5 12 5 5 9-10" /></svg>
          Payment confirmed
        </p>
        {earnedPoints !== null && earnedPoints > 0 && (
          <p>You earned {formatPoints(earnedPoints)} to use on a later order.</p>
        )}
        {wallet && <p>Wallet balance: {formatAmount(wallet.balance)}</p>}
      </div>
    )
  }

  if (last?.status === 'pending') {
    return (
      <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50 p-4">
        <p role="status" className="text-sm text-amber-950">Check the result of your earlier payment before using your wallet.</p>
        <button type="button" className="secondary-button w-full" disabled={busy}
          onClick={() => onVerify(last.id)}>{processing ? 'Checking payment…' : 'Check payment'}</button>
      </div>
    )
  }

  const remainingBalance = wallet === null ? null : wallet.balance - total
  const shortfall = remainingBalance === null ? 0 : Math.max(0, -remainingBalance)

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-line bg-paper p-4">
        <h3 className="font-semibold">Wallet</h3>
        {remainingBalance !== null && remainingBalance >= 0 && (
          <dl className="mt-2 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 text-sm tabular-nums">
            <dt className="font-medium">Balance after payment</dt>
            <dd className="font-bold">{formatAmount(remainingBalance)}</dd>
          </dl>
        )}
        {remainingBalance === null && (
          <p className="mt-2 text-sm text-muted">Wallet balance unavailable.</p>
        )}
        {shortfall > 0 && (
          <div className="mt-2 space-y-3">
            <p className="text-sm text-amber-900">Short by {formatAmount(shortfall)}. Top up your wallet to pay.</p>
            {onTopUp && <button type="button" className="secondary-button w-full" disabled={busy} onClick={onTopUp}>Top up wallet</button>}
          </div>
        )}
      </div>
      {last?.status === 'failed' && (
        <p role="status" className="error-message">
          Payment failed. No funds or points were deducted for that attempt. You can try again.
        </p>
      )}
      <button type="button" className="primary-button w-full" disabled={busy || !wallet} onClick={onPay}>
        {processing ? 'Paying with wallet…' : last?.status === 'failed' ? 'Retry payment' : 'Pay with wallet'}
      </button>
    </div>
  )
}
