import { USE_MOCKS } from './config'
import { request } from './http'
import { mockGifts } from './mock/giftsMock'
import type { ChatMessage, ChatThread, GroupProgress, RevealPair, Wishlist } from './types'
import { adaptWishes, type ServerWish } from './wishlist'

/** Все эндпоинты предполагаемые, сверить с /docs бэкенда. */
export const giftsApi = {
  async recipientWishlist(groupId: number): Promise<Wishlist> {
    if (USE_MOCKS) return mockGifts.recipientWishlist(groupId)
    const target = await request<{ wishlist: ServerWish[]; sizes: string | null; interests: string | null }>(`/groups/${groupId}/my-target`)
    return { ...adaptWishes(target.wishlist), about: { sizes: target.sizes ?? '', interests: target.interests ?? '' } }
  },
  async chat(groupId: number, thread: ChatThread): Promise<ChatMessage[]> {
    if (USE_MOCKS) return mockGifts.chat(groupId, thread)
    const channel = thread === 'giver' ? 'target' : 'santa'
    const rows = await request<{ id: number; sender_role: string; text: string; created_at: string }[]>(`/groups/${groupId}/chat/${channel}`)
    return rows.map((m) => ({ id: m.id, text: m.text, mine: m.sender_role === (thread === 'giver' ? 'santa' : 'recipient'), sent_at: m.created_at, status: 'sent' }))
  },
  async send(groupId: number, thread: ChatThread, text: string): Promise<ChatMessage> {
    if (USE_MOCKS) return mockGifts.send(groupId, thread, text)
    const channel = thread === 'giver' ? 'target' : 'santa'
    const row = await request<{ id: number; text: string; created_at: string }>(`/groups/${groupId}/chat/${channel}`, { method: 'POST', body: { text } })
    return { id: row.id, text: row.text, sent_at: row.created_at, mine: true, status: 'sent' }
  },
  markBought(groupId: number): Promise<void> {
    if (USE_MOCKS) return mockGifts.markBought(groupId)
    return request<void>(`/groups/${groupId}/status`, { method: 'PATCH', body: { kind: 'bought', value: true } })
  },
  markReceived(groupId: number): Promise<void> {
    if (USE_MOCKS) return mockGifts.markReceived(groupId)
    return request<void>(`/groups/${groupId}/status`, { method: 'PATCH', body: { kind: 'received', value: true } })
  },
  async progress(groupId: number): Promise<GroupProgress> {
    if (USE_MOCKS) return mockGifts.progress(groupId)
    const progress = await request<{ total: number; bought: number; received: number }>(`/groups/${groupId}/progress`)
    return { total: progress.total, purchased: progress.bought, received: progress.received, members: [] }
  },
  async reveal(groupId: number): Promise<RevealPair[]> {
    if (USE_MOCKS) return mockGifts.reveal(groupId)
    const pairs = await request<{ giver: { id: number; name: string }; recipient: { name: string } }[]>(`/groups/${groupId}/reveal`)
    return pairs.map((p) => ({ id: p.giver.id, giver: p.giver.name, recipient: p.recipient.name, gift: null, thanks: null }))
  },
  async publishReveal(groupId: number): Promise<void> {
    if (USE_MOCKS) return
    await request(`/groups/${groupId}/reveal`, { method: 'POST' })
  },
  sendThanks(groupId: number, text: string): Promise<void> {
    if (USE_MOCKS) return mockGifts.sendThanks(groupId, text)
    return request<void>(`/groups/${groupId}/chat/santa`, { method: 'POST', body: { text } })
  },
}
