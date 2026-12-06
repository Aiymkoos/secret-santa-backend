import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { groupsApi } from '../../api/groups'
import type { Group, GroupPayload } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { TitleBlock, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { dmyToIso, isoToDmy, localIsoDate, maskDate } from '../../lib/format'
import { GroupGate } from './shared'
import { useGroup } from './helpers'

interface Props {
  group?: Group
}

function Form({ group }: Props) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const editing = Boolean(group)

  const [name, setName] = useState(group?.name ?? '')
  const [drawDate, setDrawDate] = useState(group ? isoToDmy(group.draw_date) : '')
  const [giftDate, setGiftDate] = useState(group ? isoToDmy(group.gift_date) : '')
  const [budget, setBudget] = useState(group?.budget != null ? String(group.budget) : '')
  const [description, setDescription] = useState(group?.description ?? '')
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    const found: Record<string, string> = {}
    if (!name.trim()) found.name = t('groupForm.error.name')
    const draw = dmyToIso(drawDate)
    const gift = dmyToIso(giftDate)
    if (!draw) found.drawDate = t('groupForm.error.date')
    else if ((!group || draw !== group.draw_date) && draw <= localIsoDate()) found.drawDate = t('groupForm.error.drawPast')
    if (!gift) found.giftDate = t('groupForm.error.date')
    else if (draw && gift < draw) found.giftDate = t('groupForm.error.dates')
    const digits = budget.replace(/\s/g, '')
    if (digits && (!/^\d+$/.test(digits) || Number(digits) > 100_000_000)) found.budget = t('groupForm.error.budget')
    setErrors(found)
    if (Object.keys(found).length > 0 || !draw || !gift) return

    const payload: GroupPayload = {
      name: name.trim(),
      draw_date: draw,
      gift_date: gift,
      budget: digits ? Number(digits) : null,
      description: description.trim(),
    }
    setLoading(true)
    setFormError('')
    try {
      if (group) {
        await groupsApi.update(group.id, payload)
        navigate(`/groups/${group.id}`, { replace: true })
      } else {
        const created = await groupsApi.create(payload)
        navigate(`/groups/${created.id}/invite`, { replace: true })
      }
    } catch (e) {
      setFormError(t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback="/groups" />
          {editing ? (
            <TitleBlock title={t('groupForm.editTitle')} subtitle={t('groupForm.editHint')} />
          ) : (
            <TitleBlock title={t('groupForm.createTitle')} />
          )}
          <div className="form__fields">
            <Input label={t('groupForm.name')} placeholder={t('groupForm.name.placeholder')} value={name} onChange={(e) => setName(e.target.value)} error={errors.name} />
            <Input
              label={t('groupForm.drawDate')}
              placeholder={t('groupForm.date.placeholder')}
              inputMode="numeric"
              value={drawDate}
              onChange={(e) => setDrawDate(maskDate(e.target.value))}
              error={errors.drawDate}
            />
            <Input
              label={t('groupForm.giftDate')}
              placeholder={t('groupForm.date.placeholder')}
              inputMode="numeric"
              value={giftDate}
              onChange={(e) => setGiftDate(maskDate(e.target.value))}
              error={errors.giftDate}
            />
            <Input label={t('groupForm.budget')} placeholder={t('groupForm.budget.placeholder')} inputMode="numeric" value={budget} onChange={(e) => setBudget(e.target.value)} error={errors.budget} />
            <Input label={t('groupForm.description')} placeholder={t('groupForm.description.placeholder')} value={description} onChange={(e) => setDescription(e.target.value)} error={errors.description} />
          </div>
        </div>
        <div className="stack__actions">
          <Button type="submit" loading={loading}>
            {editing ? t('common.save') : t('groups.create')}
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

export function CreateGroup() {
  return <Form />
}

export function EditGroup() {
  const state = useGroup()
  const gate = GroupGate({ state, back: '/groups' })
  if (gate) return gate
  return <Form group={state.data!} />
}
