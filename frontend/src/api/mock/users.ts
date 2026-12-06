import type { UpdateProfilePayload, UserProfile } from '../types'
import { delay } from './delay'

const KEY = 'santa_mock_profile'

function read(): UserProfile {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? 'null') ?? { name: '' }
  } catch {
    return { name: '' }
  }
}

function write(profile: UserProfile) {
  try {
    localStorage.setItem(KEY, JSON.stringify(profile))
  } catch {
    /* ignore */
  }
}

export const mockUsers = {
  /** Вызывается при мок-регистрации, чтобы экран профиля показал введённое имя. */
  seed(profile: UserProfile) {
    write(profile)
  },

  async getMe(): Promise<UserProfile> {
    await delay(150)
    return read()
  },

  async updateMe(patch: UpdateProfilePayload): Promise<UserProfile> {
    await delay()
    const next = { ...read(), ...patch }
    write(next)
    return next
  },

  async deleteMe(): Promise<void> {
    await delay()
    try {
      Object.keys(localStorage)
        .filter((k) => k.startsWith('santa_mock_'))
        .forEach((k) => localStorage.removeItem(k))
    } catch {
      /* ignore */
    }
  },
}
