import type { GiftCardProduct } from '../../domain/catalog/giftCardProduct'

export type ListGiftCardProducts = (signal: AbortSignal) => Promise<GiftCardProduct[]>

export interface CatalogReader {
  list: ListGiftCardProducts
}

export function createListGiftCardProducts(catalog: CatalogReader): ListGiftCardProducts {
  return (signal) => catalog.list(signal)
}
