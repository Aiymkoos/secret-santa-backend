import { ApiError } from '../http'
import type { ChatMessage, ChatThread, GroupProgress, RevealPair, Wishlist } from '../types'
import { delay } from './delay'
import { persisted } from './persist'
import { store } from './store'

const at = (hhmm: string) => `2026-12-06T${hhmm}:00`

const seedChat = (): Record<string, ChatMessage[]> => ({
  '2:giver': [
    { id: 1, mine: true, text: 'Привет! Что любишь из сладкого?', sent_at: at('14:32'), status: 'read' },
    { id: 2, mine: false, text: 'Привет! Шоколад 🙂', sent_at: at('14:33'), status: 'read' },
    { id: 3, mine: true, text: 'Принято!', sent_at: at('14:35'), status: 'delivered' },
  ],
  '3:recipient': [
    { id: 1, mine: false, text: 'Привет! Что любишь из сладкого?', sent_at: at('14:32'), status: 'read' },
    { id: 2, mine: true, text: 'Привет! Шоколад 🙂', sent_at: at('14:33'), status: 'delivered' },
    { id: 3, mine: false, text: 'Принято!', sent_at: at('14:35'), status: 'read' },
  ],
})

const thanksDb = persisted<Record<string, string>>('thanks', () => ({}))
const GIFTS = ['Настольная лампа', 'Наушники', 'Свечи', 'Книга «Атомные привычки»', 'Плед', 'Термокружка']
const chats = persisted<Record<string, ChatMessage[]>>('chats', seedChat)
const key = (groupId: number, thread: ChatThread) => `${groupId}:${thread}`

/** В моках сообщение, начинающееся с «!», не отправляется: так можно посмотреть состояние ошибки. */
export const mockGifts = {
  async chat(groupId: number, thread: ChatThread): Promise<ChatMessage[]> {
    await delay(250)
    return structuredClone(chats.get()[key(groupId, thread)] ?? [])
  },
  async send(groupId: number, thread: ChatThread, text: string): Promise<ChatMessage> {
    await delay(300)
    const all = chats.get()
    const list = (all[key(groupId, thread)] ??= [])
    if (text.startsWith('!')) throw new ApiError(500, 'Send failed')
    const message: ChatMessage = { id: Date.now(), mine: true, text, sent_at: new Date().toISOString(), status: 'delivered' }
    list.push(message)
    chats.save()
    return message
  },
  async recipientWishlist(groupId: number): Promise<Wishlist> {
    await delay(250)
    const group = store.get(groupId)
    if (!group?.recipient) throw new ApiError(409, 'Draw not done')
    return {
      items: [
        { id: 1, title: 'Наушники', url: 'https://shop.kz/headphones', price: 30000, comment: '', photo: null },
        { id: 2, title: 'Книга «Атомные привычки»', url: '', price: 8000, comment: '', photo: null },
        { id: 3, title: 'Свечи', url: '', price: null, comment: 'без аромата', photo: null },
      ],
      avoid: 'Алкоголь, парфюм, сладкое',
    }
  },
  async markBought(groupId: number): Promise<void> {
    await delay()
    const group = store.get(groupId)
    if (!group || group.my_gift_bought) return
    store.update(groupId, { my_gift_bought: true, purchased_count: group.purchased_count + 1 })
  },
  async markReceived(groupId: number): Promise<void> {
    await delay()
    const group = store.get(groupId)
    if (!group || group.my_gift_received) return
    store.update(groupId, { my_gift_received: true, received_count: group.received_count + 1 })
  },
  async progress(groupId: number): Promise<GroupProgress> {
    await delay(250)
    const group = store.get(groupId)
    if (!group) throw new ApiError(404, 'Group not found')
    const members = group.members.map((m, i) => ({
      id: m.id,
      name: m.name,
      state: i < group.received_count ? ('received' as const) : i < group.purchased_count ? ('bought' as const) : ('waiting' as const),
    }))
    return { purchased: group.purchased_count, received: group.received_count, total: group.members.length, members }
  },
  async reveal(groupId: number): Promise<RevealPair[]> {
    await delay(300)
    const group = store.get(groupId)
    if (!group) throw new ApiError(404, 'Group not found')
    if (group.status !== 'gift_day') throw new ApiError(409, 'Not revealed yet')
    const names = group.members.map((m) => m.name)
    return names.map((giver, i) => ({
      id: i + 1,
      giver,
      recipient: names[(i + 1) % names.length] ?? giver,
      gift: GIFTS[i % GIFTS.length] ?? null,
      thanks: i === 0 ? 'Спасибо за подарок!' : null,
    }))
  },
  async sendThanks(groupId: number, text: string): Promise<void> {
    await delay()
    const all = thanksDb.get()
    all[String(groupId)] = text
    thanksDb.save()
  },
}
