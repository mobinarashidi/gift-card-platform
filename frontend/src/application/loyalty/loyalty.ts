export type ReadLoyaltyBalance = (token: string, signal?: AbortSignal) => Promise<number>

export type LoyaltyPolicy = {
  tomansPerEarnedPoint: number
  tomansPerRedeemedPoint: number
  maxDiscountPercent: number
  minPaymentAfterDiscount: number
}

export type ReadLoyaltyPolicy = (signal: AbortSignal) => Promise<LoyaltyPolicy>
