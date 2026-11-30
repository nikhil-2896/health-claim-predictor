/** ₹ with Indian digit grouping; negatives get a proper minus sign. */
export function formatMoney(value: number): string {
  const sign = value < 0 ? '−' : ''
  return `${sign}₹${Math.abs(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`
}