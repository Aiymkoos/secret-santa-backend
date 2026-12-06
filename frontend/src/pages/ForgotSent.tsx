import { useEffect, useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { generalErrorKey } from '../auth/errors'
import { MailboxIcon } from '../components/icons'
import { BackButton } from '../components/ui/BackButton'
import { Button } from '../components/ui/Button'
import { IconBadge } from '../components/ui/IconBadge'
import { useI18n } from '../i18n'

const COOLDOWN = 30

export default function ForgotSent() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const location = useLocation()
  const email = (location.state as { email?: string } | null)?.email

  const [loading, setLoading] = useState(false)
  const [cooldown, setCooldown] = useState(0)
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (cooldown <= 0) return
    const id = window.setTimeout(() => setCooldown((c) => c - 1), 1000)
    return () => window.clearTimeout(id)
  }, [cooldown])

  if (!email) return <Navigate to="/forgot" replace />

  async function resend() {
    if (!email) return
    setLoading(true)
    setMessage('')
    try {
      await authApi.requestPasswordReset(email)
      setMessage(t('sent.resent'))
      setCooldown(COOLDOWN)
    } catch (e) {
      setMessage(t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <div>
        <BackButton />
      </div>

      <div className="screen__main status">
        <IconBadge>
          <MailboxIcon />
        </IconBadge>
        <div className="status__text">
          <h1 className="title title--h2">{t('sent.title')}</h1>
          <p className="subtitle">
            {t('sent.text')} <strong className="subtitle__accent">{email}</strong>
          </p>
        </div>
        <div className="form__actions">
          <Button onClick={() => navigate('/login', { replace: true })}>{t('sent.backToLogin')}</Button>
          <Button variant="secondary" onClick={resend} loading={loading} disabled={cooldown > 0}>
            {t('sent.resend')}
            {cooldown > 0 ? ` (${cooldown})` : ''}
          </Button>
          {message && (
            <p className="subtitle" role="status">
              {message}
            </p>
          )}
        </div>
      </div>
    </main>
  )
}
