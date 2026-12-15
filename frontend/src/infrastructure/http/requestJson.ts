import { RequestError } from '../../application/requestError'

type RequestOptions = {
  method?: string
  token?: string
  signal?: AbortSignal
  body?: Record<string, unknown>
}

export async function requestJson(
  path: string, { method, token, signal, body }: RequestOptions = {},
): Promise<unknown> {
  const headers = new Headers()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (body) headers.set('Content-Type', 'application/json')

  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method, headers, signal, body: JSON.stringify(body),
    })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new RequestError('request_failed', 'Could not reach the server. Try again.')
  }

  if (!response.ok) {
    if (response.status === 401 && token) {
      throw new RequestError('unauthenticated', 'Your session expired. Sign in again.')
    }
    const error: unknown = await response.json().catch(() => null)
    const detail = typeof error === 'object' && error !== null && 'detail' in error
      ? error.detail
      : null
    const kind = response.status === 404 ? 'not_found' : 'request_failed'
    throw new RequestError(
      kind, typeof detail === 'string' ? detail : `Request failed (${response.status}).`,
    )
  }

  return response.json()
}
