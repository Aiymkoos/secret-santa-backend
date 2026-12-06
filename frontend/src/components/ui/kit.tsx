import type { ReactNode } from 'react'
import { Check, CaretRight } from '@phosphor-icons/react'
import { firstLetter } from '../../lib/format'
import { BackButton } from './BackButton'
import { Button } from './Button'
import { useI18n } from '../../i18n'
import './kit.css'

/** Круглая кнопка-иконка 44px (Action из Figma) */
export function IconButton({ label, onClick, children }: { label: string; onClick?: () => void; children: ReactNode }) {
  return (
    <button type="button" className="icon-btn" aria-label={label} onClick={onClick}>
      {children}
    </button>
  )
}

/** Верхняя панель: назад слева, действие справа */
export function TopBar({ right, fallback }: { right?: ReactNode; fallback?: string }) {
  return (
    <div className="topbar">
      <BackButton fallback={fallback} />
      {right}
    </div>
  )
}

/** Заголовок экрана + необязательная кнопка справа (Header из Figma) */
export function ScreenHeader({ title, action, large }: { title: string; action?: ReactNode; large?: boolean }) {
  return (
    <div className="screen-header">
      <h1 className={['screen-header__title', large ? 'screen-header__title--large' : ''].filter(Boolean).join(' ')}>{title}</h1>
      {action}
    </div>
  )
}

/** Заголовок + подзаголовок слева (Title block из Figma) */
export function TitleBlock({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="title-block">
      <h1 className="screen-header__title">{title}</h1>
      {subtitle && <p className="title-block__subtitle">{subtitle}</p>}
    </div>
  )
}

export function Avatar({ name, size = 40, src }: { name: string; size?: number; src?: string | null }) {
  return (
    <span className="avatar" style={{ width: size, height: size, fontSize: size >= 40 ? 16 : 12 }} aria-hidden="true">
      {src ? <img className="avatar__img" src={src} alt="" /> : firstLetter(name)}
    </span>
  )
}

interface ListItemProps {
  name: string
  /** Фото вместо буквы */
  avatar?: string | null
  /** Иконка вместо аватара-буквы */
  icon?: ReactNode
  /** Текстовая кнопка справа («Убрать», «Напомнить») */
  action?: { label: string; onClick: () => void }
  title: string
  subtitle?: string
  /** Текст справа */
  trailing?: string
  chevron?: boolean
  onClick?: () => void
}

/** Карточка списка: аватар-буква, название, подпись, справа шеврон или короткий статус */
export function ListItem({ name, avatar, icon, action, title, subtitle, trailing, chevron, onClick }: ListItemProps) {
  const Tag = onClick ? 'button' : 'div'
  return (
    <Tag className="list-item" {...(onClick ? { type: 'button', onClick } : {})}>
      {icon ? <span className="list-item__icon">{icon}</span> : <Avatar name={name} src={avatar} />}
      <span className="list-item__text">
        <span className="list-item__title">{title}</span>
        {subtitle && <span className="list-item__sub">{subtitle}</span>}
      </span>
      {trailing && <span className="list-item__trailing">{trailing}</span>}
      {action && (
        <button type="button" className="list-item__action" onClick={action.onClick}>
          {action.label}
        </button>
      )}
      {chevron && <CaretRight size={16} className="list-item__chevron" />}
    </Tag>
  )
}

export function SectionLabel({ children }: { children: ReactNode }) {
  return <p className="section-label">{children}</p>
}

export function Progress({ label, done, total }: { label: string; done: number; total: number }) {
  const { t } = useI18n()
  const percent = total > 0 ? Math.min(100, Math.round((done / total) * 100)) : 0
  return (
    <div className="progress">
      <div className="progress__row">
        <span>{label}</span>
        <span>{t('group.progress.value', { done, total })}</span>
      </div>
      <div className="progress__bar" role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done}>
        <div className="progress__fill" style={{ width: `${percent}%` }} />
      </div>
    </div>
  )
}

export interface SettingsRowData {
  icon?: ReactNode
  title: string
  value?: string
  danger?: boolean
  /** Переключатель справа */
  toggle?: { checked: boolean; onChange: (value: boolean) => void }
  /** Галочка справа (выбор из списка) */
  selected?: boolean
  onClick?: () => void
}

