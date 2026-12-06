import { BackButton } from '../components/ui/BackButton'
import { useI18n } from '../i18n'
import type { MessageKey } from '../i18n/ru'

/** Временная заглушка для экранов, которые ещё не сверстаны. */
export default function Stub({ titleKey }: { titleKey: MessageKey }) {
  const { t } = useI18n()
  return (
    <main className="screen">
      <div>
        <BackButton />
      </div>
      <div className="stub">
        <h1 className="title title--h2">{t(titleKey)}</h1>
        <p className="subtitle">{t('soon')}</p>
      </div>
    </main>
  )
}
