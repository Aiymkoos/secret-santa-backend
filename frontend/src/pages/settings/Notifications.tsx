import { CalendarBlank, CheckCircle, Chat, Gift } from '@phosphor-icons/react'
import { ScreenHeader, SettingsGroup, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { useNotificationPrefs } from '../../lib/notifications'

export default function Notifications() {
  const { t } = useI18n()
  const { prefs, set, error, loading } = useNotificationPrefs()
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback="/settings" />
          <ScreenHeader title={t('settings.notifications')} />
          {loading && <p>{t('system.loading')}</p>}
          {error && <p className="form-error" role="alert">{error}</p>}
          <SettingsGroup
            label={t('notif.events')}
            rows={[
              { icon: <Gift size={16} />, title: t('notif.draw'), toggle: { checked: prefs.draw, onChange: (v) => set('draw', v) } },
              { icon: <Chat size={16} />, title: t('notif.chat'), toggle: { checked: prefs.chat, onChange: (v) => set('chat', v) } },
              { icon: <CheckCircle size={16} />, title: t('notif.status'), toggle: { checked: prefs.status, onChange: (v) => set('status', v) } },
            ]}
          />
          <SettingsGroup label={t('notif.reminders')} rows={[{ icon: <CalendarBlank size={16} />, title: t('notif.reminder'), toggle: { checked: prefs.reminder, onChange: (v) => set('reminder', v) } }]} />
        </div>
      </div>
    </main>
  )
}
