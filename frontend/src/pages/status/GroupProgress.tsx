import { ShieldCheck } from '@phosphor-icons/react'
import { giftsApi } from '../../api/gifts'
import { ApiError } from '../../api/http'
import type { GiftState } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { EmptyState, ListItem, Loader, Note, Progress, ScreenHeader, SectionLabel, TopBar, Illustration } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

export default function GroupProgress() {
  const { t } = useI18n()
  const groupId = useGroupId()
  const { data, loading, error, reload } = useAsync(() => giftsApi.progress(groupId), groupId)
  const stateLabel: Record<GiftState, string> = { bought: t('progress.state.bought'), received: t('progress.state.received'), waiting: t('progress.state.waiting') }
  const none = data != null && data.purchased === 0 && data.received === 0

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <ScreenHeader title={t('progress.title')} />
          {loading && (
            <div className="stack__center">
              <Loader />
            </div>
          )}
          {error != null && (
            <div className="stack__center">
              <p className="form-error" role="alert">
                {error instanceof ApiError && error.status === 403 ? 'Общий прогресс виден только организатору группы.' : t('common.loadError')}
              </p>
              {!(error instanceof ApiError && error.status === 403) && (
                <Button variant="secondary" onClick={reload}>
                  {t('common.retry')}
                </Button>
              )}
            </div>
          )}
          {data && (
            <>
              <div className="block">
                <Progress label={t('progress.bought')} done={data.purchased} total={data.total} />
                {!none && <Progress label={t('progress.received')} done={data.received} total={data.total} />}
              </div>
              {!none && (
                <>
                  <Note icon={<ShieldCheck size={24} />}>{t('progress.note')}</Note>
                  <div className="block">
                    <SectionLabel>{t('progress.members')}</SectionLabel>
                    <div className="list">
                      {data.members.map((m) => (
                        <ListItem key={m.id} name={m.name} title={m.name} trailing={stateLabel[m.state]} />
                      ))}
                    </div>
                  </div>
                </>
              )}
            </>
          )}
        </div>
        {none && (
          <div className="stack__center">
            <EmptyState art={<Illustration name="status-empty" />} title={t('progress.empty.title')} text={t('progress.empty.text')} />
          </div>
        )}
      </div>
    </main>
  )
}
