import { ApiError } from '../http'
import type { LoginPayload, RegisterPayload, TokenResponse } from '../types'
import { delay } from './delay'
import { mockUsers } from './users'

// Фейковая «база» пользователей в localStorage: регистрация → вход работают без бэкенда.
const KEY = 'santa_mock_users'

interface MockUser {
  name: string
  email: string
  password: string
}

function readUsers(): MockUser[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? '[]') as MockUser[]
  } catch {
    return []
  }
}

function writeUsers(users: MockUser[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(users))
  } catch {
    /* хранилище недоступно */
  }
}

function fakeToken(email: string): TokenResponse {
  return { access_token: `mock.${btoa(email)}.${Date.now()}`, token_type: 'bearer' }
}

export const mockAuth = {
  async register(payload: RegisterPayload): Promise<TokenResponse> {
    await delay()
    const users = readUsers()
    const email = payload.email.trim().toLowerCase()
    if (users.some((u) => u.email === email)) throw new ApiError(409, 'Email already registered')
    writeUsers([...users, { name: payload.name, email, password: payload.password }])
    mockUsers.seed({ name: payload.name, email })
    return fakeToken(email)
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    await delay()
    const email = payload.email.trim().toLowerCase()
    const user = readUsers().find((u) => u.email === email)
    if (!user || user.password !== payload.password) throw new ApiError(401, 'Invalid credentials')
    return fakeToken(email)
  },

  async requestPasswordReset(): Promise<void> {
    await delay()
  },

  async telegramMiniApp(): Promise<TokenResponse> {
    await delay()
    return fakeToken('telegram')
  },
}
