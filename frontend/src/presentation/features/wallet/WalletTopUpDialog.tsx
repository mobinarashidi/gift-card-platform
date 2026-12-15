import { useEffect, useRef, useState } from 'react'
import { RequestError } from '../../../application/requestError'
import type { WalletBalance, WalletRepository } from '../../../application/wallet/wallet'
import { formatAmount } from '../../formatters/formatAmount'

type Props = {
  token: string
  wallet: WalletRepository
  balance: WalletBalance
  onClose: () => void
  onTopUp: () => void
  onSessionExpired: () => void
}

export function WalletTopUpDialog({
  token, wallet, balance, onClose, onTopUp, onSessionExpired,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const request = useRef<string | null>(null)
  const locked = useRef(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])

  async function addCredit() {
    if (locked.current) return
    locked.current = true
    setBusy(true)
    setError('')
    try {
      const id = request.current ?? crypto.randomUUID()
      request.current = id
      await wallet.topUpDemo(token, id)
      onTopUp()
      onClose()
    } catch (failure) {
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setError(failure instanceof Error ? failure.message : 'Could not add demo credit.')
    } finally {
      locked.current = false
      setBusy(false)
    }
  }

  return (
    <dialog ref={dialog} aria-labelledby="top-up-title" onCancel={(event) => {
      event.preventDefault()
      if (!locked.current) onClose()
    }} className="m-auto w-[calc(100%-2rem)] max-w-md rounded-2xl border border-line bg-white p-6 text-ink shadow-xl backdrop:bg-ink/50">
      <div className="flex items-center justify-between gap-4">
        <h2 id="top-up-title" className="text-lg font-semibold">Top up wallet</h2>
        <button type="button" className="inline-flex size-10 items-center justify-center rounded-lg text-muted hover:bg-paper hover:text-ink disabled:opacity-50"
          aria-label="Close" disabled={busy} onClick={onClose}>
          <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
            strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-5"><path d="M6 6l12 12M18 6 6 18" /></svg>
        </button>
      </div>
      <dl className="my-5 space-y-3 rounded-xl bg-paper p-4 text-sm tabular-nums">
        <div className="flex flex-wrap justify-between gap-x-3"><dt>Current balance</dt><dd>{formatAmount(balance.balance)}</dd></div>
        <div className="flex flex-wrap justify-between gap-x-3"><dt>Demo credit</dt><dd>+{formatAmount(balance.demoTopUpAmount)}</dd></div>
        <div className="flex flex-wrap justify-between gap-x-3 border-t border-line pt-3 font-semibold">
          <dt>Balance after top-up</dt><dd>{formatAmount(balance.balance + balance.demoTopUpAmount)}</dd>
        </div>
      </dl>
      {error && <p role="alert" className="error-message mb-4">{error}</p>}
      <button type="button" className="primary-button w-full" disabled={busy} onClick={() => void addCredit()}>
        {busy ? 'Adding credit…' : 'Add demo credit'}
      </button>
    </dialog>
  )
}
