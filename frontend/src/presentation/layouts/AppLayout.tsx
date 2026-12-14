import type { ReactNode } from 'react'

type AppLayoutProps = {
  children: ReactNode
}

export function AppLayout({ children }: AppLayoutProps) {
  return (
    <>
      <header className="border-b border-line">
        <div className="mx-auto max-w-5xl px-6 py-5 sm:px-10">
          <span className="font-semibold tracking-tight text-pine">
            Gift Card Platform
          </span>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-10 sm:px-10 sm:py-16">
        {children}
      </main>
    </>
  )
}
