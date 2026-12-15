import type { Ref } from 'react'
import type { DeliveredCard } from '../../../application/ordering/orderDetails'
import { CardExpiry, CardValue } from '../../components/CardValue'
import { GiftCardFace } from '../../components/GiftCardFace'

export type PrintableGiftCardProps = { card: DeliveredCard; title: string }

export function PrintableGiftCard({ card, title, sheetRef }: PrintableGiftCardProps & { sheetRef?: Ref<HTMLElement> }) {
  return (
    <article ref={sheetRef} className="gift-print-sheet space-y-5 text-center">
      <div className="space-y-2">
        <h2 className="break-words text-2xl font-extrabold tracking-tight">
          {card.giftRecipient ? <>Hello, <bdi>{card.giftRecipient}</bdi></> : 'A gift for you'}
        </h2>
        {card.giftNote && (
          <p dir="auto" className="mx-auto max-w-prose whitespace-pre-wrap break-words text-sm leading-6 text-muted">
            {card.giftNote}
          </p>
        )}
      </div>
      <GiftCardFace productId={card.productId} title={title} heading="h3" designId={card.designId}
        detail={<CardExpiry date={card.expiresAt} expired={card.status === 'expired'} />}
        stub={<CardValue amount={card.unitPrice} />} />
      <div className="rounded-lg border border-line px-4 py-3">
        <p className="text-xs font-semibold text-muted">Gift card code</p>
        <p dir="ltr" className="mt-1 break-all font-mono text-sm font-semibold">{card.code}</p>
      </div>
    </article>
  )
}
