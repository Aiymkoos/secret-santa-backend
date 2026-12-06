// Адрес API берётся только из окружения (см. .env.example), в коде его нет.
const rawBase = (import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '')

/** Базовый префикс всех запросов: `<VITE_API_URL>/api`. Если VITE_API_URL пуст — `/api` на том же домене. */
export const API_BASE = `${rawBase}/api`

/** true = вместо сети работают локальные моки (src/api/mock). */
export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true'
