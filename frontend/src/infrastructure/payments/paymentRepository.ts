import { listFrom, objectFrom, stringFrom } from '../http/readJson'
import { requestJson } from '../http/requestJson'
import type { PaymentRepository } from '../../application/payments/payments'
import type { PaymentAttempt } from '../../domain/payments/paymentAttempt'

const paymentPath = (orderId: string) => `/orders/${encodeURIComponent(orderId)}/payments`

function readAttempt(value: unknown): PaymentAttempt {
  const { id, status } = objectFrom(value)
  if (status !== 'pending' && status !== 'failed' && status !== 'succeeded') {
    throw new Error('The server returned an invalid payment status.')
  }
  return { id: stringFrom(id), status }
}

export const paymentRepository: PaymentRepository = {
  async list(token, orderId, signal) {
    return listFrom(await requestJson(paymentPath(orderId), { token, signal }), readAttempt)
  },
  async payWithWallet(token, orderId) {
    return readAttempt(await requestJson(paymentPath(orderId) + '/wallet', { method: 'POST', token }))
  },
  async verify(token, orderId, attemptId) {
    return readAttempt(await requestJson(
      `${paymentPath(orderId)}/${encodeURIComponent(attemptId)}/verify`, { method: 'POST', token },
    ))
  },
}
