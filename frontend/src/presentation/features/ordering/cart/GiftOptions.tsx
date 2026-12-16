import type { CartQuote } from '../../../../application/ordering/orderDetails'
import { formatAmount } from '../../../formatters/formatAmount'

type Props = {
  quote?: CartQuote | null
  recipient: string
  includeNote: boolean
  note: string
  busy: boolean
  onRecipientChange: (value: string) => void
  onIncludeNoteChange: (value: boolean) => void
  onNoteChange: (value: string) => void
}

export function GiftOptions({
  quote, recipient, includeNote, note, busy, onRecipientChange, onIncludeNoteChange, onNoteChange,
}: Props) {
  return (
    <section className="surface space-y-5" aria-labelledby="gift-options-heading">
      <h2 id="gift-options-heading" className="text-lg font-semibold">Gift options</h2>
      <div className="space-y-1.5">
        <label htmlFor="gift-recipient" className="text-sm font-medium">
          Recipient name <span className="font-normal text-muted">(optional)</span>
        </label>
        <input id="gift-recipient" type="text" dir="auto" className="field"
          value={recipient} maxLength={quote?.maxGiftRecipientLength} disabled={busy || !quote}
          onChange={(event) => onRecipientChange(event.target.value)} />
      </div>
      {(quote || includeNote) && (
        <div className="space-y-3 border-t border-line pt-5">
          <div className="flex items-center justify-between gap-3">
            <label htmlFor="include-note" className="text-sm font-medium">
              Add a gift note {quote && <span className="font-normal text-muted">(+{formatAmount(quote.giftNoteOptionFee)})</span>}
            </label>
            <input id="include-note" type="checkbox" role="switch" className="switch" checked={includeNote}
              onChange={(event) => onIncludeNoteChange(event.target.checked)} disabled={busy} />
          </div>
          {includeNote && !quote && (
            <p className="text-xs text-muted">Gift note pricing is unavailable. You can continue without the note.</p>
          )}
          {includeNote && quote && (
            <div className="space-y-1">
              <label className="sr-only" htmlFor="gift-note">Gift note</label>
              <textarea id="gift-note" className="field resize-y" rows={3} dir="auto" required
                value={note} maxLength={quote.maxGiftNoteLength} disabled={busy}
                aria-describedby="gift-note-hint gift-note-count"
                placeholder="Write a message for the recipient"
                onChange={(event) => onNoteChange(event.target.value)} />
              <div className="flex flex-wrap justify-between gap-x-3 gap-y-1 text-xs text-muted">
                <p id="gift-note-hint">Enter a message or turn off the gift note to continue.</p>
                <p id="gift-note-count" className="ml-auto tabular-nums">{note.length}/{quote.maxGiftNoteLength}</p>
              </div>
            </div>
          )}
        </div>
      )}
    </section>
  )
}
