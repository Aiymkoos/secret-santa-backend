import { CalendarBlank, Gift, Trash, User } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import { Modal, SettingsGroup, TitleBlock, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { formatDayMonthShort } from '../../lib/format'
import { GroupGate } from './shared'
import { useGroup } from './helpers'

export default function MemberCard() {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const { uid } = useParams()
  const state = useGroup()
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  const group = state.data
  const member = group.members.find((m) => m.id === Number(uid))
  if (!member) {
    navigate(`/groups/${group.id}/members`, { replace: true })
    return null
  }
  const canRemove = group.is_organizer && group.status === 'collecting' && member.role !== 'organizer'

  async function remove() {
    setBusy(true)
    try {
      await groupsApi.removeMember(group.id, member!.id)
      navigate(`/groups/${group.id}/members`, { replace: true })
    } catch {
      setBusy(false)
      setConfirming(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${group.id}/members`} />
          <TitleBlock title={member.name} subtitle={canRemove ? t('members.sub') : undefined} />
          <SettingsGroup
            label={t('member.section')}
            rows={[
              ...(member.role !== 'unknown' ? [{ icon: <User size={16} />, title: t('member.role'), value: member.role === 'organizer' ? t('member.role.organizer') : t('member.role.member') }] : []),
              { icon: <Gift size={16} />, title: t('member.wishlist'), value: member.wishlist_count > 0 ? t('member.wishlist.filled') : t('member.wishlist.empty') },
              ...(member.joined_at ? [{ icon: <CalendarBlank size={16} />, title: t('member.since'), value: formatDayMonthShort(member.joined_at, lang) }] : []),
            ]}
          />
          {canRemove && <SettingsGroup label={t('gsettings.danger')} rows={[{ icon: <Trash size={16} />, title: t('member.remove'), danger: true, onClick: () => setConfirming(true) }]} />}
        </div>
      </div>
      {confirming && (
        <Modal
          danger
          loading={busy}
          title={t('modal.removeMember.title')}
          text={t('modal.removeMember.text', { name: member.name })}
          confirmLabel={t('modal.removeMember.confirm')}
          onConfirm={remove}
          onCancel={() => setConfirming(false)}
        />
      )}
    </main>
  )
}
