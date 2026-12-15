type RequestErrorKind = 'unauthenticated' | 'not_found' | 'request_failed'

export class RequestError extends Error {
  constructor(
    readonly kind: RequestErrorKind,
    message: string,
  ) {
    super(message)
    this.name = 'RequestError'
  }
}
