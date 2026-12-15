import type { Cart } from '../../domain/ordering/cart'
import type { CartQuote, Order, OrderSummary, PurchasedCard } from './orderDetails'

export type CheckoutOptions = { useLoyalty: boolean; giftNote: string | null; giftRecipient: string | null }

export interface OrderingRepository {
  createCart(token: string): Promise<Cart>
  getCart(token: string, cartId: string, signal?: AbortSignal): Promise<Cart>
  setQuantity(token: string, cartId: string, productId: string, quantity: number): Promise<Cart>
  removeItem(token: string, cartId: string, productId: string): Promise<Cart>
  getQuote(token: string, cartId: string, signal?: AbortSignal): Promise<CartQuote>
  placeOrder(token: string, cartId: string, options: CheckoutOptions): Promise<Order>
  listPurchasedCards(token: string, signal?: AbortSignal): Promise<PurchasedCard[]>
  listOrders(token: string, signal?: AbortSignal): Promise<OrderSummary[]>
  getOrder(token: string, orderId: string, signal?: AbortSignal): Promise<Order>
}
