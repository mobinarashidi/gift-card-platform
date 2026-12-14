import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './app/App'
import { createListGiftCardProducts } from './features/catalog/application/list_gift_card_products'
import { catalogRepository } from './features/catalog/infrastructure/catalog_repository'
import './index.css'

const listGiftCardProducts = createListGiftCardProducts(catalogRepository)

const root = document.getElementById('root')
if (!root) {
  throw new Error('The application root element is missing.')
}

createRoot(root).render(
  <StrictMode>
    <App listGiftCardProducts={listGiftCardProducts} />
  </StrictMode>,
)
