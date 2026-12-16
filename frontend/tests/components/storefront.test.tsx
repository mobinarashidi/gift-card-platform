import { expect, test } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { PrintableGiftCard } from '../../src/presentation/features/cards/PrintableGiftCard'
import { PurchasedCardTile } from '../../src/presentation/features/cards/PurchasedCardTile'
import { CatalogCard } from '../../src/presentation/features/catalog/CatalogCard'
import { CartPage } from '../../src/app/pages/cart/CartPage'
import { OrderDetails } from '../../src/presentation/features/ordering/OrderDetails'
import { PaymentPanel } from '../../src/presentation/features/payments/PaymentPanel'
import type { Order } from '../../src/application/ordering/orderDetails'

test('offers verification for a pending payment and retry for a failed payment', () => {
  const props = {
    paid: false, total: 50000, earnedPoints: 5,
    wallet: { balance: 0, demoTopUpAmount: 100000 },
    onPay() {}, onVerify() {},
  }

  const pending = renderToStaticMarkup(<PaymentPanel {...props} attempts={[{ id: 'attempt-1', status: 'pending' }]} />)
  expect(pending).toMatch(/Check payment/)
  expect(pending).not.toMatch(/Retry payment/)

  const failed = renderToStaticMarkup(<PaymentPanel {...props} attempts={[{ id: 'attempt-1', status: 'failed' }]} />)
  expect(failed).toMatch(/Retry payment/)
  expect(failed).not.toMatch(/Check payment/)
  expect(failed).toMatch(/Short by 50,000 toman/)
  expect(failed).not.toMatch(/Balance after payment/)

  const preview = renderToStaticMarkup(
    <PaymentPanel {...props} attempts={[]} total={80000} wallet={{ balance: 150000, demoTopUpAmount: 100000 }} />,
  )
  expect(preview).not.toMatch(/Amount to deduct/)
  expect(preview).toMatch(/Balance after payment<\/dt><dd[^>]*>70,000 toman/)
  expect(preview).not.toMatch(/Demo wallet|150,000 toman/)

  const paid = renderToStaticMarkup(<PaymentPanel {...props} paid attempts={[]} />)
  expect(paid).toMatch(/You earned 5 points/)
  expect(paid).not.toMatch(/Pay with wallet/)
})

test('shows order review before payment and progress only during the wallet request', () => {
  const order: Order = {
    id: 'order-1', items: [], status: 'pending_payment', subtotal: 50000,
    discount: 0, total: 50000, pointsToRedeem: 0, cards: [],
    giftNote: null, giftNoteFee: 0, designFeeTotal: 0, giftRecipient: null,
  }
  const payment = {
    attempts: [], wallet: { balance: 100000, demoTopUpAmount: 100000 }, total: 50000,
    earnedPoints: 5, paid: false, onPay() {}, onVerify() {},
  }
  const review = renderToStaticMarkup(
    <OrderDetails downloadGiftCard={async () => {}} order={order} productName={(id) => id} payment={<PaymentPanel {...payment} />} />,
  )
  expect(review).toMatch(/Review and pay/)
  expect(review).toMatch(/Pay with wallet/)
  expect(review).not.toMatch(/Awaiting payment|Paying with wallet/)
  const sending = renderToStaticMarkup(<PaymentPanel {...payment} processing />)
  expect(sending).toMatch(/Paying with wallet/)
})

test('offers recovery when the cart fails to load', () => {
  const view = renderToStaticMarkup(
    <CartPage cart={null} points={0} loading={false} busy={false} loadError="Could not load your cart."
      productName={(id) => id} onQuantity={() => {}} onReload={() => {}} onRemove={() => {}} onCheckout={() => {}} />,
  )
  expect(view).toMatch(/role="alert"/)
  expect(view).toMatch(/Reload cart/)
  expect(view).not.toMatch(/Your cart is empty/)
})

