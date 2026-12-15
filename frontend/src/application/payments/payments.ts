import type { PaymentAttempt } from '../../domain/payments/paymentAttempt'

export interface PaymentRepository {
  list(token: string, orderId: string, signal?: AbortSignal): Promise<PaymentAttempt[]>
  payWithWallet(token: string, orderId: string): Promise<PaymentAttempt>
  verify(token: string, orderId: string, attemptId: string): Promise<PaymentAttempt>
}
