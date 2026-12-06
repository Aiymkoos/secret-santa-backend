import { Prohibit } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { drawApi } from '../../api/draw'
import { USE_MOCKS } from '../../api/config'
import type { ExclusionPair, Group } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { ListItem, Loader, TitleBlock, TopBar } from '../../components/ui/kit'
import { Select } from '../../components/ui/Select'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { GroupGate } from '../groups/shared'
import { useGroup } from '../groups/helpers'

function Editor({ group, initial }: { group: Group; initial: ExclusionPair[] }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [pairs, setPairs] = useState(initial)
  const [adding, setAdding] = useState(false)
  const [a, setA] = useState(group.members[0]?.id ?? 0)
  const [b, setB] = useState(group.members[1]?.id ?? 0)
  const [reason, setReason] = useState('')
  const [pairError, setPairError] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const name = (id: number) => group.members.find((m) => m.id === id)?.name ?? '?'
  const options = group.members.map((m) => ({ value: m.id, label: m.name }))

  function addPair() {
    if (a === b) return setPairError(t('exclusions.error.same'))
    if (pairs.some((p) => (p.a === a && p.b === b) || (p.a === b && p.b === a))) return setPairError(t('exclusions.error.exists'))
    if (!USE_MOCKS && reason.trim()) return setPairError('Причина пока не сохраняется. Оставьте поле пустым.')
    setPairs([...pairs, { id: Date.now(), a, b, reason: reason.trim() }])
    setAdding(false)
    setReason('')
    setPairError('')
  }

  async function save() {
    setSaving(true)
    try {
      await drawApi.saveExclusions(group.id, pairs)
      navigate(`/groups/${group.id}/draw`, { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      setSaving(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${group.id}/draw`} />
          <TitleBlock title={t('exclusions.title')} subtitle={t('exclusions.subtitle')} />
          <div className="list" style={{ gap: 16 }}>
            {pairs.map((p) => (
              <ListItem
                key={p.id}
                icon={<Prohibit size={20} />}
                name=""
                title={t('exclusions.pair', { a: name(p.a), b: name(p.b) })}
                subtitle={p.reason || undefined}
                action={{ label: t('exclusions.remove'), onClick: () => setPairs(pairs.filter((x) => x.id !== p.id)) }}
              />
            ))}
            <Button variant="secondary" size="m" onClick={() => setAdding(true)}>
              {t('exclusions.add')}
            </Button>
          </div>
        </div>
        <div className="stack__actions">
          <Button onClick={save} loading={saving}>
            {t('common.save')}
          </Button>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
      {adding && (
        <div className="scrim">
          <div className="modal">
            <h2 className="modal__title">{t('exclusions.add.title')}</h2>
            <div className="form__fields">
              <Select label={t('exclusions.first')} options={options} value={a} onChange={(e) => setA(Number(e.target.value))} />
              <Select label={t('exclusions.second')} options={options} value={b} onChange={(e) => setB(Number(e.target.value))} />
              <Input label={t('exclusions.reason')} placeholder={t('exclusions.reason.placeholder')} value={reason} onChange={(e) => setReason(e.target.value)} error={pairError} />
            </div>
            <div className="modal__actions">
              <Button onClick={addPair}>{t('exclusions.add.confirm')}</Button>
              <Button variant="secondary" onClick={() => setAdding(false)}>
                {t('common.cancel')}
              </Button>
            </div>
          </div>
        </div>
      )}
    </main>
  )
}

export default function Exclusions() {
  const state = useGroup()
  const list = useAsync(() => drawApi.listExclusions(state.id), state.id)
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  if (!list.data) {
    return (
      <main className="screen">
        <TopBar fallback={`/groups/${state.id}/draw`} />
        <div className="stack__center">
          <Loader />
        </div>
      </main>
    )
  }
  return <Editor group={state.data} initial={list.data} />
}
