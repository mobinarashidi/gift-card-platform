const numberFormat = new Intl.NumberFormat('en')

export function formatNumber(value: number): string {
  return numberFormat.format(value)
}

export function formatAmount(amount: number): string {
  return `${formatNumber(amount)} toman`
}

export function formatPoints(points: number): string {
  return `${points} ${points === 1 ? 'point' : 'points'}`
}
