import { afterEach, expect, test, vi } from 'vitest'
import { visibleRoute } from '../../src/app/navigation'
import { requestJson } from '../../src/infrastructure/http/requestJson'

afterEach(() => {
  vi.unstubAllGlobals()
})

test('recognizes expired sessions on protected requests', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => Response.json({ detail: 'Invalid token' }, { status: 401 })))
  await expect(requestJson('/loyalty/me', { token: 'expired-token' })).rejects.toMatchObject({ kind: 'unauthenticated' })
})

test('shows only pages the visitor may see', async () => {
  const order = { page: 'order', orderId: 'order-1' } as const
  expect(visibleRoute({ page: 'catalog' }, false)).toEqual({ page: 'account' })
  expect(visibleRoute({ page: 'cart' }, false)).toEqual({ page: 'account' })
  expect(visibleRoute(order, false)).toEqual({ page: 'account' })
  expect(visibleRoute({ page: 'account' }, true)).toEqual({ page: 'catalog' })
  expect(visibleRoute(order, true)).toEqual(order)
})
