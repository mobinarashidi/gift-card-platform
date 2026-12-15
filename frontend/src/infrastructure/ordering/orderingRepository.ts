import { integerFrom, listFrom, objectFrom, stringFrom } from '../http/readJson'
import { requestJson } from '../http/requestJson'
import type { OrderingRepository } from '../../application/ordering/ordering'
import type { Cart, CartItem } from '../../domain/ordering/cart'
import type { DeliveredCard, Order } from '../../application/ordering/orderDetails'

const cartPath = (id: string) => `/carts/${encodeURIComponent(id)}`
const itemPath = (id: string, product: string) => `${cartPath(id)}/items/${encodeURIComponent(product)}`

function readItem(value: unknown): CartItem {
  const data = objectFrom(value)
  return {
    productId: stringFrom(data.product_id), quantity: integerFrom(data.quantity),
  }
}

function readCart(value: unknown): Cart {
  const data = objectFrom(value)
  return { id: stringFrom(data.id), items: listFrom(data.items, readItem) }
}

function readCard(value: unknown): DeliveredCard {
  const card = objectFrom(value)
  if (card.status !== 'active' && card.status !== 'expired') {
    throw new Error('The server returned an invalid card status.')
  }
  return {
    code: stringFrom(card.code), productId: stringFrom(card.product_id),
    unitNumber: integerFrom(card.unit_number), expiresAt: stringFrom(card.expires_at),
    status: card.status, unitPrice: integerFrom(card.unit_price),
    giftNote: card.gift_note === null ? null : stringFrom(card.gift_note),
    giftRecipient: card.gift_recipient === null ? null : stringFrom(card.gift_recipient),
    designId: stringFrom(card.design_id),
  }
}

function readTotals(data: Record<string, unknown>) {
  return {
    subtotal: integerFrom(data.subtotal_amount),
    discount: integerFrom(data.discount_amount),
    total: integerFrom(data.total_amount),
    pointsToRedeem: integerFrom(data.points_to_redeem),
  }
}

function readOrderStatus(status: unknown): Order['status'] {
  if (status !== 'pending_payment' && status !== 'paid') {
    throw new Error('The server returned an invalid order status.')
  }
  return status
}

function readOrder(value: unknown): Order {
  const data = objectFrom(value)
  return {
    id: stringFrom(data.id),
    status: readOrderStatus(data.status),
    items: listFrom(data.items, (item) => {
      const row = objectFrom(item)
      return {
        ...readItem(row), unitPrice: integerFrom(row.unit_price),
        designFee: integerFrom(row.design_fee), designId: stringFrom(row.design_id),
      }
    }),
    ...readTotals(data),
    giftNote: data.gift_note === null ? null : stringFrom(data.gift_note),
    giftRecipient: data.gift_recipient === null ? null : stringFrom(data.gift_recipient),
    giftNoteFee: integerFrom(data.gift_note_fee),
    designFeeTotal: integerFrom(data.design_fee_total),
    cards: listFrom(data.cards, readCard),
  }
}

export const orderingRepository: OrderingRepository = {
  async createCart(token) {
    return readCart(await requestJson('/carts', { method: 'POST', token }))
  },
  async getCart(token, id, signal) {
    return readCart(await requestJson(cartPath(id), { token, signal }))
  },
  async setQuantity(token, id, product, quantity) {
    return readCart(await requestJson(itemPath(id, product), {
      method: 'PUT', token, body: { quantity },
    }))
  },
  async removeItem(token, id, product) {
    return readCart(await requestJson(itemPath(id, product), { method: 'DELETE', token }))
  },
  async getQuote(token, id, signal) {
    const data = objectFrom(await requestJson(`${cartPath(id)}/quote`, { token, signal }))
    return {
      ...readTotals(data), giftNoteOptionFee: integerFrom(data.gift_note_option_fee),
      maxGiftNoteLength: integerFrom(data.max_gift_note_length),
      maxGiftRecipientLength: integerFrom(data.max_gift_recipient_length),
    }
  },
  async placeOrder(token, id, { useLoyalty, giftNote, giftRecipient }) {
    return readOrder(await requestJson(`${cartPath(id)}/orders`, {
      method: 'POST', token, body: { use_loyalty: useLoyalty, gift_note: giftNote, gift_recipient: giftRecipient },
    }))
  },
  async listPurchasedCards(token, signal) {
    return listFrom(await requestJson('/cards/me', { token, signal }), (value) => {
      const row = objectFrom(value)
      return { card: readCard(row.card), orderId: stringFrom(row.order_id), title: stringFrom(row.title) }
    })
  },
  async listOrders(token, signal) {
    return listFrom(await requestJson('/orders', { token, signal }), (value) => {
      const row = objectFrom(value)
      return {
        id: stringFrom(row.id), status: readOrderStatus(row.status),
        total: integerFrom(row.total_amount), cardCount: integerFrom(row.card_count),
      }
    })
  },
  async getOrder(token, id, signal) {
    return readOrder(await requestJson(`/orders/${encodeURIComponent(id)}`, { token, signal }))
  },
}
