import { useNavigate } from 'react-router-dom'
import { useI18n } from '../../i18n'
import { CaretLeftIcon } from '../icons'
import './ui.css'

/** Круглая кнопка «назад». Если истории нет (открыли по прямой ссылке) — идём на `fallback`. */
export function BackButton({ fallback = '/' }: { fallback?: string }) {
  const navigate = useNavigate()
  const { t } = useI18n()

  function goBack() {
    if (window.history.length > 1) navigate(-1)
    else navigate(fallback, { replace: true })
  }

  return (
    <button type="button" className="back-btn" onClick={goBack} aria-label={t('common.back')}>
      <CaretLeftIcon />
    </button>
  )
}
