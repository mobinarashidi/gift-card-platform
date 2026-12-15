import { integerFrom, objectFrom } from '../http/readJson'
import { requestJson } from '../http/requestJson'
import type { ReadLoyaltyBalance, ReadLoyaltyPolicy } from '../../application/loyalty/loyalty'

export const readLoyaltyBalance: ReadLoyaltyBalance = async (token, signal) => {
  const result = objectFrom(await requestJson('/loyalty/me', { token, signal }))
  return integerFrom(result.available_points)
}

export const readLoyaltyPolicy: ReadLoyaltyPolicy = async (signal) => {
  const data = objectFrom(await requestJson('/loyalty/policy', { signal }))
  return {
    tomansPerEarnedPoint: integerFrom(data.tomans_per_earned_point),
    tomansPerRedeemedPoint: integerFrom(data.tomans_per_redeemed_point),
    maxDiscountPercent: integerFrom(data.max_discount_percent),
    minPaymentAfterDiscount: integerFrom(data.min_payment_after_discount),
  }
}
