import { useEffect, useState } from 'react'
import { AppLayout } from '../presentation/layouts/AppLayout'
import { StoreNav } from '../presentation/layouts/StoreNav'
import type { ListGiftCardProducts } from '../application/catalog/listGiftCardProducts'
import { CatalogPage } from './pages/catalog/CatalogPage'
import { useCatalog } from '../presentation/features/catalog/hooks/useCatalog'
import type { Authenticate } from '../application/identity/authenticate'
import { MyCardsPage } from './pages/cards/MyCardsPage'
import { AuthForm } from '../presentation/features/identity/AuthForm'
import type { LoyaltyPolicy, ReadLoyaltyBalance, ReadLoyaltyPolicy } from '../application/loyalty/loyalty'
import type { OrderingRepository } from '../application/ordering/ordering'
import { CartPage } from './pages/cart/CartPage'
import type { PaymentRepository } from '../application/payments/payments'
import type { WalletRepository } from '../application/wallet/wallet'
import { navigate, useRoute, visibleRoute } from './navigation'
import type { DownloadGiftCard } from '../presentation/features/cards/GiftCardPrintDialog'
import { MyOrdersPage } from './pages/orders/MyOrdersPage'
import { OrderScreen } from './pages/orders/OrderScreen'
import { useCartQuote } from '../presentation/features/ordering/hooks/useCartQuote'
import { useCustomer } from '../presentation/features/customer/hooks/useCustomer'
import type { CustomerStorage } from '../presentation/features/customer/hooks/useCustomer'
import { useWallet } from '../presentation/features/wallet/hooks/useWallet'
import { WalletTopUpDialog } from '../presentation/features/wallet/WalletTopUpDialog'

type AppProps = {
  customerStorage: CustomerStorage
  downloadGiftCard: DownloadGiftCard
  listGiftCardProducts: ListGiftCardProducts
  authenticate: Authenticate
  ordering: OrderingRepository
  payments: PaymentRepository
  wallet: WalletRepository
  readLoyaltyBalance: ReadLoyaltyBalance
  readLoyaltyPolicy: ReadLoyaltyPolicy
}

const pageTitles = {
  catalog: 'Gift cards',
  account: 'Sign in',
  cart: 'Your cart',
  cards: 'My gift cards',
  orders: 'My orders',
  order: 'Order details',
}

