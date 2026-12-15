import type { WalletBalance, WalletRepository } from '../../application/wallet/wallet'
import { integerFrom, objectFrom } from '../http/readJson'
import { requestJson } from '../http/requestJson'

function readWallet(value: unknown): WalletBalance {
  const data = objectFrom(value)
  return {
    balance: integerFrom(data.balance),
    demoTopUpAmount: integerFrom(data.demo_top_up_amount),
  }
}

export const walletRepository: WalletRepository = {
  async getBalance(token, signal) {
    return readWallet(await requestJson('/wallet', { token, signal }))
  },
  async topUpDemo(token, requestId) {
    return readWallet(await requestJson('/wallet/demo-top-ups/' + encodeURIComponent(requestId), {
      token, method: 'PUT',
    }))
  },
}
