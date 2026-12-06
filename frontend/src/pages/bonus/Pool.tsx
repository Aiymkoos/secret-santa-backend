import { Info } from '@phosphor-icons/react'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { bonusApi } from '../../api/bonus'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { ListItem, Loader, Note, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatMoney } from '../../lib/format'
import { useGroupId } from '../groups/helpers'

export function PoolCreate() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const [gift, setGift] = useState('')
  const [url, setUrl] = useState('')
  const [target, setTarget] = useState('')
  const [members, setMembers] = useState('')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    const amount = Number(target.replace(/\s/g, ''))
    const found: Record<string, string> = {}
    if (!gift.trim()) found.gift = t('pool.error.gift')
    if (!amount || amount < 0) found.target = t('pool.error.target')
    setErrors(found)
    if (Object.keys(found).length > 0) return
    setLoading(true)
    try {
      await bonusApi.createPool(groupId, { gift: gift.trim(), url: url.trim(), target: amount, participants: members })
      navigate(`/groups/${groupId}/pool`, { replace: true })
    } catch (e) {
      setFormError(e instanceof Error && !(e.name === 'ApiError' || e.name === 'NetworkError') ? e.message : t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <ScreenHeader title={t('pool.title')} />
          <Note icon={<Info size={24} />}>{t('pool.note')}</Note>
          <div className="form__fields">
            <Input label={t('pool.gift')} placeholder={t('pool.gift.placeholder')} value={gift} onChange={(e) => setGift(e.target.value)} error={errors.gift} />
            <Input label={t('pool.url')} placeholder="https://…" inputMode="url" autoCapitalize="none" value={url} onChange={(e) => setUrl(e.target.value)} />
            <Input label={t('pool.target')} placeholder={t('pool.target.placeholder')} inputMode="numeric" value={target} onChange={(e) => setTarget(e.target.value)} error={errors.target} />
            <Input label={t('pool.members')} placeholder={t('pool.members.placeholder')} value={members} onChange={(e) => setMembers(e.target.value)} />
          </div>
        </div>
        <div className="stack__actions">
          <Button type="submit" loading={loading}>
            {t('pool.create')}
          </Button>
          {formError && (
            <p className="form-error" role="alert">
              {formError}
            </p>
          )}
        </div>
      </form>
    </main>
  )
}

export function PoolProgress() {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const { data, loading, error: loadError, reload } = useAsync(() => bonusApi.getPool(groupId), groupId)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (loading) {
    return (
      <main className="screen">
        <TopBar fallback={`/groups/${groupId}`} />
        <div className="stack__center">
          <Loader />
        </div>
      </main>
    )
  }
  if (loadError) {
    return <main className="screen"><div className="stack"><TopBar fallback={`/groups/${groupId}`} /><p className="form-error" role="alert">{loadError instanceof Error ? loadError.message : t('common.loadError')}</p><Button onClick={reload}>{t('common.retry')}</Button></div></main>
  }
  if (!data) {
    return (
      <main className="screen">
        <div className="stack">
          <div className="stack__grow">
            <TopBar fallback={`/groups/${groupId}`} />
            <ScreenHeader title={t('pool.title')} />
            <p className="title-block__subtitle">{t('pool.empty')}</p>
          </div>
          <Button onClick={() => navigate(`/groups/${groupId}/pool/new`)}>{t('pool.create')}</Button>
        </div>
      </main>
    )
  }
  const done = data.contributions.reduce((sum, c) => sum + c.amount, 0)
  const markedPaid = data.contributions.filter((c) => c.paid).reduce((sum, c) => sum + c.amount, 0)
  const mine = data.contributions.find((c) => c.mine)
  const share = Math.round(data.target / Math.max(1, data.participants))

  async function contribute(paid = false) {
    setBusy(true)
    try {
      await bonusApi.contribute(groupId, mine?.amount || share, paid)
      setError('')
      reload()
    } catch (e) {
      setError(e instanceof Error && !(e.name === 'ApiError' || e.name === 'NetworkError') ? e.message : t('common.loadError'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <ScreenHeader title={t('pool.progress.title', { gift: data.gift })} />
          <ListItem
            icon={<span className="pool-percent">{Math.min(100, Math.round((done / data.target) * 100))}</span>}
            name=""
            title={t('pool.collected', { done: formatMoney(done, lang), total: formatMoney(data.target, lang) })}
            subtitle={t('pool.left', { left: formatMoney(Math.max(0, data.target - done), lang), count: data.contributions.length, total: data.participants })}
          />
          <div className="list">
            {data.contributions.map((c, i) => (
              <ListItem key={`${c.member}${i}`} name={c.member} title={c.member} subtitle={c.paid ? `${formatMoney(c.amount, lang)} ₸ — сам(а) отметил(а), что передал(а) деньги (подтверждения нет)` : t('pool.contributed', { amount: formatMoney(c.amount, lang) })} />
            ))}
          </div>
        </div>
        <p className="title-block__subtitle">{`Отмечено как переданное: ${formatMoney(markedPaid, lang)} из ${formatMoney(data.target, lang)} ₸. Платежи здесь не проводятся и не проверяются.`}</p>
        {!mine?.paid && (
          <Button onClick={() => void contribute(false)} loading={busy} variant={mine?.amount ? 'secondary' : 'primary'}>
            {t('pool.contribute')}
          </Button>
        )}
        {!!mine?.amount && !mine.paid && (
          <Button onClick={() => void contribute(true)} loading={busy}>
            Я передал(а) деньги
          </Button>
        )}
        {error && <p className="form-error" role="alert">{error}</p>}
      </div>
    </main>
  )
}
