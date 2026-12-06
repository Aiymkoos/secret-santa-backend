import { ApiError, NetworkError } from '../api/http'
import type { MessageKey } from '../i18n/ru'

export const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/

/** Превращает неожиданную ошибку запроса в ключ общего сообщения. */
export function generalErrorKey(error: unknown): MessageKey {
  return error instanceof NetworkError ? 'common.networkError' : 'common.unknownError'
}

export { ApiError, NetworkError }
