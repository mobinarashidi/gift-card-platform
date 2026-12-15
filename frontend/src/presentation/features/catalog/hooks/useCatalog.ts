import { useEffect, useState } from 'react'
import type { ListGiftCardProducts } from '../../../../application/catalog/listGiftCardProducts'
import type { GiftCardProduct } from '../../../../domain/catalog/giftCardProduct'

export type CatalogState =
  | { status: 'loading' }
  | { status: 'ready'; products: GiftCardProduct[] }
  | { status: 'error' }

const initialCatalog: CatalogState = { status: 'loading' }

export function useCatalog(listGiftCardProducts: ListGiftCardProducts) {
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

  return { catalog, retry }
}
