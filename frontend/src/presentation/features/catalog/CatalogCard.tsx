import { CardExpiry, CardValue } from '../../components/CardValue'
import { GiftCardFace } from '../../components/GiftCardFace'
import type { GiftCardProduct } from '../../../domain/catalog/giftCardProduct'

type CatalogCardProps = GiftCardProduct & {
  inCart: number
  onAdd: () => void
  busy: boolean
  signedIn: boolean
}

export function CatalogCard({
  id, title, priceInTomans, saleEndsAt, saleEnded, inCart, onAdd, busy, signedIn,
}: CatalogCardProps) {
  const action = saleEnded ? 'Expired: ' + title : signedIn ? 'Add to cart: ' + title : 'Sign in to add ' + title

  return (
    <article className="space-y-3">
      <GiftCardFace productId={id} title={title} heading="h2" className={saleEnded ? 'grayscale' : undefined}
        detail={<CardExpiry date={saleEndsAt} expired={saleEnded} />}
        stub={<CardValue amount={priceInTomans} />} />
      <div className="flex items-center justify-between gap-3">
        {inCart > 0 && <p className="text-sm text-muted">{inCart} in your cart</p>}
        <button type="button" className={(saleEnded ? 'secondary-button' : 'primary-button') + ' ml-auto gap-2'}
          onClick={onAdd} disabled={busy || saleEnded} aria-label={action}>
          {saleEnded ? 'Expired' : (
            <>
              <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4.5">
                <path d="M2 4h3l2.5 11h11l1-4M7 8h5m5-4v6m-3-3h6" />
                <circle cx="9" cy="19" r="1" /><circle cx="18" cy="19" r="1" />
              </svg>
              Add to cart
            </>
          )}
        </button>
      </div>
    </article>
  )
}
