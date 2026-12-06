import { EyeSlash } from '@phosphor-icons/react'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { bonusApi } from '../../api/bonus'
import type { DeliveryAddress } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { ListItem, Loader, Note, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

const EMPTY: DeliveryAddress = { city: '', point: '', phone: '', comment: '' }

function Form({ initial }: { initial: DeliveryAddress }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const [form, setForm] = useState(initial)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)
  const set = (key: keyof DeliveryAddress) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value })

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!form.city.trim()) return setError(t('delivery.error.city'))
    setError('')
    setLoading(true)
    try {
      await bonusApi.saveDelivery(groupId, form)
      navigate(`/groups/${groupId}/recipient`, { replace: true })
    } catch (e) {
      setFormError(t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <ScreenHeader title={t('delivery.title')} />
          <Note icon={<EyeSlash size={24} />}>{t('delivery.note')}</Note>
          <div className="form__fields">
            <Input label={t('delivery.city')} value={form.city} onChange={set('city')} error={error} />
            <Input label={t('delivery.point')} placeholder={t('delivery.point.placeholder')} value={form.point} onChange={set('point')} />
            <Input label={t('delivery.phone')} placeholder="+7 700 000 00 00" inputMode="tel" value={form.phone} onChange={set('phone')} />
            <Input label={t('delivery.comment')} placeholder={t('delivery.comment.placeholder')} value={form.comment} onChange={set('comment')} />
          </div>
        </div>
        <div className="stack__actions">
          <Button type="submit" loading={loading}>
            {t('delivery.save')}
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

export function DeliveryAddressPage() {
  const { t } = useI18n()
  const groupId = useGroupId()
  const { data, loading, error, reload } = useAsync(() => bonusApi.getDelivery(groupId).then((a) => a ?? EMPTY), groupId)
  if (error) return <main className="screen"><TopBar fallback={`/groups/${groupId}`} /><p role="alert">{t('common.loadError')}</p><Button onClick={reload}>{t('common.retry')}</Button></main>
  if (loading || !data) {
    return (
      <main className="screen">
        <TopBar fallback={`/groups/${groupId}`} />
        <div className="stack__center">
          <Loader />
        </div>
      </main>
    )
  }
  return <Form initial={data} />
}

/** Экран дарителя: куда отправить (адрес скрыт), отметка об отправке */
export function SendGift() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const { data } = useAsync(() => bonusApi.getRecipientDelivery(groupId), groupId)
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}/recipient`} />
          <ScreenHeader title={t('delivery.send.title')} />
          <ListItem icon={<EyeSlash size={20} />} name="" title={t('delivery.send.hiddenTitle')} subtitle={t('delivery.send.hiddenText')} />
          <div className="list">
            <ListItem name={t('delivery.send.city')} title={t('delivery.send.city')} subtitle={data?.city || '—'} />
            <ListItem name={t('delivery.send.method')} title={t('delivery.send.method')} subtitle={t('delivery.send.pickup')} />
            <ListItem name={t('delivery.send.track')} title={t('delivery.send.track')} subtitle={t('delivery.send.trackHint')} />
          </div>
        </div>
        <p className="title-block__subtitle">{t('delivery.send.unavailable')}</p>
        <Button onClick={() => navigate(`/groups/${groupId}/recipient`)}>{t('delivery.send.back')}</Button>
      </div>
    </main>
  )
}
