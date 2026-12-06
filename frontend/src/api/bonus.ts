import { USE_MOCKS } from './config'
import { request } from './http'
import { mockBonus } from './mock/bonusMock'
import { groupsApi } from './groups'
import type { AppNotification, DeliveryAddress, GiftIdea, ImportRow, LinkPreview, Pool, PoolPayload } from './types'

type ServerPool = { id: number; title: string; target_amount: number; participants: { user: { id: number; name: string }; amount: number; paid: boolean }[] }
const adaptPool = (pool: ServerPool, myId?: number): Pool => ({
  gift: pool.title, url: '', target: pool.target_amount, participants: pool.participants.length,
  contributions: pool.participants.filter((p) => p.amount > 0).map((p) => ({ member: p.user.name, amount: p.amount, paid: p.paid, mine: p.user.id === myId })),
})

/** Бонусные функции. Все эндпоинты предполагаемые, сверить с /docs бэкенда. */
export const bonusApi = {
  async ideas(groupId: number): Promise<GiftIdea[]> {
    if (USE_MOCKS) return mockBonus.ideas()
    const data = await request<{ ideas: { title: string; price: number; why?: string }[] }>(`/groups/${groupId}/gift-ideas`)
    return data.ideas.map((idea, index) => ({ id: index, title: idea.title, price: idea.price, note: idea.why }))
  },
  linkPreview(url: string): Promise<LinkPreview> {
    if (USE_MOCKS) return mockBonus.linkPreview()
    return request<LinkPreview>('/link-preview', { method: 'POST', body: { url } })
  },
  getDelivery(groupId: number): Promise<DeliveryAddress | null> {
    if (USE_MOCKS) return mockBonus.getDelivery(groupId)
    return request<DeliveryAddress | null>(`/groups/${groupId}/delivery`)
  },
  getRecipientDelivery(groupId: number): Promise<Pick<DeliveryAddress, 'city'> | null> {
    if (USE_MOCKS) return mockBonus.getDelivery(groupId)
    return request<Pick<DeliveryAddress, 'city'> | null>(`/groups/${groupId}/delivery/recipient`)
  },
  async sendGift(groupId: number, track: string): Promise<void> {
    if (USE_MOCKS) return
    await request(`/groups/${groupId}/delivery/send`, { method: 'POST', body: { track } })
  },
  saveDelivery(groupId: number, address: DeliveryAddress): Promise<void> {
    if (USE_MOCKS) return mockBonus.saveDelivery(groupId, address)
    return request<void>(`/groups/${groupId}/delivery`, { method: 'PUT', body: address })
  },
  async getPool(groupId: number): Promise<Pool | null> {
    if (USE_MOCKS) return mockBonus.getPool(groupId)
    const pools = await request<ServerPool[]>(`/groups/${groupId}/pools`)
    if (pools.length > 1) throw new Error('В этой группе несколько складчин. Этот экран пока показывает только одну.')
    if (!pools.length) return null
    const me = await request<{ id: number }>('/users/me')
    return adaptPool(pools[0], me.id)
  },
  async createPool(groupId: number, payload: PoolPayload): Promise<Pool> {
    if (USE_MOCKS) return mockBonus.createPool(groupId, payload)
    if (payload.url) throw new Error('Ссылка для складчины пока не сохраняется. Оставьте поле пустым.')
    const existing = await request<ServerPool[]>(`/groups/${groupId}/pools`)
    if (existing.length) throw new Error('В этом экране доступна одна складчина. Откройте существующую.')
    const [group, me] = await Promise.all([groupsApi.get(groupId), request<{ id: number }>('/users/me')])
    const names = payload.participants.split(',').map((name) => name.trim()).filter(Boolean)
    if (!names.length) throw new Error('Укажите имена участников через запятую.')
    const helpers = names.map((name) => {
      const matches = group.members.filter((member) => member.name.toLocaleLowerCase() === name.toLocaleLowerCase())
      if (matches.length !== 1) throw new Error(`Уточните имя участника: ${name}`)
      return matches[0].id
    })
    if (new Set(helpers).size !== helpers.length || helpers.includes(me.id) || (group.recipient && helpers.includes(group.recipient.id))) {
      throw new Error('Укажите только других участников, кроме получателя подарка, без повторов.')
    }
    const pool = await request<ServerPool>(`/groups/${groupId}/pools`, { method: 'POST', body: { title: payload.gift, target_amount: payload.target, helper_ids: helpers } })
    return adaptPool(pool)
  },
  async contribute(groupId: number, amount: number, paid = false): Promise<void> {
    if (USE_MOCKS) return mockBonus.contribute(groupId, amount)
    void paid
    const pools = await request<ServerPool[]>(`/groups/${groupId}/pools`)
    if (!pools.length) throw new Error('Складчина не найдена.')
    if (pools.length > 1) throw new Error('Нельзя выбрать складчину: их несколько.')
    const me = await request<{ id: number }>('/users/me')
    if (pools[0].participants.some((p) => p.user.id === me.id && p.paid)) throw new Error('Этот взнос уже отмечен как переданный.')
    await request(`/groups/${groupId}/pools/${pools[0].id}/my-contribution`, { method: 'PUT', body: { amount, paid } })
  },
  async notifications(): Promise<AppNotification[]> {
    if (USE_MOCKS) return mockBonus.notifications()
    const rows = await request<{ id: number; kind: string; text: string; when: string }[]>('/users/me/notifications')
    return rows.map((item) => ({ id: item.id, kind: item.kind === 'draw' ? 'draw' : item.kind === 'reminder' ? 'reminder' : item.kind === 'message' || item.kind === 'wishlist' ? 'chat' : 'received', title: item.kind === 'draw' ? 'Жеребьёвка' : item.kind === 'reminder' ? 'Напоминание' : item.kind === 'pool_invite' ? 'Складчина' : 'Сообщение', text: item.text, when: new Date(item.when.endsWith('Z') || /[+-]\d\d:?\d\d$/.test(item.when) ? item.when : `${item.when}Z`).toLocaleString('ru-RU', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' }), unread: false }))
  },
  importMembers(groupId: number, rows: ImportRow[]): Promise<void> {
    if (USE_MOCKS) return mockBonus.importMembers()
    void groupId
    void rows
    // На сервере нет импорта и нет почтового сервера: приглашения никто не отправит.
    throw new Error('Рассылка приглашений по email пока не подключена. Участники не приглашены: отправьте им ссылку или код группы.')
  },
}
