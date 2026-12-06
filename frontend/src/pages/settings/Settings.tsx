import { Bell, Globe, PaperPlaneTilt, Trash, User } from '@phosphor-icons/react'
import { useNavigate } from 'react-router-dom'
import { usersApi } from '../../api/users'
import { useAuth } from '../../auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Avatar, ScreenHeader, SettingsGroup, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useNotificationPrefs } from '../../lib/notifications'
import { LANGUAGES } from './languages'

export default function Settings() {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const { signOut } = useAuth()
  const { data } = useAsync(() => usersApi.getMe(), 'me')
  const { prefs } = useNotificationPrefs()
  const values = Object.values(prefs)
  const notif = values.every(Boolean) ? t('settings.on') : values.some(Boolean) ? t('settings.partly') : t('settings.off')
  const name = data?.name ?? ''

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback="/groups" />
          <ScreenHeader title={t('settings.title')} />
          <div className="hero">
            <Avatar name={name || '?'} size={80} src={data?.avatar_url} />
            <div className="hero__text">
              <p className="hero__name">{name}</p>
              {data?.email && <p className="hero__email">{data.email}</p>}
            </div>
          </div>
          <SettingsGroup
            label={t('settings.section.account')}
            rows={[
              { icon: <User size={16} />, title: t('settings.profile'), value: name, onClick: () => navigate('/settings/profile') },
              { icon: <PaperPlaneTilt size={16} />, title: 'Telegram', onClick: () => navigate('/telegram/bot') },
              { icon: <Trash size={16} />, title: t('settings.deleteAccount'), danger: true, onClick: () => navigate('/settings/delete') },
            ]}
          />
          <SettingsGroup
            label={t('settings.section.app')}
            rows={[
              { icon: <Bell size={16} />, title: t('settings.notifications'), value: notif, onClick: () => navigate('/settings/notifications') },
              { icon: <Globe size={16} />, title: t('settings.language'), value: LANGUAGES.find((l) => l.code === lang)?.label, onClick: () => navigate('/settings/language') },
            ]}
          />
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            signOut()
            navigate('/', { replace: true })
          }}
        >
          {t('settings.logout')}
        </Button>
      </div>
    </main>
  )
}
