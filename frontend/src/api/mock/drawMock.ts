import { ApiError } from '../http'
import type { DrawPreview, ExclusionPair, Group, Member } from '../types'
import { delay } from './delay'
import { persisted } from './persist'
import { store } from './store'

const exclusions = persisted<Record<string, ExclusionPair[]>>('exclusions', () => ({
  '1': [{ id: 1, a: 1, b: 3, reason: 'Супруги' }],
}))

function pairs(groupId: number) {
  return (exclusions.get()[String(groupId)] ??= [])
}

function need(id: number): Group {
  const group = store.get(id)
  if (!group) throw new ApiError(404, 'Group not found')
  return group
}

function allowed(group: Group, giver: Member, taker: Member) {
  if (giver.id === taker.id) return false
  return !pairs(group.id).some((p) => (p.a === giver.id && p.b === taker.id) || (p.a === taker.id && p.b === giver.id))
}

/** Есть ли распределение «каждый дарит кому-то допустимому и каждому дарят» (паросочетание Куна) */
function feasible(group: Group) {
  const members = group.members
  const taken = new Map<number, number>()
  function tryGive(giver: Member, seen: Set<number>): boolean {
    for (const taker of members) {
      if (!allowed(group, giver, taker) || seen.has(taker.id)) continue
      seen.add(taker.id)
      const current = taken.get(taker.id)
      const holder = current != null ? members.find((m) => m.id === current) : undefined
      if (current == null || (holder && tryGive(holder, seen))) {
        taken.set(taker.id, giver.id)
        return true
      }
    }
    return false
  }
  return members.every((m) => tryGive(m, new Set())) ? taken : null
}

export const mockDraw = {
  async preview(groupId: number): Promise<DrawPreview> {
    await delay(250)
    const group = need(groupId)
    const missing = group.members.filter((m) => m.wishlist_count === 0)
    let conflicts: DrawPreview['conflicts'] = []
    if (group.members.length < 3 || !feasible(group)) {
      conflicts = group.members
        .map((member) => ({ member, count: pairs(groupId).filter((p) => p.a === member.id || p.b === member.id).length }))
        .sort((x, y) => y.count - x.count)
        .slice(0, 3)
        .filter((c) => c.count > 0)
      if (conflicts.length === 0) conflicts = [{ member: group.members[0]!, count: 0 }]
    }
    return { missing, conflicts }
  },
  async run(groupId: number): Promise<void> {
    await delay(2200)
    const group = need(groupId)
    const assignment = feasible(group)
    if (!assignment) throw new ApiError(409, 'Draw impossible')
    const myId = group.is_organizer ? group.members[0]!.id : group.members[group.members.length - 1]!.id
    const giverId = [...assignment.entries()].find(([, giver]) => giver === myId)?.[0]
    const recipient = group.members.find((m) => m.id === giverId) ?? group.members.find((m) => m.id !== myId)!
    store.update(groupId, { status: 'drawn', recipient: { id: recipient.id, name: recipient.name } })
  },
  async listExclusions(groupId: number): Promise<ExclusionPair[]> {
    await delay(200)
    return structuredClone(pairs(groupId))
  },
  async saveExclusions(groupId: number, next: ExclusionPair[]): Promise<void> {
    await delay(300)
    exclusions.get()[String(groupId)] = next
    exclusions.save()
  },
  async remind(): Promise<void> {
    await delay(400)
  },
}
