import { useState } from 'react'
import type { FormEvent } from 'react'
import type { Credentials } from '../../../domain/identity/session'
import { GiftCardFace } from '../../components/GiftCardFace'

type Mode = 'login' | 'register'

type Props = {
  onAuthenticate: (mode: Mode, credentials: Credentials) => Promise<void>
}

const modes: { mode: Mode; label: string }[] = [
  { mode: 'login', label: 'Sign in' },
  { mode: 'register', label: 'Create account' },
]

export function AuthForm({ onAuthenticate }: Props) {
  const [mode, setMode] = useState<Mode>('login')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const isRegister = mode === 'register'

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy) return

    const data = new FormData(event.currentTarget)
    setError('')
    setBusy(true)
    try {
      await onAuthenticate(mode, {
        username: String(data.get('username') ?? ''),
        password: String(data.get('password') ?? ''),
      })
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-in failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="grid items-center gap-8 md:grid-cols-[minmax(0,1fr)_minmax(0,25rem)] md:gap-16 md:py-10">
      <div>
        <h1 className="page-title max-w-md">Buy gift cards and pay from your wallet</h1>
        <p className="mt-3 max-w-md text-muted">Earn points on every order and use them as a discount on your next one.</p>
        <div aria-hidden className="relative mt-10 hidden h-72 md:block">
          <div className="absolute top-0 left-0 w-[58%] -rotate-6">
            <GiftCardFace productId="thank-you" designId="botanical" title="Thank you" heading="h2" stub={null} />
          </div>
          <div className="absolute right-[8%] bottom-0 w-[58%] rotate-3 rounded-2xl shadow-xl shadow-ink/20">
            <GiftCardFace productId="birthday" designId="celebration" title="Happy birthday" heading="h2" stub={null} />
          </div>
        </div>
      </div>
      <div className="surface space-y-5">
        <div role="group" aria-label="Account action" className="grid grid-cols-2 gap-1 rounded-lg bg-paper p-1">
          {modes.map((option) => (
            <button
              key={option.mode}
              type="button"
              aria-pressed={mode === option.mode}
              disabled={busy}
              className={'min-h-10 rounded-md text-sm font-semibold ' + (mode === option.mode
                ? 'bg-white text-ink shadow-sm'
                : 'text-muted hover:text-ink')}
              onClick={() => {
                setError('')
                setMode(option.mode)
              }}
            >
              {option.label}
            </button>
          ))}
        </div>
        <form className="space-y-4" onSubmit={submit} aria-label={isRegister ? 'Create account' : 'Sign in'}>
          {error && <p role="alert" className="error-message">{error}</p>}
          <div className="space-y-1.5">
            <label htmlFor="username" className="text-sm font-medium">Username</label>
            <input id="username" className="field" name="username" autoComplete="username" required />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="password" className="text-sm font-medium">Password</label>
            <input
              id="password"
              className="field"
              name="password"
              type="password"
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              minLength={isRegister ? 15 : undefined}
              aria-describedby={isRegister ? 'password-hint' : undefined}
              required
            />
            {isRegister && <p id="password-hint" className="text-xs text-muted">At least 15 characters.</p>}
          </div>
          <button className="primary-button w-full" disabled={busy}>
            {busy ? 'Please wait…' : isRegister ? 'Create account' : 'Sign in'}
          </button>
        </form>
      </div>
    </section>
  )
}
