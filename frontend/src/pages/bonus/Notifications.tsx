import { Bell, ChatCircle, CheckCircle, Gift } from '@phosphor-icons/react'
import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { bonusApi } from '../../api/bonus'
import type { AppNotification } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { Loader, ScreenHeader, SectionLabel, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'

const ICONS: Record<AppNotification['kind'], ReactNode> = {
  draw: <Gift size={20} />,
  chat: <ChatCircle size={20} />,
  reminder: <Bell size={20} />,
  received: <CheckCircle size={20} />,
}

export default function NotificationsFeed() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const { data, loading, error, reload } = useAsync(() => bonusApi.notifications(), 'notifications')
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback="/groups" />
          <ScreenHeader title={t('notifs.title')} />
          {loading && (
            <div className="stack__center">
              <Loader />
            </div>
          )}
          {error != null && <Button onClick={reload}>{t('common.retry')}</Button>}
          {data?.length === 0 && <p>Пока нет уведомлений.</p>}
          {data && (
            <div className="block">
              <SectionLabel>{t('notifs.earlier')}</SectionLabel>
              <div className="list">
                {data.map((n) => (
                  <div key={n.id} className="notif">
                    <span className="notif__icon">{ICONS[n.kind]}</span>
                    <span className="notif__body">
                      <span className="notif__row">
                        <span className="notif__title">{n.title}</span>
                        <span className="notif__when">{n.when}</span>
                        {n.unread && <span className="notif__dot" />}
                      </span>
                      <span className="notif__text">{n.text}</span>
                    </span>
                  </div>
                ))}
              </div>
              <p className="notif__footer">
                {t('notifs.footer')}{' '}
                <button type="button" className="notif__link" onClick={() => navigate('/settings/notifications')}>
                  {t('notifs.footer.link')}
                </button>
              </p>
            </div>
          )}
        </div>
        <Button onClick={() => navigate('/settings/notifications')}>{t('notifs.settings')}</Button>
      </div>
    </main>
  )
}
