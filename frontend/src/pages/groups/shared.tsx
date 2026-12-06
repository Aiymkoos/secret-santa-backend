import type { ReactNode } from 'react'
import type { Group } from '../../api/types'
import { CalendarIcon, CrownIcon } from '../../components/icons'
import { Button } from '../../components/ui/Button'
import { Loader, TopBar } from '../../components/ui/kit'
import type { AsyncState } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatDayMonth, formatMoney } from '../../lib/format'
import { Coins } from '@phosphor-icons/react'
import { ApiError, NetworkError } from '../../auth/errors'
import { NoNetwork, ServerError } from '../system/States'

/** Мета-строки группы: организатор, дата обмена, бюджет */
export function GroupMeta({ group }: { group: Group }) {
  const { t, lang } = useI18n()
  return (
    <ul className="meta-list">
      {group.organizer_name && <li>
        <CrownIcon />
        {t('group.organizer', { name: group.organizer_name })}
      </li>}
      <li>
        <CalendarIcon />
        {t('invite.exchange', { date: formatDayMonth(group.gift_date, lang) })}
      </li>
      {group.budget != null && (
        <li>
          <Coins size={16} />
          {t('group.budget', { amount: formatMoney(group.budget, lang) })}
        </li>
      )}
    </ul>
  )
}

/** Состояние загрузки/ошибки для экранов с данными группы. Возвращает null, когда группа готова. */
export function GroupGate({ state, back }: { state: AsyncState<Group>; back?: string }): ReactNode {
  const { t } = useI18n()
  if (state.data) return null
  if (state.error instanceof NetworkError) return <NoNetwork onRetry={state.reload} />
  if (state.error instanceof ApiError && state.error.status >= 500) return <ServerError onRetry={state.reload} />
  return (
    <main className="screen">
      <TopBar fallback={back ?? '/groups'} />
      <div className="stack__center">
        {state.loading ? (
          <Loader />
        ) : (
          <div className="empty">
            <h2 className="empty__title">{t('group.notFound')}</h2>
            <p className="empty__text">{t('common.loadError')}</p>
            <Button variant="secondary" onClick={state.reload}>
              {t('common.retry')}
            </Button>
          </div>
        )}
      </div>
    </main>
  )
}
