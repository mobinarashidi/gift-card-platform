import type { CartItem } from '../../domain/ordering/cart'

export type OrderItem = CartItem & { unitPrice: number; designFee: number; designId: string }
export type DeliveredCard = {
  code: string
  productId: string
  unitNumber: number
  expiresAt: string
  status: 'active' | 'expired'
  unitPrice: number
  giftNote: string | null
  giftRecipient: string | null
  designId: string
}

type OrderTotals = {
  subtotal: number
  discount: number
  total: number
  pointsToRedeem: number
}

export type CartQuote = OrderTotals & {
  giftNoteOptionFee: number
  maxGiftNoteLength: number
  maxGiftRecipientLength: number
}

export type PurchasedCard = { card: DeliveredCard; orderId: string; title: string }

export type Order = OrderTotals & {
  id: string
  items: OrderItem[]
  status: 'pending_payment' | 'paid'
  cards: DeliveredCard[]
  giftNote: string | null
  giftNoteFee: number
  designFeeTotal: number
  giftRecipient: string | null
}

export type OrderSummary = Pick<Order, 'id' | 'status' | 'total'> & { cardCount: number }
