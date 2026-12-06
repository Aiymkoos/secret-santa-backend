import { Sparkle } from '@phosphor-icons/react'
import { useCallback, useState } from 'react'
import { bonusApi } from '../../api/bonus'
import { ApiError } from '../../api/http'
import { Button } from '../../components/ui/Button'
import { ListItem, ScreenHeader, TopBar, EmptyState, Illustration } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatMoney } from '../../lib/format'
import { useGroup, useGroupId } from '../groups/helpers'

export default function Ideas() {
  const { t, lang } = useI18n()
  const groupId = useGroupId()
  const group = useGroup()
  const [round, setRound] = useState(0)
  const load = useCallback(() => bonusApi.ideas(groupId), [groupId])
  const { data, loading, error, reload } = useAsync(load, `${groupId}:${round}`)
  const budget = group.data?.budget

  return (
    <main className="screen">
      <div className="stack">
        {loading || error != null ? (
          <>
            <TopBar fallback={`/groups/${groupId}/recipient`} />
            <div className="stack__center">
              {loading ? (
                <EmptyState art={<Illustration name="ai-loading" />} title={t('ideas.loading')} />
              ) : (
                <>
                  <p className="form-error" role="alert">
                    {error instanceof ApiError && error.status === 503
                      ? 'ИИ-подсказки сейчас недоступны: на сервере не подключён ключ ИИ-сервиса.'
                      : error instanceof ApiError && error.status === 429
                        ? 'Слишком много запросов подсказок. Попробуйте позже.'
                        : t('common.loadError')}
                  </p>
                  <Button variant="secondary" onClick={reload}>
                    {t('common.retry')}
                  </Button>
                </>
              )}
            </div>
          </>
        ) : (
          <>
            <div className="stack__grow">
              <TopBar fallback={`/groups/${groupId}/recipient`} />
              <ScreenHeader title={t('ideas.title')} />
              <ListItem icon={<Sparkle size={20} weight="fill" />} name="" title={t('ideas.basis')} subtitle={budget != null ? t('ideas.basis.text', { amount: formatMoney(budget, lang) }) : undefined} />
              <div className="list">
                {(data ?? []).map((idea, i) => (
                  <ListItem
                    key={idea.id}
                    name={String(i + 1)}
                    title={idea.title}
                    subtitle={[t('ideas.priceUpTo', { price: formatMoney(idea.price, lang) }), idea.note].filter(Boolean).join(' · ')}
                  />
                ))}
              </div>
            </div>
            <Button onClick={() => setRound((n) => n + 1)}>{t('ideas.more')}</Button>
          </>
        )}
      </div>
    </main>
  )
}
