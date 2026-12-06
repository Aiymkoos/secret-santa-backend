import { Prohibit, ShieldCheck, Gift, Scales, User } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { drawApi } from '../../api/draw'
import { ApiError } from '../../auth/errors'
import type { DrawPreview, Group } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { EmptyState, ListItem, Modal, Note, ScreenHeader, SettingsGroup, TitleBlock, TopBar, Illustration } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatDayMonthShort } from '../../lib/format'
import { GroupGate } from '../groups/shared'
import { useGroup } from '../groups/helpers'

type Phase = 'summary' | 'confirm' | 'running' | 'done' | 'incomplete' | 'impossible'

function Flow({ group }: { group: Group }) {
  const { t, tPlural, lang } = useI18n()
  const navigate = useNavigate()
  const base = `/groups/${group.id}`
  const [phase, setPhase] = useState<Phase>('summary')
  const [preview, setPreview] = useState<DrawPreview | null>(null)
  const [checking, setChecking] = useState(false)
  const [error, setError] = useState('')
  const [reminded, setReminded] = useState(false)
  const exclusions = useAsync(() => drawApi.listExclusions(group.id), group.id)
  const total = group.members.length
  const filled = group.members.filter((m) => m.wishlist_count > 0).length

  async function start() {
    setChecking(true)
    setError('')
    try {
      const result = await drawApi.preview(group.id)
      setPreview(result)
      setPhase(result.conflicts.length > 0 ? 'impossible' : result.missing.length > 0 ? 'incomplete' : 'confirm')
    } catch {
      setError(t('draw.error'))
    } finally {
      setChecking(false)
    }
  }

  async function run() {
    setPhase('running')
    try {
      await drawApi.run(group.id)
      setPhase('done')
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        const result = await drawApi.preview(group.id)
        setPreview(result)
        setPhase('impossible')
      } else {
        setError(t('draw.error'))
        setPhase('summary')
      }
    }
  }

  async function remind() {
    try {
      await drawApi.remind(group.id)
      setReminded(true)
    } catch {
      setError('Напоминание пока не отправлено.')
    }
  }

  if (phase === 'running') {
    return (
      <main className="screen">
        <div className="stack__center" style={{ gap: 12 }}>
          <EmptyState art={<Illustration name="draw-running" />} title={t('draw.running')} />
        </div>
      </main>
    )
  }

  if (phase === 'done') {
    return (
      <main className="screen">
        <div className="stack">
          <div className="stack__center" style={{ gap: 24 }}>
            <EmptyState art={<Illustration name="draw-done" />} title={t('draw.done.title')} text={t('draw.done.text')} />
            <Note icon={<ShieldCheck size={24} />}>{t('draw.done.note')}</Note>
          </div>
          <Button onClick={() => navigate(base, { replace: true })}>{t('draw.done.toGroup')}</Button>
        </div>
      </main>
    )
  }

  if (phase === 'impossible' && preview) {
    return (
      <main className="screen">
        <div className="stack">
          <TopBar fallback={base} />
          <ScreenHeader title={t('draw.title')} />
          <div className="stack__grow" style={{ justifyContent: 'center' }}>
            <EmptyState art={<Illustration name="draw-impossible" />} title={t('draw.impossible.title')} text={t('draw.impossible.text')} />
            <SettingsGroup
              label=""
              rows={preview.conflicts.map((c) => ({ icon: <User size={16} />, title: c.member.name, value: tPlural('draw.impossible.count', c.count, { count: c.count }) }))}
            />
          </div>
          <div className="stack__actions">
            <Button onClick={() => navigate(`${base}/draw/exclusions`)}>{t('draw.impossible.edit')}</Button>
            <Button variant="secondary" onClick={() => navigate(`${base}/invite`)}>
              {t('draw.impossible.invite')}
            </Button>
          </div>
        </div>
      </main>
    )
  }

  if (phase === 'incomplete' && preview) {
    return (
      <main className="screen">
        <div className="stack">
          <TopBar fallback={base} />
          <ScreenHeader title={t('draw.title')} />
          <div className="stack__grow" style={{ justifyContent: 'center' }}>
            <EmptyState art={<Illustration name="draw-incomplete" />} title={t('draw.incomplete.title')} text={t('draw.incomplete.text', { missing: preview.missing.length, total })} />
            <div className="list">
              {preview.missing.map((m) => (
                <ListItem key={m.id} name={m.name} title={m.name} subtitle={t('draw.incomplete.noWishlist')} action={{ label: t('draw.incomplete.remind'), onClick: remind }} />
              ))}
            </div>
            {reminded && <p className="form-error" style={{ color: 'var(--text-sub-500)' }}>{t('draw.incomplete.reminded')}</p>}
            {error && <p className="form-error" role="alert">{error}</p>}
          </div>
          <div className="stack__actions">
            <Button onClick={remind}>{t('draw.incomplete.remindAll')}</Button>
            <Button variant="secondary" onClick={() => setPhase('confirm')}>
              {t('draw.incomplete.startAnyway')}
            </Button>
          </div>
        </div>
      </main>
    )
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={base} />
          <TitleBlock title={t('draw.title')} subtitle={t('draw.subtitle')} />
          <SettingsGroup
            label={t('draw.summary')}
            rows={[
              { icon: <User size={16} />, title: t('draw.summary.members'), value: String(total) },
              { icon: <Gift size={16} />, title: t('draw.summary.wishlists'), value: t('group.progress.value', { done: filled, total }) },
              { icon: <Scales size={16} />, title: t('draw.summary.date'), value: formatDayMonthShort(group.gift_date, lang) },
            ]}
          />
          <ListItem
            icon={<Prohibit size={20} />}
            name=""
            title={t('draw.exclusions')}
            subtitle={t('draw.exclusions.sub', { count: exclusions.data?.length ?? 0 })}
            chevron
            onClick={() => navigate(`${base}/draw/exclusions`)}
          />
        </div>
        <div className="stack__actions">
          <Button onClick={start} loading={checking}>
            {t('draw.start')}
          </Button>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
      {phase === 'confirm' && <Modal title={t('draw.confirm.title')} text={t('draw.confirm.text')} confirmLabel={t('draw.confirm.ok')} onConfirm={run} onCancel={() => setPhase('summary')} />}
    </main>
  )
}

export default function DrawFlow() {
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  return <Flow group={state.data} />
}
