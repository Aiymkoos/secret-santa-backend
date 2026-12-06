import { USE_MOCKS } from './config'
import { request } from './http'
import { mockUsers } from './mock/users'
import type { UpdateProfilePayload, UserProfile } from './types'

export const usersApi = {
  telegramLinkCode(): Promise<{ code: string; expires_in: number }> {
    return request('/users/me/telegram-link-code', { method: 'POST' })
  },
  getMe(): Promise<UserProfile> {
    if (USE_MOCKS) return mockUsers.getMe()
    return request<UserProfile>('/users/me')
  },

  async updateMe(patch: UpdateProfilePayload): Promise<UserProfile> {
    if (USE_MOCKS) return mockUsers.updateMe(patch)
    const current = await request<UserProfile>('/users/me')
    return request<UserProfile>('/users/me', { method: 'PATCH', body: { name: current.name, avatar_url: current.avatar_url ?? null, language: current.language, ...patch } })
  },

  /** Эндпоинт предполагаемый: DELETE /users/me */
  deleteMe(password = ''): Promise<void> {
    if (USE_MOCKS) return mockUsers.deleteMe()
    return request<void>('/users/me', { method: 'DELETE', body: { password: password || null } })
  },
}
