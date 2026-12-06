import type { ButtonHTMLAttributes, ReactNode } from 'react'
import './ui.css'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost'
  icon?: ReactNode
  loading?: boolean
  size?: 'l' | 'm'
}

export function Button({
  variant = 'primary',
  icon,
  loading = false,
  size = 'l',
  disabled,
  children,
  className,
  type = 'button',
  ...rest
}: ButtonProps) {
  const classes = ['btn', `btn--${variant}`, size === 'm' ? 'btn--sm' : '', className].filter(Boolean).join(' ')
  return (
    <button type={type} className={classes} disabled={disabled || loading} aria-busy={loading} {...rest}>
      {loading ? <span className="btn__spinner" aria-hidden="true" /> : icon && <span className="btn__icon">{icon}</span>}
      <span>{children}</span>
    </button>
  )
}