/** Группа настроек: подпись + карточка со строками */
export function SettingsGroup({ label, rows }: { label: string; rows: SettingsRowData[] }) {
  return (
    <section className="settings-group">
      <p className="settings-group__label">{label}</p>
      <div className="settings-group__card">
        {rows.map((row) => {
          const Tag = row.onClick || row.toggle ? 'button' : 'div'
          const click = row.toggle ? () => row.toggle?.onChange(!row.toggle.checked) : row.onClick
          return (
            <Tag
              key={row.title}
              className={['settings-row', row.danger ? 'settings-row--danger' : ''].filter(Boolean).join(' ')}
              {...(click ? { type: 'button', onClick: click } : {})}
              {...(row.toggle ? { role: 'switch', 'aria-checked': row.toggle.checked } : {})}
            >
              {row.icon && <span className="settings-row__tile">{row.icon}</span>}
              <span className="settings-row__title">{row.title}</span>
              {row.value && <span className="settings-row__value">{row.value}</span>}
              {row.toggle && <span className={`switch ${row.toggle.checked ? 'switch--on' : ''}`} aria-hidden="true" />}
              {row.selected === true && <Check size={20} weight="bold" className="settings-row__check" />}
              {row.onClick && !row.danger && row.selected === undefined && <CaretRight size={16} className="list-item__chevron" />}
            </Tag>
          )
        })}
      </div>
    </section>
  )
}

interface ModalProps {
  title: string
  text: string
  confirmLabel: string
  danger?: boolean
  loading?: boolean
  cancelLabel?: string
  children?: ReactNode
  confirmDisabled?: boolean
  onConfirm: () => void
  onCancel: () => void
}

/** Подтверждение поверх затемнённого экрана */
export function Modal({ title, text, confirmLabel, danger, loading, cancelLabel, children, confirmDisabled, onConfirm, onCancel }: ModalProps) {
  const { t } = useI18n()
  return (
    <div className="scrim" role="presentation">
      <div className="modal" role="alertdialog" aria-modal="true" aria-labelledby="modal-title">
        <div className="modal__text">
          <h2 id="modal-title" className="modal__title">
            {title}
          </h2>
          <p className="modal__body">{text}</p>
        </div>
        {children}
        <div className="modal__actions">
          <Button variant={danger ? 'danger' : 'primary'} onClick={onConfirm} loading={loading} disabled={confirmDisabled}>
            {confirmLabel}
          </Button>
          <Button variant="secondary" onClick={onCancel} disabled={loading}>
            {cancelLabel ?? t('common.cancel')}
          </Button>
        </div>
      </div>
    </div>
  )
}

export function Loader() {
  return <div className="loader" role="status" aria-label="Loading" />
}

/** Пустое состояние: иллюстрация-слот, заголовок, подпись */
export function EmptyState({ art, title, text }: { art?: ReactNode; title: string; text?: string }) {
  return (
    <div className="empty">
      {art}
      <h2 className="empty__title">{title}</h2>
      {text && <p className="empty__text">{text}</p>}
    </div>
  )
}

const SPARKLE = 'M0 -1L0.25 -0.25L1 0L0.25 0.25L0 1L-0.25 0.25L-1 0L-0.25 -0.25Z'

/** Иллюстрация пустых состояний: иконка в кремовой линии + искры (в стиле праздничных иллюстраций) */
export function ArtIcon({ children }: { children: ReactNode }) {
  return (
    <div className="art" aria-hidden="true">
      {children}
      <svg className="art__sparkles" viewBox="0 0 120 120" width="120" height="120" fill="#F3ECE0">
        <path d={SPARKLE} transform="translate(100 24) scale(6)" />
        <path d={SPARKLE} transform="translate(14 36) scale(5)" />
        <path d={SPARKLE} transform="translate(104 98) scale(4)" />
      </svg>
    </div>
  )
}

/** Иллюстрация из Figma (public/assets/illustrations/<name>.svg) */
export function Illustration({ name }: { name: string }) {
  const wide = name === 'thanks-card'
  return <img className="illustration" src={`/assets/illustrations/${name}.svg`} width={wide ? 354 : 120} height={wide ? 160 : 120} alt="" aria-hidden="true" />
}

export function Note({ icon, children }: { icon?: ReactNode; children: ReactNode }) {
  return (
    <div className="note">
      {icon}
      <p>{children}</p>
    </div>
  )
}
