import { objectFrom, stringFrom } from '../http/readJson'
import { requestJson } from '../http/requestJson'
import type { IdentityRepository } from '../../application/identity/authenticate'

export const identityRepository: IdentityRepository = {
  async register(credentials) {
    await requestJson('/auth/register', { method: 'POST', body: credentials })
  },

  async login(credentials) {
    const response = objectFrom(await requestJson('/auth/login', {
      method: 'POST', body: credentials,
    }))
    return {
      username: credentials.username.trim().toLowerCase(),
      token: stringFrom(response.access_token),
    }
  },
}
