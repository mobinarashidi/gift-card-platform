import { formatNumber } from '../formatters/formatAmount'
import { formatDate } from '../formatters/formatDate'

export function CardValue({ amount }: { amount: number }) {
  return (
    <>
      <span className="text-[5.8cqw] leading-none font-extrabold whitespace-nowrap tabular-nums">
        {formatNumber(amount)}
      </span>
      <span className="text-[3.4cqw] font-medium">toman</span>
    </>
  )
}

export function CardExpiry({ date, expired }: { date: string; expired: boolean }) {
  return (
    <p className="text-[3.5cqw] leading-tight font-medium">
      {expired ? 'Expired ' : 'Expires '}<time dateTime={date}>{formatDate(date)}</time>
    </p>
  )
}
