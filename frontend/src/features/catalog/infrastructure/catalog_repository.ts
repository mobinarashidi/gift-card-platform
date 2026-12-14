import { requestJson } from '../../../infrastructure/http/request_json'
import type { CatalogReader } from '../application/list_gift_card_products'
import type { GiftCardProduct } from '../domain/gift_card_product'

function toGiftCardProduct(product: unknown): GiftCardProduct {
  if (typeof product !== 'object' || product === null) {
    throw new Error('Invalid catalog product.')
  }

  const { id, title, price } = product as Record<string, unknown>
  if (
    typeof id !== 'string'
    || typeof title !== 'string'
    || typeof price !== 'number'
    || !Number.isSafeInteger(price)
  ) {
    throw new Error('Invalid catalog product.')
  }

  return { id, title, priceInTomans: price }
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
