export type PaymentAttempt = {
  id: string
  status: 'pending' | 'succeeded' | 'failed'
}
