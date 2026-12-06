import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { giftsApi } from '../../api/gifts'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { EmptyState, ScreenHeader, TopBar, Illustration } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

export default function Thanks() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const base = `/groups/${groupId}/reveal/list`
  const [text, setText] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [sent, setSent] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (text.trim().length < 3) return setError(t('thanks.error'))
    setError('')
    setLoading(true)
    try {
      await giftsApi.sendThanks(groupId, text.trim())
      setSent(true)
    } catch (e) {
      setError(t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  if (sent) {
    return (
      <main className="screen">
        <div className="stack">
          <div className="stack__grow">
            <TopBar fallback={base} />
            <ScreenHeader title={t('thanks.title')} />
          </div>
          <div className="stack__center">
            <EmptyState art={<Illustration name="thanks-sent" />} title={t('thanks.sent.title')} text={t('thanks.sent.text')} />
          </div>
          <Button onClick={() => navigate(base, { replace: true })}>{t('common.done')}</Button>
        </div>
      </main>
    )
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback={base} />
          <ScreenHeader title={t('thanks.title')} />
          <div className="stack__center" style={{ flex: 'none', padding: '8px 0' }}>
            <Illustration name="thanks-card" />
          </div>
          <Input label={t('thanks.message')} placeholder={t('thanks.placeholder')} value={text} onChange={(e) => setText(e.target.value)} error={error} />
        </div>
        <Button type="submit" loading={loading}>
          {t('thanks.send')}
        </Button>
      </form>
    </main>
  )
}
