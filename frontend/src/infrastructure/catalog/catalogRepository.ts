import { requestJson } from '../http/requestJson'
import type { CatalogReader } from '../../application/catalog/listGiftCardProducts'
import type { GiftCardProduct } from '../../domain/catalog/giftCardProduct'

function toGiftCardProduct(product: unknown): GiftCardProduct {
  if (typeof product !== 'object' || product === null) {
    throw new Error('Invalid catalog product.')
  }

  const { id, title, price, sale_ends_at, expired } = product as Record<string, unknown>
  if (
    typeof id !== 'string'
    || typeof title !== 'string'
    || typeof price !== 'number'
    || !Number.isSafeInteger(price)
    || typeof sale_ends_at !== 'string'
    || !Number.isFinite(Date.parse(sale_ends_at))
    || typeof expired !== 'boolean'
  ) {
    throw new Error('Invalid catalog product.')
  }

  return { id, title, priceInTomans: price, saleEndsAt: sale_ends_at, saleEnded: expired }
}

export const catalogRepository: CatalogReader = {
  async list(signal) {
    const products = await requestJson('/catalog', { signal })

    if (!Array.isArray(products)) {
      throw new Error('Invalid catalog response.')
    }

    return products.map(toGiftCardProduct)
  },
}
