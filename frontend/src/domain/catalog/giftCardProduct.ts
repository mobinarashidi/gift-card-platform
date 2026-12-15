export interface GiftCardProduct {
  readonly id: string
  readonly title: string
  readonly priceInTomans: number
  readonly saleEndsAt: string
  readonly saleEnded: boolean
}
