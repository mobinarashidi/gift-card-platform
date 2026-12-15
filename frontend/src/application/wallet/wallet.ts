export type WalletBalance = {
  balance: number
  demoTopUpAmount: number
}

export interface WalletRepository {
  getBalance(token: string, signal?: AbortSignal): Promise<WalletBalance>
  topUpDemo(token: string, requestId: string): Promise<WalletBalance>
}
