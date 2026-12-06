import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { useAuth } from '../auth/AuthContext'
import { ApiError, EMAIL_RE, generalErrorKey } from '../auth/errors'
import { TelegramIcon } from '../components/icons'
import { BackButton } from '../components/ui/BackButton'
import { Button } from '../components/ui/Button'
import { DividerOr } from '../components/ui/DividerOr'
import { FooterAuthLink } from '../components/ui/FooterAuthLink'
import { Input } from '../components/ui/Input'
import { useNextPath } from '../hooks/useNextPath'
import { useI18n } from '../i18n'

interface Errors {
  email?: ReactNode
  password?: ReactNode
  form?: string
}

export default function Login() {
  const { t } = useI18n()
  const { signIn } = useAuth()
  const navigate = useNavigate()
  const { afterAuth, search } = useNextPath()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<Errors>({})
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const found: Errors = {}
    if (!EMAIL_RE.test(email.trim())) found.email = t('error.email.invalid')
    if (!password) found.password = t('error.password.short')
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setLoading(true)
    try {
      const { access_token } = await authApi.login({ email: email.trim(), password })
      signIn(access_token)
      navigate(afterAuth, { replace: true })
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 400 || error.status === 404)) {
        setErrors({
          password: (
            <>
              {t('error.password.wrong')} <Link to="/forgot">{t('error.password.wrongAction')}</Link>
            </>
          ),
        })
      } else {
        setErrors({ form: t(generalErrorKey(error)) })
      }
    } finally {
      setLoading(false)
    }
  }

  function handleTelegram() {
    const initData = window.Telegram?.WebApp?.initData
    if (!initData) {
      setErrors({ form: t('auth.telegram.unavailable') })
      return
    }
    setLoading(true)
    authApi
      .telegramMiniApp(initData)
      .then(({ access_token }) => {
        signIn(access_token)
        navigate(afterAuth, { replace: true })
      })
      .catch((error) => setErrors({ form: t(generalErrorKey(error)) }))
      .finally(() => setLoading(false))
  }

  return (
    <main className="screen">
      <div>
        <BackButton />
      </div>

      <div className="screen__main">
        <h1 className="title title--h2">{t('auth.login.title')}</h1>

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
              error={errors.email}
            />
            <Input
              label={t('field.password')}
              placeholder={t('field.password.placeholder')}
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={errors.password}
              hint={<Link to="/forgot">{t('field.forgot')}</Link>}
            />
          </div>

          <div className="form__actions">
            <Button type="submit" loading={loading}>
              {t('auth.login')}
            </Button>
            <DividerOr />
            <Button variant="secondary" icon={<TelegramIcon />} onClick={handleTelegram} disabled={loading}>
              {t('auth.telegram')}
            </Button>
            {errors.form && (
              <p className="form-error" role="alert">
                {errors.form}
              </p>
            )}
          </div>
        </form>
      </div>

      <FooterAuthLink type="signup" search={search} />
    </main>
  )
}
