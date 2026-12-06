import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button'
import { EmptyState, Loader, Illustration } from '../../components/ui/kit'
import { useI18n } from '../../i18n'

const SUPPORT_URL = (import.meta.env.VITE_SUPPORT_URL as string | undefined) || 'mailto:support@example.com'

function StateScreen({ art, title, text, children }: { art?: ReactNode; title: string; text?: string; children?: ReactNode }) {
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__center">
          <EmptyState art={art} title={title} text={text} />
        </div>
        {children && <div className="stack__actions">{children}</div>}
      </div>
    </main>
  )
}

/** Нет сети. Показывается вместо экрана, когда запрос упал с NetworkError. */
export function NoNetwork({ onRetry }: { onRetry?: () => void }) {
  const { t } = useI18n()
  return (
    <StateScreen art={<Illustration name="offline" />} title={t('system.offline.title')} text={t('system.offline.text')}>
      <Button onClick={onRetry ?? (() => window.location.reload())}>{t('common.retry')}</Button>
    </StateScreen>
  )
}

/** Ошибка сервера (5xx и всё неожиданное). */
export function ServerError({ onRetry }: { onRetry?: () => void }) {
  const { t } = useI18n()
  return (
    <StateScreen art={<Illustration name="server-error" />} title={t('system.server.title')} text={t('system.server.text')}>
      <Button onClick={onRetry ?? (() => window.location.reload())}>{t('common.retry')}</Button>
      <Button variant="ghost" onClick={() => window.open(SUPPORT_URL, '_blank', 'noopener')}>
        {t('system.support')}
      </Button>
    </StateScreen>
  )
}

export function LoadingScreen() {
  const { t } = useI18n()
  return (
    <main className="screen">
      <div className="stack__center" style={{ gap: 24 }}>
        <Illustration name="loading" />
        <h2 className="empty__title">{t('system.loading')}</h2>
        <Loader />
      </div>
    </main>
  )
}

export const OfflinePage = () => <NoNetwork />
export const ServerErrorPage = () => <ServerError />
