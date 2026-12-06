import { giftsApi } from '../../api/gifts'
import { useNavigate } from 'react-router-dom'
import { Button } from '../../components/ui/Button'
import { ListItem, Loader, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

export default function RevealList() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const { data, loading, error, reload } = useAsync(() => giftsApi.reveal(groupId), groupId)
  const base = `/groups/${groupId}`
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`${base}/reveal`} />
          <ScreenHeader title={t('reveal.title')} />
          {loading && (
            <div className="stack__center">
              <Loader />
            </div>
          )}
          {error != null && (
            <div className="stack__center">
              <Button variant="secondary" onClick={reload}>
                {t('common.retry')}
              </Button>
            </div>
          )}
          {data && (
            <div className="list reveal-list">
              {data.map((pair) => (
                <ListItem key={pair.id} name={pair.giver} title={`${pair.giver} → ${pair.recipient}`} subtitle={pair.gift ?? undefined} chevron onClick={() => navigate(`${base}/reveal/pair/${pair.id}`)} />
              ))}
            </div>
          )}
        </div>
        <div className="stack__fade">
          <Button onClick={() => navigate(`${base}/reveal/thanks`)}>{t('reveal.thank')}</Button>
        </div>
      </div>
    </main>
  )
}
