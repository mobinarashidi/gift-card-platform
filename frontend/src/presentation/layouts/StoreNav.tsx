import { formatPoints } from '../formatters/formatAmount'
import { WalletBadge } from '../features/wallet/WalletBadge'

type Props = {
  activePage: 'catalog' | 'cart' | 'cards' | 'orders' | 'account' | 'order'
  signedIn: boolean
  cartCount: number
  points: number | null
  walletBalance: number | null
  walletError: string
  onTopUp: () => void
  onReloadWallet: () => void
  onSignOut: () => void
}

const navLink = 'inline-flex min-h-9 items-center rounded-md px-2 text-sm whitespace-nowrap text-muted hover:bg-paper hover:text-ink aria-[current=page]:bg-brand/10 aria-[current=page]:text-brand aria-[current=page]:no-underline data-[section-active=true]:bg-brand/10 data-[section-active=true]:text-brand'
const iconButton = 'inline-flex h-9 w-8 min-[360px]:w-9 shrink-0 items-center justify-center rounded-lg border border-line bg-white text-muted hover:bg-paper hover:text-brand'

export function StoreNav({
  activePage, signedIn, cartCount, points, walletBalance, walletError, onTopUp, onReloadWallet, onSignOut,
}: Props) {
  const current = (isCurrent: boolean) => (isCurrent ? 'page' : undefined)

  return (
    <nav aria-label="Store navigation"
      className="mx-auto grid w-full max-w-6xl grid-cols-[auto_minmax(0,1fr)] items-center gap-x-2 px-3 py-2.5 min-[360px]:gap-x-3 min-[360px]:px-4 sm:px-6 lg:px-8 min-[880px]:grid-cols-[auto_minmax(0,1fr)_auto] min-[880px]:gap-x-5 min-[880px]:py-3">
      <a href="#/" aria-label="Gift Card Platform"
        className="inline-flex items-center gap-1.5 rounded-md text-sm font-extrabold min-[360px]:gap-2 tracking-tight whitespace-nowrap text-ink sm:text-base">
        <svg aria-hidden viewBox="0 0 28 20" className="h-4 w-5 shrink-0 text-brand min-[360px]:w-6">
          <path fill="currentColor" d="M3 0h22a3 3 0 0 1 3 3v4.2a2.8 2.8 0 0 0 0 5.6V17a3 3 0 0 1-3 3H3a3 3 0 0 1-3-3v-4.2a2.8 2.8 0 0 0 0-5.6V3a3 3 0 0 1 3-3Z" />
        </svg>
        <span>Gift Card<span className="hidden sm:inline"> Platform</span></span>
      </a>

      {signedIn && (
        <>
          <div className="col-span-2 row-start-2 mt-2.5 flex flex-wrap items-center gap-1 border-t border-line pt-2 min-[880px]:col-span-1 min-[880px]:col-start-2 min-[880px]:row-start-1 min-[880px]:mt-0 min-[880px]:justify-center min-[880px]:border-0 min-[880px]:pt-0">
            <a href="#/" className={navLink} aria-current={current(activePage === 'catalog')}>Catalog</a>
            <a href="#/cards" className={navLink} aria-current={current(activePage === 'cards')}>My cards</a>
            <a href="#/orders" className={navLink} aria-current={current(activePage === 'orders')}
              data-section-active={activePage === 'order' ? true : undefined}>My orders</a>
            {points !== null && (
              <span className="ml-auto shrink-0 rounded-full bg-paper px-2.5 py-1 text-xs font-semibold text-muted max-[359px]:px-1.5 min-[880px]:ml-1"
                aria-label={formatPoints(points) + ' available'}>
                {formatPoints(points)}
              </span>
            )}
          </div>

          <div className="col-start-2 row-start-1 flex min-w-0 flex-wrap items-center justify-end gap-1 min-[360px]:gap-1.5 sm:gap-2 min-[880px]:col-start-3">
            <WalletBadge walletBalance={walletBalance} walletError={walletError}
              onTopUp={onTopUp} onReloadWallet={onReloadWallet} />

            <a href="#/cart" aria-current={current(activePage === 'cart')}
              aria-label={`Shopping cart, ${cartCount} ${cartCount === 1 ? 'item' : 'items'}`} title="Shopping cart"
              className={iconButton + ' relative aria-[current=page]:border-brand/25 aria-[current=page]:bg-brand/10 aria-[current=page]:text-brand aria-[current=page]:no-underline'}>
              <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4.5">
                <path d="M2 4h3l2.5 11h11l2-7H6" />
                <circle cx="9" cy="19" r="1" /><circle cx="18" cy="19" r="1" />
              </svg>
              {cartCount > 0 && (
                <span aria-hidden className="absolute -top-1.5 -right-1 min-w-4 rounded-full bg-brand px-1 text-center text-[10px] leading-4 font-bold text-white">
                  {cartCount}
                </span>
              )}
            </a>

            <button type="button" className={iconButton} aria-label="Sign out" title="Sign out" onClick={onSignOut}>
              <svg aria-hidden viewBox="0 0 24 24" fill="none" stroke="currentColor"
                strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" className="size-4.5">
                <path d="M10 5H5v14h5m5-11 4 4-4 4m4-4H9" />
              </svg>
            </button>
          </div>
        </>
      )}
    </nav>
  )
}
