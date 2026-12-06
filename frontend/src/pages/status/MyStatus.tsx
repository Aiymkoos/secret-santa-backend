import { Check } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { giftsApi } from '../../api/gifts'
import type { Group } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { ListItem, Modal, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { formatDayMonthShort, localIsoDate } from '../../lib/format'
import { useGroup } from '../groups/helpers'
import { GroupGate } from '../groups/shared'

interface Step {
  title: string
  note: string
  done: boolean
}

function Body({ group, confirm }: { group: Group; confirm: boolean }) {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const base = `/groups/${group.id}`
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const revealed = group.status === 'gift_day'
  const giftDay = revealed || (group.status === 'drawn' && group.gift_date <= localIsoDate())
  const bought = Boolean(group.my_gift_bought) || revealed
  const received = Boolean(group.my_gift_received)
  const date = (iso: string) => formatDayMonthShort(iso, lang)

  const steps: Step[] = [
    { title: t('status.step.drawn'), note: date(group.draw_date), done: group.status !== 'collecting' },
    { title: t('status.step.bought'), note: bought ? date(group.draw_date) : t('status.step.later'), done: bought },
    { title: t('status.step.given'), note: date(group.gift_date), done: giftDay },
    { title: t('status.step.confirm'), note: received ? date(group.gift_date) : t('status.step.waiting'), done: received },
  ]

  async function receive() {
    setLoading(true)
    try {
      await giftsApi.markReceived(group.id)
      navigate(`${base}/status`, { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      navigate(`${base}/status`, { replace: true })
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={base} />
          <ScreenHeader title={t('status.title')} />
          <div className="list">
            <ListItem name={group.recipient?.name ?? '?'} title={t('status.yourGift')} subtitle={group.recipient?.name} trailing={bought ? t('status.bought') : t('status.notYet')} />
            <ListItem name={t('status.toYou')} title={t('status.toYou')} subtitle={t('status.fromSanta')} trailing={received ? t('status.received') : t('status.waitingShort')} />
          </div>
          <ol className="timeline">
            {steps.map((step, i) => (
              <li key={step.title} className="timeline__step">
                <span className="timeline__rail">
                  <span className={`timeline__dot ${step.done ? 'timeline__dot--done' : ''}`}>{step.done && <Check size={12} weight="bold" />}</span>
                  {i < steps.length - 1 && <span className="timeline__line" />}
                </span>
                <span className="timeline__text">
                  <span className="timeline__title">{step.title}</span>
                  <span className="timeline__note">{step.note}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>
        <div className="stack__actions">
          {giftDay && !received && <Button onClick={() => navigate(`${base}/status/confirm`)}>{t('status.confirm')}</Button>}
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
      {confirm && !received && (
        <Modal title={t('modal.received.title')} text={t('modal.received.text')} confirmLabel={t('modal.received.confirm')} loading={loading} onConfirm={receive} onCancel={() => navigate(`${base}/status`, { replace: true })} />
      )}
    </main>
  )
}

export default function MyStatus({ confirm = false }: { confirm?: boolean }) {
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  return <Body group={state.data} confirm={confirm} />
}
