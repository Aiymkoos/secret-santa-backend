import { useLocation } from 'react-router-dom'

/**
 * Страница, на которую вернуть пользователя после входа (например, приглашение в группу).
 * Берём из ?next=/invite/ABC123, принимаем только внутренние пути.
 */
export function useNextPath(fallback = '/groups') {
  const { search } = useLocation()
  const raw = new URLSearchParams(search).get('next')
  // Ссылка вида t.me/бот/app?startapp=КОД ведёт сразу на приглашение в группу.
  const start = window.Telegram?.WebApp?.initDataUnsafe?.start_param
  const fromStart = start && /^[A-Za-z0-9_-]{4,40}$/.test(start) ? `/invite/${start}` : null
  const safe = raw && raw.startsWith('/') && !raw.startsWith('//') ? raw : fromStart
  const next = safe ?? fallback
  return {
    next,
    /** куда вести сразу после входа: приглашение открываем со вступлением в один шаг */
    afterAuth: next.startsWith('/invite/') ? `${next}?join=1` : next,
    /** query-строка, которую нужно сохранить при переходах между входом и регистрацией */
    search: safe ? `?next=${encodeURIComponent(safe)}` : '',
  }
}
