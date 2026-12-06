import { useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { usersApi } from '../../api/users'
import { useAsync } from '../../hooks/useAsync'
import { Button } from '../../components/ui/Button'
import { ScreenHeader, SectionLabel, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'

/** Бот и Mini App: ссылка на бота задаётся в .env (VITE_TELEGRAM_BOT_URL). */
const BOT_URL = (import.meta.env.VITE_TELEGRAM_BOT_URL as string | undefined) || 'https://t.me/'

export function TelegramStart() {
  const { t } = useI18n()
  const navigate = useNavigate()
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__center tg-hero">
          <h1 className="tg-hero__title">{t('tg.title')}</h1>
          <p className="tg-hero__subtitle">{t('tg.subtitle')}</p>
        </div>
        <div className="stack__actions">
          <Button onClick={() => window.open(BOT_URL, '_blank', 'noopener')}>{t('tg.open')}</Button>
          <Button variant="secondary" onClick={() => navigate('/login')}>
            {t('tg.email')}
          </Button>
        </div>
      </div>
    </main>
  )
}

export function TelegramBot() {
  const { t } = useI18n()
  const { data: profile, loading } = useAsync(() => usersApi.getMe(), 'telegram-profile')
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function generate() {
    setBusy(true)
    setError('')
    try { setCode((await usersApi.telegramLinkCode()).code) }
    catch { setError(t('tg.link.error')) }
    finally { setBusy(false) }
  }
  return (
    <main className="screen"><div className="stack"><div className="stack__grow">
      <TopBar fallback="/settings" /><ScreenHeader title="Telegram" />
      <SectionLabel>{t('tg.link.section')}</SectionLabel>
      {loading ? <p>{t('system.loading')}</p> : profile?.telegram_id ? <p>{t('tg.link.connected')}</p> : <>
        <p>{t('tg.link.text')}</p>
        <Button onClick={generate} loading={busy}>{t('tg.link.get')}</Button>
        {code && <p>{t('tg.link.send')} <code>/link {code}</code></p>}
      </>}
      {error && <p className="form-error" role="alert">{error}</p>}
    </div><Button variant="secondary" onClick={() => window.open(BOT_URL, '_blank', 'noopener')}>{t('tg.link.openBot')}</Button></div></main>
  )
}

export function TelegramInvite() {
  const { t } = useI18n()
  return (
    <main className="screen"><TopBar fallback="/groups" /><ScreenHeader title={t('tg.invite.title')} /><p>{t('tg.invite.howto')}</p></main>
  )
}
