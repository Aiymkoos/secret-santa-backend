import { ApiError } from '../http'
import type { InvitePreview, JoinedGroup } from '../types'
import { delay } from './delay'

export const mockGroups = {
  /** Любой код, кроме «bad» и слишком коротких, — рабочий. Код «bad» нужен, чтобы увидеть экран «Ссылка недействительна». */
  async invitePreview(code: string): Promise<InvitePreview> {
    await delay()
    if (code.length < 4 || code.toLowerCase() === 'bad') throw new ApiError(404, 'Invite not found')
    const year = new Date().getFullYear()
    return {
      name: 'Офис 2026',
      organizer_name: 'Айгерим',
      members_count: 8,
      gift_date: `${year}-12-25`,
      budget: 5000,
      currency: 'KZT',
    }
  },

  async join(): Promise<JoinedGroup> {
    await delay()
    return { id: 1 }
  },
}