export default function App({
  listGiftCardProducts, authenticate, ordering, payments, wallet, readLoyaltyBalance, readLoyaltyPolicy,
  customerStorage, downloadGiftCard,
}: AppProps) {
  const route = useRoute()
  const { catalog, retry } = useCatalog(listGiftCardProducts)
  const customer = useCustomer({
    ordering, readBalance: readLoyaltyBalance, ...customerStorage,
    onOrderPlaced: (orderId) => navigate('#/orders/' + orderId),
  })
  const { session, cart, points, loadingCart, cartLoadError, busy, error, notice } = customer
  const view = visibleRoute(route, Boolean(session))
  const cartQuote = useCartQuote(
    ordering, view.page === 'cart' ? session?.token ?? null : null, cart, points, customer.expireSession,
  )
  const walletState = useWallet(wallet, session?.token ?? null, customer.expireSession)
  const [walletDialogToken, setWalletDialogToken] = useState<string | null>(null)

  function openTopUp() {
    if (session && walletState.balance) setWalletDialogToken(session.token)
  }
  const [loyaltyPolicy, setLoyaltyPolicy] = useState<LoyaltyPolicy | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    readLoyaltyPolicy(controller.signal).then((policy) => {
      if (!controller.signal.aborted) setLoyaltyPolicy(policy)
    }).catch(() => {
      if (!controller.signal.aborted) setLoyaltyPolicy(null)
    })
    return () => controller.abort()
  }, [readLoyaltyPolicy])

  useEffect(() => {
    document.title = `${pageTitles[view.page]} – Gift Card Platform`
  }, [view.page])

  const products = catalog.status === 'ready' ? catalog.products : []
  const findProduct = (id: string) => products.find((item) => item.id === id)
  const productName = (id: string) => findProduct(id)?.title ?? `Gift card (${id})`
  const quantityInCart = (id: string) => cart?.items.find((item) => item.productId === id)?.quantity ?? 0
  const cartCount = cart?.items.reduce((count, item) => count + item.quantity, 0) ?? 0

  function renderPage() {
    if (view.page === 'catalog') {
      return (
        <CatalogPage catalog={catalog} retry={retry} signedIn={Boolean(session)}
          busy={busy || loadingCart || Boolean(cartLoadError)} quantityInCart={quantityInCart}
          onAdd={(productId) => session ? customer.addProduct(productId) : navigate('#/account')} />
      )
    }
    if (!session || view.page === 'account') {
      return (
        <AuthForm onAuthenticate={async (mode, credentials) => {
          customer.changeSession(await authenticate(mode, credentials))
          if (route.page === 'account') navigate('#/')
        }} />
      )
    }
    if (view.page === 'cart') {
      return (
        <CartPage cart={cart} {...cartQuote} points={points} loyaltyPolicy={loyaltyPolicy} productName={productName}
          walletBalance={walletState.balance?.balance ?? null} onTopUp={openTopUp}
          priceOf={(id) => findProduct(id)?.priceInTomans}
          hasSaleEnded={(id) => findProduct(id)?.saleEnded ?? false}
          busy={busy} loading={loadingCart} loadError={cartLoadError} onReload={customer.reloadCart}
          onQuantity={customer.setQuantity} onRemove={customer.removeProduct} onCheckout={customer.checkout} />
      )
    }
    if (view.page === 'cards') {
      return <MyCardsPage downloadGiftCard={downloadGiftCard} key={session.token} token={session.token} ordering={ordering}
        onSessionExpired={customer.expireSession} />
    }
    if (view.page === 'orders') {
      return <MyOrdersPage key={session.token} token={session.token} ordering={ordering}
        onSessionExpired={customer.expireSession} />
    }
    return (
      <OrderScreen downloadGiftCard={downloadGiftCard} key={session.token + ':' + view.orderId} orderId={view.orderId} token={session.token}
        ordering={ordering} payments={payments} walletBalance={walletState.balance} loyaltyPolicy={loyaltyPolicy} productName={productName}
        onWalletChanged={walletState.refresh} onTopUp={openTopUp}
        onSessionExpired={customer.expireSession} onPaymentChanged={customer.refreshPoints} />
    )
  }

  return (
    <AppLayout navigation={
      <StoreNav activePage={view.page} signedIn={Boolean(session)} cartCount={cartCount} points={points}
        walletBalance={walletState.balance?.balance ?? null} walletError={walletState.error}
        onTopUp={openTopUp} onReloadWallet={() => void walletState.refresh()} onSignOut={() => {
          customer.changeSession(null)
          navigate('#/')
        }} />
    }>
      {/* Signed in: the card and cart counters already show the change, so the message is read aloud only. */}
      <div role="status" className={session ? 'sr-only' : 'empty:hidden mb-4 text-sm font-medium text-brand'}>
        {notice && (view.page === 'catalog' || !session) ? notice : null}
      </div>
      {error && <p role="alert" className="error-message mb-4">{error}</p>}
      {cartLoadError && view.page === 'catalog' && (
        <div className="mb-4 space-y-3">
          <p role="alert" className="error-message">{cartLoadError}</p>
          <button type="button" className="secondary-button" onClick={customer.reloadCart}>Reload cart</button>
        </div>
      )}
      {renderPage()}
      {session && walletDialogToken === session.token && walletState.balance && (
        <WalletTopUpDialog token={session.token} wallet={wallet} balance={walletState.balance}
          onClose={() => setWalletDialogToken(null)} onTopUp={() => void walletState.refresh()}
          onSessionExpired={customer.expireSession} />
      )}
    </AppLayout>
  )
}
