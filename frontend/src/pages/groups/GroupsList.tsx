import { Gear, Plus, QrCode } from '@phosphor-icons/react'
import { useNavigate } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import { Button } from '../../components/ui/Button'
import { EmptyState, IconButton, Illustration, ListItem, Loader, ScreenHeader } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { statusKey } from './helpers'

export default function GroupsList() {
  const { t, tPlural } = useI18n()
  const navigate = useNavigate()
  const { data: groups, loading, error, reload } = useAsync(() => groupsApi.list())

  const actions = (
    <div className="stack__actions">
      <Button onClick={() => navigate('/groups/new')}>{t('groups.create')}</Button>
      <Button variant="secondary" icon={<QrCode size={20} />} onClick={() => navigate('/groups/join')}>
        {t('groups.joinByCode')}
      </Button>
    </div>
  )

  return (
    <main className="screen">
      <div className="stack">
        <ScreenHeader
          large
          title={t('groups.title')}
          action={
            <div className="header-actions">
              <IconButton label={t('settings.title')} onClick={() => navigate('/settings')}>
                <Gear size={22} />
              </IconButton>
              <IconButton label={t('groups.create')} onClick={() => navigate('/groups/new')}>
                <Plus size={22} />
              </IconButton>
            </div>
          }
        />
        {loading && (
          <div className="stack__center">
            <Loader />
          </div>
        )}
        {error != null && (
          <div className="stack__center">
            <EmptyState title={t('common.loadError')} />
            <Button variant="secondary" onClick={reload}>
              {t('common.retry')}
            </Button>
          </div>
        )}
        {groups && groups.length === 0 && (
          <div className="stack__center">
            <EmptyState art={<Illustration name="groups-empty" />} title={t('groups.empty.title')} text={t('groups.empty.text')} />
          </div>
        )}
        {groups && groups.length > 0 && (
          <div className="stack__grow">
            <div className="list">
              {groups.map((group) => (
                <ListItem
                  key={group.id}
                  name={group.name}
                  title={group.name}
                  subtitle={`${t(statusKey(group))} · ${tPlural('groups.members', group.members.length, { count: group.members.length })}`}
                  chevron
                  onClick={() => navigate(`/groups/${group.id}`)}
                />
              ))}
            </div>
          </div>
        )}
        {(groups?.length === 0 || (groups && groups.length > 0)) && actions}
      </div>
    </main>
  )
}
