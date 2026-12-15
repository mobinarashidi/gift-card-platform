import type { Session } from '../../domain/identity/session'

const sessionKey = 'gift-card:session'

export function readSession(): Session | null {
  const raw = sessionStorage.getItem(sessionKey)
  if (!raw) return null

  try {
    const { username, token } = JSON.parse(raw)
    if (typeof username === 'string' && typeof token === 'string') return { username, token }
  } catch {
    sessionStorage.removeItem(sessionKey)
  }
  return null
}

export function saveSession(session: Session | null) {
  if (session) sessionStorage.setItem(sessionKey, JSON.stringify(session))
  else sessionStorage.removeItem(sessionKey)
}

export function cartStorage(username: string) {
  const key = 'gift-card:' + username + ':cart'
  return {
    read: () => sessionStorage.getItem(key),
    save(id: string) { sessionStorage.setItem(key, id) },
    clear() { sessionStorage.removeItem(key) },
  }
}
