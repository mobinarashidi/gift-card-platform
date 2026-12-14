import { AppLayout } from '../presentation/layouts/AppLayout'
import type { ListGiftCardProducts } from '../features/catalog/application/list_gift_card_products'
import { CatalogPage } from '../features/catalog/presentation/CatalogPage'

type AppProps = {
  listGiftCardProducts: ListGiftCardProducts
}

export default function App({ listGiftCardProducts }: AppProps) {
  return (
    <AppLayout>
      <CatalogPage listGiftCardProducts={listGiftCardProducts} />
    </AppLayout>
  )
}
