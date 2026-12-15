export function objectFrom(value: unknown): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    throw new Error('The server returned an invalid object.')
  }
  return value as Record<string, unknown>
}

export function stringFrom(value: unknown): string {
  if (typeof value !== 'string') throw new Error('The server returned invalid text.')
  return value
}

export function integerFrom(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value)) {
    throw new Error('The server returned an invalid number.')
  }
  return value
}

export function listFrom<T>(value: unknown, read: (item: unknown) => T): T[] {
  if (!Array.isArray(value)) throw new Error('The server returned an invalid list.')
  return value.map(read)
}
