import { CardGridSkeleton } from '../../../presentation/components/CardGridSkeleton'
import { CatalogCard } from '../../../presentation/features/catalog/CatalogCard'
import type { CatalogState } from '../../../presentation/features/catalog/hooks/useCatalog'

type Props = {
  catalog: CatalogState
  retry: () => void
  signedIn: boolean
  busy: boolean
  quantityInCart: (productId: string) => number
  onAdd: (productId: string) => void
}

export function CatalogPage({ catalog, retry, signedIn, busy, quantityInCart, onAdd }: Props) {
  return (
    <section aria-labelledby="catalog-heading">
      <h1 id="catalog-heading" className="page-title mb-6">Gift cards</h1>

      {catalog.status === 'loading' && <CardGridSkeleton label="Loading gift cards…" />}

      {catalog.status === 'error' && (
        <div className="surface space-y-4">
          <p role="alert">Couldn’t load the catalog. Please try again.</p>
          <button type="button" onClick={retry} className="primary-button">Retry</button>
        </div>
      )}

      {catalog.status === 'ready' && (
        catalog.products.length === 0 ? (
          <p className="text-muted">No gift cards are available right now.</p>
        ) : (
          <ul className="grid gap-x-6 gap-y-8 sm:grid-cols-2 lg:grid-cols-3">
            {catalog.products.map((product) => (
              <li key={product.id}>
                <CatalogCard {...product} inCart={quantityInCart(product.id)}
                  onAdd={() => onAdd(product.id)} busy={busy} signedIn={signedIn} />
              </li>
            ))}
          </ul>
        )
      )}
    </section>
  )
}
