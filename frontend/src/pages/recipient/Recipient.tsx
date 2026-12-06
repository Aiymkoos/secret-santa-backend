import { CalendarBlank, Gift } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { giftsApi } from '../../api/gifts'
import type { Group } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Avatar, EmptyState, Modal, ScreenHeader, SettingsGroup, TopBar, Illustration } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { formatDayMonthShort, formatMoney } from '../../lib/format'
import { useGroup } from '../groups/helpers'
import { GroupGate } from '../groups/shared'

function Card({ group, confirm }: { group: Group; confirm: boolean }) {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const base = `/groups/${group.id}`
  const recipient = group.recipient
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  if (!recipient) {
    return (
      <main className="screen">
        <div className="stack">
          <div className="stack__grow">
            <TopBar fallback={base} />
            <ScreenHeader title={t('recipient.title')} />
          </div>
          <div className="stack__center">
            <EmptyState art={<Illustration name="recipient-pending" />} title={t('recipient.pending.title')} text={t('recipient.pending.text')} />
          </div>
        </div>
      </main>
    )
  }

  async function bought() {
    setLoading(true)
    try {
      await giftsApi.markBought(group.id)
      navigate(base, { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      setLoading(false)
      navigate(`${base}/recipient`, { replace: true })
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <div className="recipient-top">
            <TopBar fallback={base} />
            <p className="recipient-label">{t('recipient.label')}</p>
            <h1 className="screen-header__title">{t('recipient.title')}</h1>
          </div>
          <div className="recipient">
            <Avatar name={recipient.name} size={72} src={recipient.avatar_url} />
            <p className="recipient__name">{recipient.name}</p>
            <p className="recipient__sub">{t('recipient.santa')}</p>
          </div>
          <SettingsGroup
            label={t('recipient.exchange')}
            rows={[
              { icon: <Gift size={16} />, title: t('recipient.budget'), value: group.budget != null ? t('recipient.budget.upTo', { amount: formatMoney(group.budget, lang) }) : '—' },
              { icon: <CalendarBlank size={16} />, title: t('recipient.date'), value: formatDayMonthShort(group.gift_date, lang) },
            ]}
          />
          <div className="stack__actions">
            <Button variant="secondary" size="m" onClick={() => navigate(`${base}/recipient/wishlist`)}>
              {t('recipient.wishlist')}
            </Button>
            <Button variant="secondary" size="m" onClick={() => navigate(`${base}/chat`)}>
              {t('recipient.chat')}
            </Button>
            <Button variant="secondary" size="m" onClick={() => navigate(`${base}/ideas`)}>
              {t('ideas.title')}
            </Button>
            <Button variant="secondary" size="m" onClick={() => navigate(`${base}/delivery/send`)}>
              {t('delivery.send.title')}
            </Button>
          </div>
        </div>
        <div className="stack__actions">
          <Button onClick={() => navigate(`${base}/recipient/bought`)} disabled={group.my_gift_bought}>
            {group.my_gift_bought ? t('recipient.bought.done') : t('recipient.bought')}
          </Button>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
      {confirm && !group.my_gift_bought && (
        <Modal title={t('modal.bought.title')} text={t('modal.bought.text')} confirmLabel={t('modal.bought.confirm')} cancelLabel={t('modal.bought.cancel')} loading={loading} onConfirm={bought} onCancel={() => navigate(`${base}/recipient`, { replace: true })} />
      )}
    </main>
  )
}

export function RecipientCard({ confirm = false }: { confirm?: boolean }) {
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  return <Card group={state.data} confirm={confirm} />
}
