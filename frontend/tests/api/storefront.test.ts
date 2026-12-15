import { afterEach, expect, test, vi } from 'vitest'
import { orderingRepository } from '../../src/infrastructure/ordering/orderingRepository'
import { paymentRepository } from '../../src/infrastructure/payments/paymentRepository'

afterEach(() => {
  vi.unstubAllGlobals()
})

test('places the order with the loyalty preference and uses server totals', async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async () => Response.json({
    id: 'order-1', status: 'pending_payment', items: [],
    subtotal_amount: 50000, discount_amount: 3000, total_amount: 47000,
    points_to_redeem: 3, cards: [], gift_note: null, gift_note_fee: 0, design_fee_total: 0, gift_recipient: 'Sara',
  }))
  vi.stubGlobal('fetch', fetch)

  const order = await orderingRepository.placeOrder('test-token', 'cart-1', { useLoyalty: true, giftNote: 'Enjoy!', giftRecipient: 'Sara' })
  const [url, options] = fetch.mock.calls[0]
  expect(url).toBe('/api/carts/cart-1/orders')
  expect(options?.method).toBe('POST')
  expect(new Headers(options?.headers).get('Authorization')).toBe('Bearer test-token')
  expect(JSON.parse(String(options?.body))).toEqual({ use_loyalty: true, gift_note: 'Enjoy!', gift_recipient: 'Sara' })
  expect(order.giftRecipient).toBe('Sara')
  expect([order.subtotal, order.discount, order.total]).toEqual([50000, 3000, 47000])
})

test('checks the existing payment attempt by its ID', async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async () => Response.json({
    id: 'attempt-1', status: 'pending',
  }))
  vi.stubGlobal('fetch', fetch)

  const result = await paymentRepository.verify('test-token', 'order-1', 'attempt-1')
  const [url, options] = fetch.mock.calls[0]
  expect(url).toBe('/api/orders/order-1/payments/attempt-1/verify')
  expect(options?.method).toBe('POST')
  expect(result).toEqual({ id: 'attempt-1', status: 'pending' })
})

test('reads the maximum discount and points from the cart quote', async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async () => Response.json({
    subtotal_amount: 30000, discount_amount: 15000, total_amount: 15000, points_to_redeem: 15,
    gift_note_option_fee: 5000, max_gift_note_length: 180, max_gift_recipient_length: 80,
  }))
  vi.stubGlobal('fetch', fetch)
  const quote = await orderingRepository.getQuote('test-token', 'cart-1')
  expect(fetch.mock.calls[0][0]).toBe('/api/carts/cart-1/quote')
  expect(quote).toEqual({ subtotal: 30000, discount: 15000, total: 15000, pointsToRedeem: 15, giftNoteOptionFee: 5000, maxGiftNoteLength: 180, maxGiftRecipientLength: 80 })
})

test('loads order history as summaries without downloading each order', async () => {
  const fetch = vi.fn<typeof globalThis.fetch>(async () => Response.json([
    { id: 'order-1', status: 'paid', total_amount: 50000, card_count: 1 },
  ]))
  vi.stubGlobal('fetch', fetch)
  expect(await orderingRepository.listOrders('test-token')).toEqual([
    { id: 'order-1', status: 'paid', total: 50000, cardCount: 1 },
  ])
  expect(fetch.mock.calls.length).toBe(1)
  expect(fetch.mock.calls[0][0]).toBe('/api/orders')
})
