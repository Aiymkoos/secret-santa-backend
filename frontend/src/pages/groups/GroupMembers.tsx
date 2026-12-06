import { User, UserPlus } from '@phosphor-icons/react'
import { useNavigate } from 'react-router-dom'
import { SettingsGroup, TitleBlock, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { GroupGate } from './shared'
import { useGroup } from './helpers'

export default function GroupMembers() {
  const { t, tPlural } = useI18n()
  const navigate = useNavigate()
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  const group = state.data
  const base = `/groups/${group.id}`

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`${base}/settings`} />
          <TitleBlock title={t('members.title')} subtitle={group.is_organizer && group.status === 'collecting' ? t('members.sub') : undefined} />
          <SettingsGroup
            label={tPlural('groups.members', group.members.length, { count: group.members.length })}
            rows={group.members.map((m) => ({
              icon: <User size={16} />,
              title: m.name,
              value: m.role === 'organizer' ? t('group.member.organizerShort') : m.wishlist_count > 0 ? t('group.member.wishlistShort') : t('group.member.wishlistEmpty').toLowerCase(),
              onClick: () => navigate(`${base}/members/${m.id}`),
            }))}
          />
          {group.status === 'collecting' && (
            <SettingsGroup label={t('members.invite')} rows={[{ icon: <UserPlus size={16} />, title: t('group.inviteMore'), onClick: () => navigate(`${base}/invite`) }]} />
          )}
        </div>
      </div>
    </main>
  )
}
