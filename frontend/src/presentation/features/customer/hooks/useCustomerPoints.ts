import { useCallback, useEffect, useRef, useState } from 'react'
import type { RefObject } from 'react'
import type { ReadLoyaltyBalance } from '../../../../application/loyalty/loyalty'
import type { Session } from '../../../../domain/identity/session'

export function useCustomerPoints(
  session: Session | null,
  currentSession: RefObject<Session | null>,
  readBalance: ReadLoyaltyBalance,
  handleError: (failure: unknown, owner: Session, fallback: string) => void,
) {
  const [balance, setBalance] = useState<{ owner: Session; points: number | null } | null>(null)
  const balanceRequest = useRef<AbortController | null>(null)

  const refreshPoints = useCallback(() => {
    if (!session || currentSession.current !== session) return
    balanceRequest.current?.abort()
    const controller = new AbortController()
    balanceRequest.current = controller
    readBalance(session.token, controller.signal).then((points) => {
      if (!controller.signal.aborted && currentSession.current === session) setBalance({ owner: session, points })
    }).catch((failure: unknown) => {
      if (!controller.signal.aborted && currentSession.current === session) {
        setBalance({ owner: session, points: null })
        handleError(failure, session, 'Could not load your points.')
      }
    })
  }, [session, currentSession, readBalance, handleError])

  useEffect(() => {
    refreshPoints()
    return () => balanceRequest.current?.abort()
  }, [refreshPoints])

  return { points: balance && balance.owner === session ? balance.points : null, refreshPoints }
}
