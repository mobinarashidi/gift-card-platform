import { useEffect, useState } from 'react'
import type { OrderingRepository } from '../../../application/ordering/ordering'
import { RequestError } from '../../../application/requestError'
import type { PurchasedCard } from '../../../application/ordering/orderDetails'
import { CardGridSkeleton } from '../../../presentation/components/CardGridSkeleton'
import type { DownloadGiftCard } from '../../../presentation/features/cards/GiftCardPrintDialog'
import { PurchasedCardTile } from '../../../presentation/features/cards/PurchasedCardTile'

type Props = {
  downloadGiftCard: DownloadGiftCard
  token: string
  ordering: OrderingRepository
  onSessionExpired: () => void
}

export function MyCardsPage({ token, ordering, onSessionExpired, downloadGiftCard }: Props) {
  const [cards, setCards] = useState<PurchasedCard[] | null>(null)
  const [error, setError] = useState('')
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    ordering.listPurchasedCards(token, controller.signal).then((items) => {
      if (!controller.signal.aborted) setCards(items)
    }).catch((failure: unknown) => {
      if (controller.signal.aborted) return
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setError(failure instanceof Error ? failure.message : 'Could not load your cards.')
    })
    return () => controller.abort()
  }, [ordering, token, onSessionExpired, refresh])

  return (
    <section>
      <h1 className="page-title mb-6">My gift cards</h1>
      {error ? (
        <div className="surface space-y-3">
          <p role="alert" className="error-message">{error}</p>
          <button type="button" className="secondary-button" onClick={() => {
            setError('')
            setRefresh((current) => current + 1)
          }}>Reload cards</button>
        </div>
      ) : cards === null ? (
        <CardGridSkeleton label="Loading your cards…" />
      ) : cards.length === 0 ? (
        <div className="surface space-y-3">
          <p>You haven’t purchased any gift cards yet.</p>
          <a href="#/" className="primary-button">Browse gift cards</a>
        </div>
      ) : (
        <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {cards.map(({ card, title }) => (
            <li key={card.code}>
              <PurchasedCardTile card={card} title={title} downloadGiftCard={downloadGiftCard} heading="h2" />
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
