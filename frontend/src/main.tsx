import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './app/App'
import { createListGiftCardProducts } from './application/catalog/listGiftCardProducts'
import { catalogRepository } from './infrastructure/catalog/catalogRepository'
import { createAuthenticate } from './application/identity/authenticate'
import { identityRepository } from './infrastructure/identity/identityRepository'
import { readLoyaltyBalance, readLoyaltyPolicy } from './infrastructure/loyalty/loyaltyRepository'
import { orderingRepository } from './infrastructure/ordering/orderingRepository'
import { paymentRepository } from './infrastructure/payments/paymentRepository'
import { walletRepository } from './infrastructure/wallet/walletRepository'
import { cartStorage, readSession, saveSession } from './infrastructure/storage/sessionStorage'
import { downloadGiftCardPdf } from './infrastructure/pdf/downloadGiftCardPdf'
import './index.css'

const listGiftCardProducts = createListGiftCardProducts(catalogRepository)

const authenticate = createAuthenticate(identityRepository)

const root = document.getElementById('root')
if (!root) {
  throw new Error('The application root element is missing.')
}

createRoot(root).render(
  <StrictMode>
    <App
      customerStorage={{ cartStorage, readSession, saveSession }}
      downloadGiftCard={downloadGiftCardPdf}
      listGiftCardProducts={listGiftCardProducts}
      authenticate={authenticate}
      readLoyaltyBalance={readLoyaltyBalance}
      ordering={orderingRepository}
      payments={paymentRepository}
      wallet={walletRepository}
      readLoyaltyPolicy={readLoyaltyPolicy}
    />
  </StrictMode>,
)
