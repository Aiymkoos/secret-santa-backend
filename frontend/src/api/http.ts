import { API_BASE } from './config'
import { getToken, saveToken } from '../auth/tokenStorage'

export class ApiError extends Error {
  status: number
  detail: string

  constructor(status: number, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

function currentLanguage() {
  try {
    const saved = localStorage.getItem('santa_lang')
    if (saved === 'kk' || saved === 'en' || saved === 'ru') return saved
  } catch {
    /* storage unavailable */
  }
  return 'ru'
}

/** Сетевая ошибка (нет ответа от сервера) — отличаем от ответов с кодами 4xx/5xx. */
export class NetworkError extends Error {
  constructor() {
    super('network')
    this.name = 'NetworkError'
  }
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  /** По умолчанию подставляем Bearer-токен, если он есть. false — запрос без авторизации. */
  auth?: boolean
}

function extractDetail(payload: unknown, fallback: string): string {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const { detail } = payload as { detail: unknown }
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string }
      if (first?.msg) return first.msg
    }
  }
  return fallback
}

/** Внутри Telegram Mini App пробуем войти заново по подписанным данным Telegram. */
let miniAppLogin: Promise<boolean> | null = null
function miniAppRelogin(): Promise<boolean> {
  const initData = window.Telegram?.WebApp?.initData
  if (!initData) return Promise.resolve(false)
  if (!miniAppLogin) {
    miniAppLogin = fetch(`${API_BASE}/auth/telegram-miniapp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      body: JSON.stringify({ init_data: initData }),
    })
      .then(async (r) => {
        if (!r.ok) return false
        const data = (await r.json()) as { access_token?: string }
        if (!data.access_token) return false
        saveToken(data.access_token)
        return true
      })
      .catch(() => false)
      .finally(() => {
        setTimeout(() => {
          miniAppLogin = null
        }, 0)
      })
  }
  return miniAppLogin
}

export async function request<T>(path: string, options: RequestOptions = {}, retried = false): Promise<T> {
  const { method = 'GET', body, auth = true } = options
  if (auth && !retried && !getToken()) await miniAppRelogin()
  const headers: Record<string, string> = { Accept: 'application/json', 'Accept-Language': currentLanguage() }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (auth) {
    const token = getToken()
    if (token) headers.Authorization = `Bearer ${token}`
  }

  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new NetworkError()
  }

  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = null
    }
  }

  if (response.status === 401 && auth && !retried && window.Telegram?.WebApp?.initData) {
    saveToken(null)
    if (await miniAppRelogin()) return request<T>(path, options, true)
  }

  if (!response.ok) {
    throw new ApiError(response.status, extractDetail(payload, response.statusText))
  }
  return payload as T
}
