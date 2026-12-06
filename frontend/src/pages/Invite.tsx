import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { groupsApi } from '../api/groups'
import type { InvitePreview } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { generalErrorKey } from '../auth/errors'
import { CalendarIcon, CrownIcon, UsersIcon } from '../components/icons'
import { InviteIllustration } from '../components/illustration/InviteIllustration'
import { Button } from '../components/ui/Button'
import { useI18n } from '../i18n'
import InviteInvalid from './InviteInvalid'

export default function Invite() {
  const { code = '' } = useParams()
  const { t, tPlural, lang } = useI18n()
  const { isAuthed } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const autoJoin = useRef(params.get('join') === '1')

  const [preview, setPreview] = useState<InvitePreview | null>(null)
  const [invalid, setInvalid] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    groupsApi
      .invitePreview(code)
      .then((data) => alive && setPreview(data))
      .catch(() => alive && setInvalid(true))
    return () => {
      alive = false
    }
  }, [code])

  useEffect(() => {
    if (!preview || !isAuthed || !autoJoin.current) return
    autoJoin.current = false
    if (preview.is_open !== false) void join()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [preview, isAuthed])

  if (invalid) return <InviteInvalid />

  if (!preview) {
    return (
      <main className="screen">
        <div className="screen__main status">
          <div className="page-spinner" role="status" aria-label={t('invite.loading')} />
        </div>
      </main>
    )
  }

  const nextQuery = `?next=${encodeURIComponent(`/invite/${code}`)}`
  const date = preview.gift_date
    ? new Intl.DateTimeFormat(lang, { day: 'numeric', month: 'long' }).format(new Date(preview.gift_date))
    : null

  async function join() {
    setLoading(true)
    setError('')
    try {
      const joined = await groupsApi.join(code)
      navigate(joined?.id ? `/groups/${joined.id}` : '/groups', { replace: true })
    } catch (e) {
      setError(t('invite.joinError') || t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <div className="screen__main status">
        <InviteIllustration />

        <div className="status__text">
          <h1 className="title title--h2">{t('invite.title', { name: preview.name })}</h1>
          <ul className="meta">
            {preview.organizer_name && (
              <li>
                <CrownIcon />
                {t('invite.organizer', { name: preview.organizer_name })}
              </li>
            )}
            <li>
              <UsersIcon />
              {tPlural('invite.members', preview.members_count, { count: preview.members_count })}
            </li>
            {date && (
              <li>
                <CalendarIcon />
                {t('invite.exchange', { date })}
              </li>
            )}
          </ul>
        </div>

        <div className="form__actions">
          {isAuthed ? (
            <Button onClick={join} loading={loading}>
              {t('invite.join')}
            </Button>
          ) : (
            <>
              <Button onClick={() => navigate(`/login${nextQuery}`)}>{t('invite.joinLogin')}</Button>
              <Button variant="secondary" onClick={() => navigate(`/register${nextQuery}`)}>
                {t('auth.createAccount')}
              </Button>
            </>
          )}
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </main>
  )
}
