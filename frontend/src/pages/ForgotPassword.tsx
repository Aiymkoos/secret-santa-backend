import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { ApiError, EMAIL_RE, generalErrorKey } from '../auth/errors'
import { BackButton } from '../components/ui/BackButton'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'
import { useI18n } from '../i18n'

export default function ForgotPassword() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const value = email.trim()
    if (!EMAIL_RE.test(value)) {
      setError(t('error.email.invalid'))
      return
    }
    setError('')
    setFormError('')
    setLoading(true)
    try {
      await authApi.requestPasswordReset(value)
      navigate('/forgot/sent', { state: { email: value } })
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setFormError(t('forgot.unavailable'))
      else setFormError(t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <div>
        <BackButton />
      </div>

      <div className="screen__main">
        <header className="screen__header">
          <h1 className="title title--h2">{t('forgot.title')}</h1>
          <p className="subtitle">{t('forgot.subtitle')}</p>
        </header>

        <form className="form" onSubmit={handleSubmit} noValidate>
          <div className="form__fields">
            <Input
              label={t('field.email')}
              placeholder={t('field.email.placeholder')}
              type="email"
              inputMode="email"
              autoComplete="email"
              autoCapitalize="none"
              spellCheck={false}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              error={error}
            />
          </div>
          <div className="form__actions">
            <Button type="submit" loading={loading}>
              {t('forgot.send')}
            </Button>
            {formError && (
              <p className="form-error" role="alert">
                {formError}
              </p>
            )}
          </div>
        </form>
      </div>
    </main>
  )
}
