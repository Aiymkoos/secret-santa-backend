import { USE_MOCKS } from './config'
import { request } from './http'
import { mockGroups } from './mock/groups'
import { mockGroupsCrud } from './mock/groupsMock'
import type { Group, GroupPayload, InvitePreview, JoinedGroup } from './types'

type ServerGroup = {
  id: number; title: string; budget: number; currency: string; draw_date: string; gift_date: string
  description: string
  status: 'open' | 'drawn' | 'revealed'; role: 'organizer' | 'member'; owner_id?: number; invite_code: string
  members?: { id: number; name: string; avatar_url?: string | null; has_wishlist: boolean }[]
}
type ServerWish = { id: number; is_anti_wish: boolean }
type Target = { recipient: { id: number; name: string; avatar_url?: string | null }; bought: boolean }
type Status = { bought: boolean; received: boolean }

async function adapt(raw: ServerGroup): Promise<Group> {
  const [me, wishes] = await Promise.all([
    request<{ id: number; name: string }>('/users/me'),
    request<ServerWish[]>(`/groups/${raw.id}/wishlist`),
  ])
  const drawn = raw.status !== 'open'
  const [target, status, progress] = await Promise.all([
    drawn ? request<Target>(`/groups/${raw.id}/my-target`) : undefined,
    drawn ? request<Status>(`/groups/${raw.id}/status`) : undefined,
    drawn && raw.role === 'organizer' ? request<{ bought: number; received: number }>(`/groups/${raw.id}/progress`) : undefined,
  ])
  return {
    id: raw.id, name: raw.title, organizer_name: raw.role === 'organizer' ? me.name : (raw.members ?? []).find((m) => m.id === raw.owner_id)?.name ?? '',
    is_organizer: raw.role === 'organizer', status: raw.status === 'open' ? 'collecting' : raw.status === 'drawn' ? 'drawn' : 'gift_day',
    draw_date: raw.draw_date, gift_date: raw.gift_date, budget: raw.budget, currency: raw.currency,
    description: raw.description ?? '', invite_code: raw.invite_code,
    members: (raw.members ?? []).map((m) => ({ id: m.id, name: m.name, avatar_url: m.avatar_url, role: raw.role === 'organizer' ? (m.id === me.id ? 'organizer' : 'member') : m.id === raw.owner_id ? 'organizer' : m.id === me.id ? 'member' : 'unknown', wishlist_count: m.has_wishlist ? 1 : 0, joined_at: '' })),
    purchased_count: progress?.bought ?? 0, received_count: progress?.received ?? 0,
    my_wishlist_count: wishes.filter((w) => !w.is_anti_wish).length,
    recipient: target?.recipient, my_gift_bought: status?.bought, my_gift_received: status?.received,
  }
}

export const groupsApi = {
  async invitePreview(code: string): Promise<InvitePreview> {
    if (USE_MOCKS) return mockGroups.invitePreview(code)
    const data = await request<{ title: string; members_count: number; is_open?: boolean; gift_date?: string; budget?: number; currency?: string }>(`/groups/invite/${encodeURIComponent(code)}`, { auth: false })
    return { ...data, name: data.title }
  },
  async join(code: string): Promise<JoinedGroup> {
    if (USE_MOCKS) return mockGroupsCrud.joinByCode(code)
    return request<JoinedGroup>('/groups/join', { method: 'POST', body: { code } })
  },
  async list(): Promise<Group[]> {
    if (USE_MOCKS) return mockGroupsCrud.list()
    const groups = await request<ServerGroup[]>('/groups')
    return Promise.all(groups.map((g) => this.get(g.id)))
  },
  async get(id: number): Promise<Group> {
    if (USE_MOCKS) return mockGroupsCrud.get(id)
    return adapt(await request<ServerGroup>(`/groups/${id}`))
  },
  async create(payload: GroupPayload): Promise<Group> {
    if (USE_MOCKS) return mockGroupsCrud.create(payload)
    const group = await request<ServerGroup>('/groups', { method: 'POST', body: { title: payload.name, description: payload.description, budget: payload.budget ?? 0, currency: 'KZT', draw_date: payload.draw_date, gift_date: payload.gift_date } })
    return this.get(group.id)
  },
  async update(id: number, payload: GroupPayload): Promise<Group> {
    if (USE_MOCKS) return mockGroupsCrud.update(id, payload)
    const group = await this.get(id)
    await request(`/groups/${id}`, { method: 'PATCH', body: { title: payload.name, description: payload.description, budget: payload.budget ?? 0, currency: group.currency, draw_date: payload.draw_date, gift_date: payload.gift_date } })
    return this.get(id)
  },
  remove(id: number): Promise<void> {
    if (USE_MOCKS) return mockGroupsCrud.remove(id)
    return request<void>(`/groups/${id}`, { method: 'DELETE' })
  },
  leave(id: number): Promise<void> {
    if (USE_MOCKS) return mockGroupsCrud.leave(id)
    return request<void>(`/groups/${id}/leave`, { method: 'POST' })
  },
  removeMember(id: number, memberId: number): Promise<void> {
    if (USE_MOCKS) return mockGroupsCrud.removeMember(id, memberId)
    return request<void>(`/groups/${id}/members/${memberId}`, { method: 'DELETE' })
  },
}
