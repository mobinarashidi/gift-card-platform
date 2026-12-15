type Step = 'cart' | 'payment' | 'complete'

const steps: { id: Step; label: string }[] = [
  { id: 'cart', label: 'Cart' },
  { id: 'payment', label: 'Payment' },
  { id: 'complete', label: 'Gift cards' },
]

export function CheckoutSteps({ current }: { current: Step }) {
  const currentIndex = steps.findIndex(({ id }) => id === current)

  return (
    <ol aria-label="Checkout progress" className="flex items-center gap-2 text-sm">
      {steps.map(({ id, label }, index) => {
        const done = index < currentIndex || current === 'complete'
        const active = index === currentIndex && current !== 'complete'
        return (
          <li key={id} aria-current={active ? 'step' : undefined} className="flex items-center gap-2">
            {index > 0 && <span aria-hidden className={'h-px w-5 sm:w-8 ' + (done || active ? 'bg-brand' : 'bg-line')} />}
            <span aria-hidden className={'flex size-6 items-center justify-center rounded-full text-xs font-bold ' + (
              done ? 'bg-brand text-white' : active ? 'border-2 border-brand text-brand' : 'border border-line text-muted')}>
              {done ? (
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3"
                  strokeLinecap="round" strokeLinejoin="round" className="size-3.5"><path d="m5 12 5 5 9-10" /></svg>
              ) : index + 1}
            </span>
            <span className={active ? 'font-semibold text-ink' : done ? 'text-ink' : 'text-muted'}>
              {label}{done && <span className="sr-only"> (completed)</span>}
            </span>
          </li>
        )
      })}
    </ol>
  )
}
