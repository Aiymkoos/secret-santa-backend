import { Link as LinkIcon, PencilSimple, SignOut, Trash, Users } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import { Modal, ScreenHeader, SettingsGroup, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { GroupGate } from './shared'
import { useGroup } from './helpers'

export default function GroupSettings() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const state = useGroup()
  const [modal, setModal] = useState<'delete' | 'leave' | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  const group = state.data
  const base = `/groups/${group.id}`

  async function confirm() {
    setBusy(true)
    try {
      if (modal === 'delete') await groupsApi.remove(group.id)
      else await groupsApi.leave(group.id)
      navigate('/groups', { replace: true })
    } catch {
      setBusy(false)
      setModal(null)
      setError('Не удалось выполнить действие. После жеребьёвки выйти из группы нельзя.')
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={base} />
          <ScreenHeader title={t('gsettings.title')} />
          {error && <p className="form-error" role="alert">{error}</p>}
          <SettingsGroup
            label={t('gsettings.section.group')}
            rows={[
              ...(group.is_organizer && group.status === 'collecting'
                ? [{ icon: <PencilSimple size={16} />, title: t('gsettings.edit'), onClick: () => navigate(`${base}/edit`) }]
                : []),
              { icon: <Users size={16} />, title: t('gsettings.members'), value: String(group.members.length), onClick: () => navigate(`${base}/members`) },
              { icon: <LinkIcon size={16} />, title: t('gsettings.code'), value: group.invite_code, onClick: () => navigate(`${base}/invite`) },
            ]}
          />
          <SettingsGroup
            label={t('gsettings.danger')}
            rows={[
              group.is_organizer
                ? { icon: <Trash size={16} />, title: t('gsettings.delete'), danger: true, onClick: () => setModal('delete') }
                : { icon: <SignOut size={16} />, title: t('gsettings.leave'), danger: true, onClick: () => setModal('leave') },
            ]}
          />
        </div>
      </div>
      {modal === 'delete' && (
        <Modal
          danger
          loading={busy}
          title={t('modal.deleteGroup.title')}
          text={t('modal.deleteGroup.text', { name: group.name })}
          confirmLabel={t('modal.deleteGroup.confirm')}
          onConfirm={confirm}
          onCancel={() => setModal(null)}
        />
      )}
      {modal === 'leave' && (
        <Modal danger loading={busy} title={t('modal.leave.title')} text={t('modal.leave.text')} confirmLabel={t('modal.leave.confirm')} onConfirm={confirm} onCancel={() => setModal(null)} />
      )}
    </main>
  )
}
