import type { Credentials, Session } from '../../domain/identity/session'

export interface IdentityRepository {
  register(credentials: Credentials): Promise<void>
  login(credentials: Credentials): Promise<Session>
}

export function createAuthenticate(identity: IdentityRepository) {
  return async (mode: 'login' | 'register', credentials: Credentials): Promise<Session> => {
    if (mode === 'register') await identity.register(credentials)
    return identity.login(credentials)
  }
}

export type Authenticate = ReturnType<typeof createAuthenticate>
