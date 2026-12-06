import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import { ApiError, generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { TitleBlock, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'

export default function JoinByCode() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!code.trim()) {
      setError(t('join.error.empty'))
      return
    }
    setError('')
    setLoading(true)
    try {
      const { id } = await groupsApi.join(code.trim())
      navigate(`/groups/${id}`, { replace: true })
    } catch (e) {
      setError(e instanceof ApiError && (e.status === 404 || e.status === 400) ? t('join.error.notFound') : e instanceof ApiError && e.status === 409 ? 'Жеребьёвка в этой группе уже прошла: вступить нельзя.' : t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback="/groups" />
          <TitleBlock title={t('join.title')} subtitle={t('join.subtitle')} />
          <Input
            label={t('join.code')}
            placeholder={t('join.code.placeholder')}
            autoCapitalize="characters"
            autoComplete="off"
            spellCheck={false}
            value={code}
            onChange={(e) => setCode(e.target.value.toUpperCase())}
            error={error}
            hint={t('join.hint')}
          />
        </div>
        <Button type="submit" loading={loading}>
          {t('join.submit')}
        </Button>
      </form>
    </main>
  )
}
