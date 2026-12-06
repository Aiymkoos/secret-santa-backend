import { useNavigate } from 'react-router-dom'
import { LinkBrokenIcon } from '../components/icons'
import { Button } from '../components/ui/Button'
import { IconBadge } from '../components/ui/IconBadge'
import { useI18n } from '../i18n'

export default function InviteInvalid() {
  const { t } = useI18n()
  const navigate = useNavigate()
  return (
    <main className="screen">
      <div className="screen__main status">
        <IconBadge>
          <LinkBrokenIcon />
        </IconBadge>
        <div className="status__text">
          <h1 className="title title--h2">{t('invalid.title')}</h1>
          <p className="subtitle">{t('invalid.text')}</p>
        </div>
        <div className="form__actions">
          <Button onClick={() => navigate('/', { replace: true })}>{t('invalid.home')}</Button>
        </div>
      </div>
    </main>
  )
}
