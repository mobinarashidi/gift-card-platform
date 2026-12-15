import type { ReactNode } from 'react'

type AppLayoutProps = {
  children: ReactNode
  navigation: ReactNode
}

export function AppLayout({ children, navigation }: AppLayoutProps) {
  return (
    <>
      <a href="#main-content" onClick={(event) => {
        event.preventDefault()
        document.getElementById('main-content')?.focus()
      }} className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-10 secondary-button">
        Skip to content
      </a>
      <header className="border-b border-line bg-white">
        {navigation}
      </header>
      <main id="main-content" tabIndex={-1} className="mx-auto max-w-6xl px-3 py-6 focus:outline-none min-[360px]:px-4 sm:px-6 sm:py-10 lg:px-8">
        {children}
      </main>
    </>
  )
}