test('shows a cart subtotal only when every price is known', () => {
  const props = {
    cart: { id: 'cart-1', items: [{ productId: 'a', quantity: 2 }, { productId: 'b', quantity: 1 }] },
    points: 0, loading: false, busy: false, loadError: '', productName: (id: string) => id,
    onQuantity() {}, onReload() {}, onRemove() {}, onCheckout() {},
  }
  const prices: Record<string, number | undefined> = { a: 50000, b: 100000 }

  const known = renderToStaticMarkup(<CartPage {...props} priceOf={(id) => prices[id]} />)
  expect(known).toMatch(/200,000 toman/)
  expect(known).toMatch(/<form\b[^>]*>.*id="gift-recipient".*type="submit"[^>]*>Continue to payment<\/button>.*<\/form>/)

  const unknown = renderToStaticMarkup(<CartPage {...props} priceOf={(id) => id === 'b' ? undefined : prices[id]} />)
  expect(unknown).not.toMatch(/Subtotal/)
})

test('shows a past sale deadline and disables adding the product to the cart', () => {
  const expired = renderToStaticMarkup(
    <CatalogCard id="cinema" title="Cinema Gift Card" priceInTomans={75000} inCart={0}
      saleEndsAt="2026-01-01T12:00:00Z" saleEnded busy={false} signedIn onAdd={() => {}} />,
  )
  expect(expired).toMatch(/Expired/)
  expect(expired).toMatch(/<time[^>]*datetime="2026-01-01T12:00:00Z">/i)
  expect(expired).toMatch(/<button[^>]*disabled[^>]*aria-label="Expired: Cinema Gift Card"/)
})

test('shows the original amount and expiry without the gift note or code in the card list', () => {
  const view = renderToStaticMarkup(
    <PurchasedCardTile downloadGiftCard={async () => {}} title="Coffee Gift Card" heading="h2" card={{
      productId: 'coffee-card', code: 'fixture-code', expiresAt: '2027-01-10T12:00:00Z',
      status: 'active', unitPrice: 50000, unitNumber: 1, giftNote: 'Enjoy a coffee!', giftRecipient: null, designId: 'botanical',
    }} />,
  )
  expect(view).toMatch(/50,000/)
  expect(view).toMatch(/Expires/)
  expect(view).not.toMatch(/Enjoy a coffee!|fixture-code|Reveal gift card code/)
  expect(view).toMatch(/#2c6e57/)
  expect(view).toMatch(/Preview gift card/)
})

test('prints the recipient, note and the selected gift card without storefront actions', () => {
  const view = renderToStaticMarkup(
    <PrintableGiftCard title="Coffee Gift Card" card={{
      productId: 'coffee-card', code: 'fixture-code', expiresAt: '2027-01-10T12:00:00Z',
      status: 'active', unitPrice: 50000, unitNumber: 1, giftNote: 'Enjoy a coffee!',
      giftRecipient: 'سارا', designId: 'botanical',
    }} />,
  )
  expect(view).toMatch(/Hello, <bdi>سارا/)
  expect(view).toMatch(/Enjoy a coffee!/)
  expect(view).toMatch(/50,000/)
  expect(view).toMatch(/Expires/)
  expect(view).toMatch(/fixture-code/)
  expect(view).not.toMatch(/Shop now|<button/)
})

test('offers a top-up where the wallet is short, and not where it covers the order', () => {
  const props = { paid: false, total: 50000, earnedPoints: 5, attempts: [], onPay() {}, onVerify() {}, onTopUp() {} }

  const short = renderToStaticMarkup(<PaymentPanel {...props} wallet={{ balance: 20000, demoTopUpAmount: 100000 }} />)
  expect(short).toMatch(/Short by 30,000 toman/)
  expect(short).toMatch(/Top up wallet/)

  const covered = renderToStaticMarkup(<PaymentPanel {...props} wallet={{ balance: 80000, demoTopUpAmount: 100000 }} />)
  expect(covered).not.toMatch(/Top up wallet/)
})
