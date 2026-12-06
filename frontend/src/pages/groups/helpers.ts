import { useParams } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import type { Group } from '../../api/types'
import { useAsync, type AsyncState } from '../../hooks/useAsync'
import type { MessageKey } from '../../i18n/ru'

export function useGroupId() {
  const { id } = useParams()
  return Number(id)
}

export function useGroup(): AsyncState<Group> & { id: number } {
  const id = useGroupId()
  const state = useAsync(() => groupsApi.get(id), id)
  return { ...state, id }
}

export function isReady(group: Group) {
  return group.status === 'collecting' && group.members.length > 0 && group.members.every((m) => m.wishlist_count > 0)
}

export function statusKey(group: Group): MessageKey {
  if (group.status === 'collecting') return isReady(group) ? 'groups.status.ready' : 'groups.status.collecting'
  return group.status === 'drawn' ? 'groups.status.drawn' : 'groups.status.gift_day'
}
