import type { GiftCardProduct } from '../domain/gift_card_product'

type CatalogCardProps = Pick<GiftCardProduct, 'title' | 'priceInTomans'>

const formatAmount = new Intl.NumberFormat('en')

export function CatalogCard({ title, priceInTomans }: CatalogCardProps) {
  return (
    <article className="flex min-h-40 flex-col justify-between gap-6 rounded-2xl border border-line bg-white p-6">
      <h2 className="font-serif text-2xl leading-tight">{title}</h2>
      <p className="font-semibold tabular-nums text-pine">
        {formatAmount.format(priceInTomans)}
        <span className="ml-1.5 text-sm font-normal text-muted">toman</span>
      </p>
    </article>
  )
}
