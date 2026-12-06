import { forwardRef, useId, useState, type InputHTMLAttributes, type ReactNode } from 'react'
import { useI18n } from '../../i18n'
import { EyeIcon, EyeOffIcon } from '../icons'
import './ui.css'

interface InputProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'id'> {
  label: string
  /** Текст или узел ошибки под полем. Если задан — поле подсвечивается красным. */
  error?: ReactNode
  /** Нейтральная подсказка под полем (например «Забыли пароль?»). */
  hint?: ReactNode
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, error, hint, type = 'text', className, ...rest },
  ref,
) {
  const id = useId()
  const helperId = `${id}-helper`
  const { t } = useI18n()
  const [revealed, setRevealed] = useState(false)
  const isPassword = type === 'password'
  const hasHelper = Boolean(error || hint)

  return (
    <div className={['field', error ? 'field--error' : '', className].filter(Boolean).join(' ')}>
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      <div className="field__control">
        <input
          ref={ref}
          id={id}
          className="field__input"
          type={isPassword && revealed ? 'text' : type}
          aria-invalid={error ? true : undefined}
          aria-describedby={hasHelper ? helperId : undefined}
          {...rest}
        />
        {isPassword && (
          <button
            type="button"
            className="field__action"
            onClick={() => setRevealed((v) => !v)}
            aria-label={revealed ? t('field.password.hide') : t('field.password.show')}
            aria-pressed={revealed}
          >
            {revealed ? <EyeOffIcon /> : <EyeIcon />}
          </button>
        )}
      </div>
      {hasHelper && (
        <p id={helperId} className={['field__helper', error ? 'field__helper--error' : ''].filter(Boolean).join(' ')} role={error ? 'alert' : undefined}>
          {error ?? hint}
        </p>
      )}
    </div>
  )
})
