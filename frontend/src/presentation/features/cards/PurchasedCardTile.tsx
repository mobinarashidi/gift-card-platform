import { useState } from 'react'
import { GiftCardPrintDialog } from './GiftCardPrintDialog'
import type { DownloadGiftCard } from './GiftCardPrintDialog'
import type { DeliveredCard } from '../../../application/ordering/orderDetails'
import { CardExpiry, CardValue } from '../../components/CardValue'
import { GiftCardFace } from '../../components/GiftCardFace'

export function PurchasedCardTile({ card, title, heading, downloadGiftCard }: {
  downloadGiftCard: DownloadGiftCard
  card: DeliveredCard
  title: string
  heading: 'h2' | 'h3'
}) {
  const [showPrint, setShowPrint] = useState(false)
  const expired = card.status === 'expired'
  return (
    <article className="space-y-3">
      <GiftCardFace productId={card.productId} title={title} heading={heading} designId={card.designId}
        className={expired ? 'grayscale' : undefined}
        detail={<CardExpiry date={card.expiresAt} expired={expired} />}
        stub={<CardValue amount={card.unitPrice} />} />
      <button type="button" className="secondary-button w-full" onClick={() => setShowPrint(true)}>
        Preview gift card
      </button>
      {showPrint && <GiftCardPrintDialog card={card} title={title} downloadGiftCard={downloadGiftCard} onClose={() => setShowPrint(false)} />}
    </article>
  )
}
