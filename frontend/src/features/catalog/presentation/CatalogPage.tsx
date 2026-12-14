import { useEffect, useState } from 'react'
import type { ListGiftCardProducts } from '../application/list_gift_card_products'
import type { GiftCardProduct } from '../domain/gift_card_product'
import { CatalogCard } from './CatalogCard'

type CatalogState =
  | { status: 'loading' }
  | { status: 'ready'; products: GiftCardProduct[] }
  | { status: 'error' }

type CatalogPageProps = {
  listGiftCardProducts: ListGiftCardProducts
}

const initialCatalog: CatalogState = { status: 'loading' }

export function CatalogPage({ listGiftCardProducts }: CatalogPageProps) {
  const [catalog, setCatalog] = useState<CatalogState>(initialCatalog)
  const [requestNumber, setRequestNumber] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    listGiftCardProducts(controller.signal)
      .then((products) => {
        if (!controller.signal.aborted) {
          setCatalog({ status: 'ready', products })
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) {
          setCatalog({ status: 'error' })
        }
      })

    return () => controller.abort()
  }, [listGiftCardProducts, requestNumber])

  function retry() {
    setCatalog(initialCatalog)
    setRequestNumber((previous) => previous + 1)
  }

  return (
    <section aria-labelledby="catalog-heading">
      <h1 id="catalog-heading" className="mb-8 font-serif text-5xl tracking-tight sm:text-6xl">
        Gift cards
      </h1>

      {catalog.status === 'loading' && (
        <p role="status" className="text-muted">Loading gift cards…</p>
      )}

      {catalog.status === 'error' && (
        <div className="rounded-2xl border border-line bg-white p-6">
          <p role="alert">Couldn’t load the catalog. Please try again.</p>
          <button
            type="button"
            onClick={retry}
            className="mt-4 rounded-lg bg-pine px-4 py-2 text-sm font-semibold text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-pine"
          >
            Retry
          </button>
        </div>
      )}

      {catalog.status === 'ready' && (
        catalog.products.length === 0 ? (
          <p className="text-muted">No gift cards are available right now.</p>
        ) : (
          <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {catalog.products.map(({ id, title, priceInTomans }) => (
              <li key={id}>
                <CatalogCard title={title} priceInTomans={priceInTomans} />
              </li>
            ))}
          </ul>
        )
      )}
    </section>
  )
}
