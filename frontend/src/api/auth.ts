import { USE_MOCKS } from './config'
import { request } from './http'
import { mockAuth } from './mock/auth'
import type { LoginPayload, RegisterPayload, TokenResponse } from './types'

export const authApi = {
  register(payload: RegisterPayload): Promise<TokenResponse> {
    if (USE_MOCKS) return mockAuth.register(payload)
    return request<TokenResponse>('/auth/register', { method: 'POST', body: payload, auth: false })
  },

  login(payload: LoginPayload): Promise<TokenResponse> {
    if (USE_MOCKS) return mockAuth.login(payload)
    return request<TokenResponse>('/auth/login', { method: 'POST', body: payload, auth: false })
  },

  /**
   * Запрос ссылки для сброса пароля. ВНИМАНИЕ: в памятке такого эндпоинта нет — путь предположительный,
   * уточнить у бэкенда. Если его нет, сервер вернёт 404 и экран покажет сообщение.
   */
  requestPasswordReset(email: string): Promise<void> {
    if (USE_MOCKS) return mockAuth.requestPasswordReset()
    return request<void>('/auth/forgot-password', { method: 'POST', body: { email }, auth: false })
  },

  /** Вход из Telegram Mini App: initData отправляем строкой без изменений. */
  telegramMiniApp(initData: string): Promise<TokenResponse> {
    if (USE_MOCKS) return mockAuth.telegramMiniApp()
    return request<TokenResponse>('/auth/telegram-miniapp', {
      method: 'POST',
      body: { init_data: initData },
      auth: false,
    })
  },
}
