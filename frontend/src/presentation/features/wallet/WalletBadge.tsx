import { formatAmount } from '../../formatters/formatAmount'

type Props = {
  walletBalance: number | null
  walletError: string
  onTopUp: () => void
  onReloadWallet: () => void
}

export function WalletBadge({ walletBalance, walletError, onTopUp, onReloadWallet }: Props) {
  return (
    <div className="flex min-w-0 items-center rounded-lg border border-brand/15 bg-brand/5">
      <div className="min-w-0 px-1.5 py-1 leading-tight sm:px-2.5">
        <span className="block text-xs leading-none text-muted">Wallet</span>
        <span className="block text-xs font-bold break-all tabular-nums text-ink" aria-live="polite">
          {walletBalance !== null ? formatAmount(walletBalance) : walletError ? 'Unavailable' : 'Loading…'}
        </span>
      </div>
      {walletError ? (
        <button type="button" className="min-h-9 shrink-0 border-l border-brand/15 px-2 text-xs font-semibold text-brand"
          aria-label="Reload wallet" onClick={onReloadWallet}>Retry</button>
      ) : (
        <button type="button" className="flex h-9 w-8 min-[360px]:w-9 shrink-0 items-center justify-center rounded-r-lg border-l border-brand/15 text-brand hover:bg-brand/10 disabled:opacity-50"
          aria-label="Top up wallet" title="Top up wallet" disabled={walletBalance === null} onClick={onTopUp}>
          <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4.5">
            <path d="M20 8V5a1 1 0 0 0-1-1H6a3 3 0 0 0 0 6h13a1 1 0 0 1 1 1v2m-17-6v10a3 3 0 0 0 3 3h7m3-3h6m-3-3v6" />
          </svg>
        </button>
      )}
    </div>
  )
}
