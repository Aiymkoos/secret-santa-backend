import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import type { Group } from '../../api/types'
import { giftsApi } from '../../api/gifts'
import { Button } from '../../components/ui/Button'
import { EmptyState, ScreenHeader, TopBar, Illustration } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { formatDayMonth } from '../../lib/format'
import { useGroup } from '../groups/helpers'
import { GroupGate } from '../groups/shared'

function useRemaining(iso: string) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 30_000)
    return () => window.clearInterval(id)
  }, [])
  const diff = Math.max(0, new Date(iso).getTime() - now)
  const current = new Date(now)
  const localDate = `${current.getFullYear()}-${String(current.getMonth() + 1).padStart(2, '0')}-${String(current.getDate()).padStart(2, '0')}`
  return { days: Math.floor(diff / 86_400_000), hours: Math.floor(diff / 3_600_000) % 24, minutes: Math.floor(diff / 60_000) % 60, localDate }
}

function Body({ group }: { group: Group }) {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const base = `/groups/${group.id}`
  const left = useRemaining(group.gift_date)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const revealDay = group.status === 'gift_day'
  const canPublish = group.is_organizer && group.status === 'drawn' && group.gift_date <= left.localDate
  const two = (n: number) => String(n).padStart(2, '0')

  async function publish() {
    setBusy(true)
    try {
      await giftsApi.publishReveal(group.id)
      navigate(`${base}/reveal/list`, { replace: true })
    } catch {
      setError('Не удалось открыть пары. Проверьте дату вручения и попробуйте снова.')
      setBusy(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={base} />
          <ScreenHeader title={t('reveal.title')} />
        </div>
        <div className="stack__center" style={{ gap: 32 }}>
          {revealDay || canPublish ? (
            <EmptyState art={<Illustration name="reveal-day" />} title={t('reveal.day.title')} text={t('reveal.day.text')} />
          ) : (
            <>
              <EmptyState art={<Illustration name="reveal-waiting" />} title={t('reveal.waiting.title', { date: formatDayMonth(group.gift_date, lang) })} text={t('reveal.waiting.text')} />
              <div className="countdown" role="timer">
                {[
                  [String(left.days), t('reveal.countdown.days')],
                  [two(left.hours), t('reveal.countdown.hours')],
                  [two(left.minutes), t('reveal.countdown.minutes')],
                ].map(([value, label]) => (
                  <div key={label} className="countdown__cell">
                    <span className="countdown__value">{value}</span>
                    <span className="countdown__label">{label}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
        <div className="stack__actions">
          {revealDay ? (
            <Button onClick={() => navigate(`${base}/reveal/list`)}>{t('reveal.day.button')}</Button>
          ) : canPublish ? (
            <Button onClick={publish} loading={busy}>Открыть пары участникам</Button>
          ) : (
            <p className="title-block__subtitle">В день вручения организатор откроет пары.</p>
          )}
          {error && <p className="form-error" role="alert">{error}</p>}
        </div>
      </div>
    </main>
  )
}

export default function Reveal() {
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  return <Body group={state.data} />
}
