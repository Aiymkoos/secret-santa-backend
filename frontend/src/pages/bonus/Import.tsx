import { UsersThree } from '@phosphor-icons/react'
import { useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { bonusApi } from '../../api/bonus'
import { USE_MOCKS } from '../../api/config'
import type { ImportRow } from '../../api/types'
import { generalErrorKey, NetworkError } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { ListItem, Note, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

interface ParsedImport {
  rows: ImportRow[]
  duplicates: number
  errors: number
}

/** Разбор CSV: имя, email, отдел (необязательно). Дубли по email и строки без email считаем отдельно. */
function parseCsv(text: string): ParsedImport {
  const seen = new Set<string>()
  const rows: ImportRow[] = []
  let duplicates = 0
  let errors = 0
  text
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean)
    .forEach((line, index) => {
      const [name = '', email = '', department = ''] = line.split(/[;,\t]/).map((cell) => cell.trim())
      if (index === 0 && !email.includes('@')) return // заголовок
      if (!name || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        errors += 1
        return
      }
      if (seen.has(email.toLowerCase())) {
        duplicates += 1
        return
      }
      seen.add(email.toLowerCase())
      rows.push({ name, email, department })
    })
  return { rows, duplicates, errors }
}

const SAMPLE: ParsedImport = {
  rows: [
    { name: 'Айгерим Нурлан', email: 'aigerim@company.kz', department: 'Продажи' },
    { name: 'Данияр Алиев', email: 'daniyar@company.kz', department: 'Разработка' },
    { name: 'Мадина Серик', email: 'madina@company.kz', department: 'Дизайн' },
  ],
  duplicates: 3,
  errors: 1,
}

export function ImportStart() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const input = useRef<HTMLInputElement>(null)
  const [error, setError] = useState('')

  async function pick(file: File | undefined) {
    if (!file) return
    const parsed = parseCsv(await file.text())
    if (parsed.rows.length === 0) return setError(t('import.error.empty'))
    navigate(`/groups/${groupId}/import/preview`, { state: parsed })
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <ScreenHeader title={t('import.title')} />
          <Note icon={<UsersThree size={24} />}>{t('import.note')}</Note>
          <div className="form__fields">
            <Input label={t('import.file')} value={t('import.file.value')} readOnly />
            <Input label={t('import.columns')} value={t('import.columns.value')} readOnly />
            <Input label={t('import.limit')} value={t('import.limit.value')} readOnly />
          </div>
        </div>
        <div className="stack__actions">
          <Button onClick={() => input.current?.click()}>{t('import.upload')}</Button>
          <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => void pick(e.target.files?.[0])} />
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </main>
  )
}

export function ImportPreview() {
  const { t, tPlural } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const location = useLocation()
  const data = (location.state as ParsedImport | null) ?? (USE_MOCKS ? SAMPLE : { rows: [], duplicates: 0, errors: 0 })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const count = data.rows.length

  async function invite() {
    setLoading(true)
    try {
      await bonusApi.importMembers(groupId, data.rows)
      navigate(`/groups/${groupId}/members`, { replace: true })
    } catch (e) {
      setError(e instanceof Error && !(e instanceof NetworkError) ? e.message : t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}/import`} />
          <ScreenHeader title={t('import.preview.title', { count: tPlural('groups.members', count) })} />
          <ListItem icon={<span className="pool-percent">{count}</span>} name="" title={t('import.preview.found', { count: tPlural('groups.members', count) })} subtitle={t('import.preview.skipped', { dups: data.duplicates, errors: data.errors })} />
          <div className="list">
            {data.rows.map((row) => (
              <ListItem key={row.email} name={row.name} title={row.name} subtitle={[row.email, row.department].filter(Boolean).join(' · ')} />
            ))}
          </div>
        </div>
        <div className="stack__fade">
          <Button onClick={invite} loading={loading}>
            {t('import.preview.invite')}
          </Button>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
    </main>
  )
}
