import { useI18n } from '../../i18n'
import './ui.css'

export function DividerOr() {
  const { t } = useI18n()
  return <div className="divider-or">{t('auth.or')}</div>
}
