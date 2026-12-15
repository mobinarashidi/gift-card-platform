import type { ReactNode } from 'react'

const colors = [
  'bg-face-cobalt text-white',
  'bg-face-plum text-white',
  'bg-face-pine text-white',
  'bg-face-marigold text-ink',
  'bg-face-rose text-white',
  'bg-face-sky text-ink',
]

const designColors: Record<string, string> = {
  celebration: 'bg-[linear-gradient(135deg,#68214f,#371348_52%,#25132f)] text-white',
  botanical: 'bg-[linear-gradient(135deg,#2c6e57,#164b3d_56%,#102d27)] text-white',
}

export function cardColors(productId: string, designId = 'standard'): string {
  if (designColors[designId]) return designColors[designId]
  let hash = 0
  for (const char of productId) hash = (hash * 31 + char.charCodeAt(0)) >>> 0
  return colors[hash % colors.length]
}

type Props = {
  productId: string
  title: string
  heading: 'h2' | 'h3'
  stub: ReactNode
  detail?: ReactNode
  className?: string
  designId?: string
}

export function GiftCardFace({
  productId, title, heading: Heading, stub, detail, designId, className = '',
}: Props) {
  return (
    <div className={`@container relative isolate aspect-[1.586] overflow-hidden rounded-2xl ${cardColors(productId, designId)} ${className}`}>
      <div aria-hidden className="absolute inset-0 -z-10 bg-[radial-gradient(ellipse_at_80%_18%,#ffffff24,transparent_55%),linear-gradient(145deg,transparent_50%,#00000022)]" />
      {designId === 'celebration' ? (
        <div aria-hidden className="absolute inset-y-0 right-0 -z-10 w-2/3 opacity-55 [background-image:radial-gradient(circle,#f9c97a_1px,transparent_2px),radial-gradient(circle,#f7bee9_1px,transparent_2px)] [background-position:0_0,9px_14px] [background-size:27px_31px,36px_39px] [mask-image:linear-gradient(to_left,#000,transparent)]" />
      ) : designId === 'botanical' ? (
        <div aria-hidden className="absolute -right-[15%] -bottom-[45%] -z-10 size-[90cqw] -rotate-18 rounded-full opacity-55 [background-image:repeating-radial-gradient(ellipse_at_55%_80%,transparent_0%,transparent_9%,#a7d6a440_9.4%,transparent_10%,transparent_12%)]" />
      ) : (
        <>
          <div aria-hidden className="absolute -right-[20%] -bottom-[55%] -z-10 size-[90cqw] rounded-full border border-current opacity-20" />
          <div aria-hidden className="absolute -right-[30%] -bottom-[42%] -z-10 size-[90cqw] rounded-full border border-current opacity-15" />
        </>
      )}
      <div className="flex h-full flex-col justify-between p-[6cqw]">
        <div className="flex items-start justify-between gap-2">
          <span className="mt-1 text-[3cqw] leading-tight font-bold tracking-[0.14em] uppercase opacity-90">Gift Card Platform</span>
          <div className="flex shrink-0 items-baseline gap-1">{stub}</div>
        </div>
        <div className="space-y-[2cqw]">
          <Heading className="max-w-[85%] font-serif text-[8.8cqw] leading-[1.03] font-semibold tracking-tight text-balance">{title}</Heading>
          {detail}
        </div>
      </div>
    </div>
  )
}
