import { useCallback, useEffect, useRef, useState } from 'react'
import { USE_MOCKS } from '../api/config'
import { request } from '../api/http'
import { useI18n } from '../i18n'

export type NotificationKey = 'draw' | 'chat' | 'status' | 'reminder'
export type NotificationPrefs = Record<NotificationKey, boolean>

const KEY = 'santa_notifications'
const DEFAULTS: NotificationPrefs = { draw: true, chat: true, status: true, reminder: true }

function readMock(): NotificationPrefs {
  try { return { ...DEFAULTS, ...(JSON.parse(localStorage.getItem(KEY) ?? 'null') as Partial<NotificationPrefs> | null) } }
  catch { return DEFAULTS }
}

export function useNotificationPrefs() {
  const { t } = useI18n()
  const [prefs, setPrefs] = useState<NotificationPrefs>(() => USE_MOCKS ? readMock() : DEFAULTS)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(!USE_MOCKS)
  const busy = useRef(false)
  useEffect(() => {
    if (USE_MOCKS) return
    let mounted = true
    request<NotificationPrefs>('/users/me/notification-settings')
      .then((value) => { if (mounted) setPrefs(value) })
      .catch(() => { if (mounted) setError(t('notif.loadError')) })
      .finally(() => { if (mounted) setLoading(false) })
    return () => { mounted = false }
  }, [t])
  const set = useCallback((key: NotificationKey, value: boolean) => {
    if (busy.current || loading) return
    const next = { ...prefs, [key]: value }
    if (USE_MOCKS) {
      setPrefs(next)
      try { localStorage.setItem(KEY, JSON.stringify(next)) } catch { /* storage unavailable */ }
      return
    }
    busy.current = true
    setError('')
    request<NotificationPrefs>('/users/me/notification-settings', { method: 'PUT', body: next })
      .then(setPrefs)
      .catch(() => setError(t('notif.saveError')))
      .finally(() => { busy.current = false })
  }, [prefs, loading, t])
  return { prefs, set, error, loading }
}
