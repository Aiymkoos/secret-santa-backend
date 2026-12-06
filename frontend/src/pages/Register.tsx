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
  name?: ReactNode
  email?: ReactNode
  password?: ReactNode
  form?: string
}

export default function Register() {
  const { t, lang } = useI18n()
  const { signIn } = useAuth()
  const navigate = useNavigate()
  const { next, afterAuth, search } = useNextPath()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<Errors>({})
  const [loading, setLoading] = useState(false)

  function validate(): Errors {
    const found: Errors = {}
    if (!name.trim()) found.name = t('error.name.required')
    if (!EMAIL_RE.test(email.trim())) found.email = t('error.email.invalid')
    if (password.length < 8) found.password = t('error.password.short')
    return found
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const found = validate()
    setErrors(found)
    if (Object.keys(found).length > 0) return

    setLoading(true)
    try {
      const { access_token } = await authApi.register({
        name: name.trim(),
        email: email.trim(),
        password,
        language: lang,
      })
      signIn(access_token)
      if (next.startsWith('/invite/')) navigate(afterAuth, { replace: true })
      else navigate({ pathname: '/profile', search }, { replace: true })
    } catch (error) {
      if (error instanceof ApiError && error.status === 409) {
        setErrors({
          email: (
            <>
              {t('error.email.taken')} <Link to={{ pathname: '/login', search }}>{t('error.email.takenAction')}</Link>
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
        navigate(next, { replace: true })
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
        <h1 className="title title--h2">{t('auth.register.title')}</h1>

        <form className="form" onSubmit={handleSubmit} noValidate>
          <div className="form__fields">
            <Input
              label={t('field.name')}
              placeholder={t('field.name.placeholder')}
              autoComplete="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              error={errors.name}
            />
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
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={errors.password}
            />
          </div>

          <div className="form__actions">
            <Button type="submit" loading={loading}>
              {t('auth.createAccount')}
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

      <FooterAuthLink type="login" search={search} />
    </main>
  )
}
