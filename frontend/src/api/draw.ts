import { USE_MOCKS } from './config'
import { request } from './http'
import { mockDraw } from './mock/drawMock'
import { groupsApi } from './groups'
import type { DrawPreview, ExclusionPair } from './types'

type ServerExclusion = { id: number; giver_id: number; receiver_id: number }
const key = (a: number, b: number) => [a, b].sort((x, y) => x - y).join(':')

export const drawApi = {
  async preview(groupId: number): Promise<DrawPreview> {
    if (USE_MOCKS) return mockDraw.preview(groupId)
    const [group, exclusions] = await Promise.all([
      groupsApi.get(groupId), request<ServerExclusion[]>(`/groups/${groupId}/exclusions`),
    ])
    const assigned = new Map<number, number>()
    const match = (giver: number, seen: Set<number>): boolean => {
      for (const target of group.members) {
        if (target.id === giver || seen.has(target.id) || exclusions.some((e) => e.giver_id === giver && e.receiver_id === target.id)) continue
        seen.add(target.id)
        const previous = assigned.get(target.id)
        if (previous === undefined || match(previous, seen)) {
          assigned.set(target.id, giver)
          return true
        }
      }
      return false
    }
    const possible = group.members.length >= 3 && group.members.every((m) => match(m.id, new Set()))
    return {
      missing: group.members.filter((m) => !m.wishlist_count),
      conflicts: possible ? [] : group.members.map((member) => ({ member, count: exclusions.filter((e) => e.giver_id === member.id).length })),
    }
  },
  run(groupId: number): Promise<void> {
    if (USE_MOCKS) return mockDraw.run(groupId)
    return request<void>(`/groups/${groupId}/draw`, { method: 'POST' })
  },
  async listExclusions(groupId: number): Promise<ExclusionPair[]> {
    if (USE_MOCKS) return mockDraw.listExclusions(groupId)
    const rows = await request<ServerExclusion[]>(`/groups/${groupId}/exclusions`)
    const unique = new Map<string, ExclusionPair>()
    for (const row of rows) {
      const pair = key(row.giver_id, row.receiver_id)
      if (!unique.has(pair)) unique.set(pair, { id: row.id, a: row.giver_id, b: row.receiver_id, reason: '' })
    }
    return [...unique.values()]
  },
  async saveExclusions(groupId: number, pairs: ExclusionPair[]): Promise<void> {
    if (USE_MOCKS) return mockDraw.saveExclusions(groupId, pairs)
    const path = `/groups/${groupId}/exclusions`
    const existing = await request<ServerExclusion[]>(path)
    const wanted = new Set(pairs.map((p) => key(p.a, p.b)))
    for (const row of existing) {
      if (!wanted.has(key(row.giver_id, row.receiver_id))) await request(`${path}/${row.id}`, { method: 'DELETE' })
    }
    const current = new Set(existing.map((row) => key(row.giver_id, row.receiver_id)))
    for (const pair of pairs) {
      if (!current.has(key(pair.a, pair.b))) await request(path, { method: 'POST', body: { giver_id: pair.a, receiver_id: pair.b, mutual: true } })
    }
  },
  remind(groupId: number, memberId?: number): Promise<void> {
    if (USE_MOCKS) return mockDraw.remind()
    return request<void>(`/groups/${groupId}/remind`, { method: 'POST', body: { member_id: memberId } })
  },
}
