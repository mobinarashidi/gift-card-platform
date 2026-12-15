import { useCallback, useEffect, useRef, useState } from 'react'
import { RequestError } from '../../../../application/requestError'
import type { WalletBalance, WalletRepository } from '../../../../application/wallet/wallet'

export function useWallet(wallet: WalletRepository, token: string | null, onSessionExpired: () => void) {
  const [snapshot, setSnapshot] = useState<{ token: string; balance: WalletBalance | null; error: string }>()
  const activeToken = useRef(token)
  const request = useRef<AbortController | null>(null)

  const refresh = useCallback(async () => {
    if (!token || activeToken.current !== token) return
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    try {
      const balance = await wallet.getBalance(token, controller.signal)
      if (!controller.signal.aborted) setSnapshot({ token, balance, error: '' })
    } catch (failure) {
      if (controller.signal.aborted) return
      if (failure instanceof RequestError && failure.kind === 'unauthenticated') onSessionExpired()
      else setSnapshot({ token, balance: null, error: 'Could not load your wallet.' })
    }
  }, [wallet, token, onSessionExpired])

  useEffect(() => {
    activeToken.current = token
    void refresh()
    return () => {
      activeToken.current = null
      request.current?.abort()
    }
  }, [refresh, token])

  return {
    balance: snapshot?.token === token ? snapshot.balance : null,
    error: snapshot?.token === token ? snapshot.error : '',
    refresh,
  }
}
