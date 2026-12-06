import { ApiError } from '../http'
import type { Group, GroupPayload, JoinedGroup } from '../types'
import { delay } from './delay'
import { store } from './store'

function need(id: number): Group {
  const group = store.get(id)
  if (!group) throw new ApiError(404, 'Group not found')
  return group
}

export const mockGroupsCrud = {
  async list(): Promise<Group[]> {
    await delay()
    return [...store.list()]
  },
  async get(id: number): Promise<Group> {
    await delay(250)
    return need(id)
  },
  async create(payload: GroupPayload): Promise<Group> {
    await delay()
    return store.create(payload, 'Вы')
  },
  async update(id: number, payload: GroupPayload): Promise<Group> {
    await delay()
    need(id)
    return store.update(id, payload) as Group
  },
  async remove(id: number): Promise<void> {
    await delay()
    need(id)
    store.remove(id)
  },
  async leave(id: number): Promise<void> {
    await delay()
    need(id)
    store.remove(id)
  },
  async removeMember(id: number, memberId: number): Promise<void> {
    await delay()
    const group = need(id)
    store.update(id, { members: group.members.filter((m) => m.id !== memberId) })
  },
  async joinByCode(code: string): Promise<JoinedGroup> {
    await delay()
    const group = store.findByCode(code)
    if (!group) throw new ApiError(404, 'Group not found')
    return { id: group.id }
  },
}
