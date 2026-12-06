import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { TreeIllustration } from '../components/illustration/TreeIllustration'
import { Button } from '../components/ui/Button'
import { FooterAuthLink } from '../components/ui/FooterAuthLink'
import { useI18n } from '../i18n'
import { useNextPath } from '../hooks/useNextPath'

export default function Welcome() {
  const { isAuthed } = useAuth()
  const { t } = useI18n()
  const navigate = useNavigate()
  const { next, search } = useNextPath()

  if (isAuthed) return <Navigate to={next} replace />

  return (
    <main className="screen">
      <TreeIllustration />
      <section className="welcome__content">
        <header className="welcome__header">
          <h1 className="title title--h1">{t('welcome.title')}</h1>
          <p className="subtitle">{t('welcome.subtitle')}</p>
        </header>
        <div className="welcome__actions">
          <Button onClick={() => navigate({ pathname: '/register', search })}>{t('welcome.start')}</Button>
          <FooterAuthLink type="login" search={search} />
        </div>
      </section>
    </main>
  )
}
