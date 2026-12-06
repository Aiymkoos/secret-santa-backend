import type { Language } from '../i18n'

const LOCALES: Record<Language, string> = { ru: 'ru-RU', kk: 'kk-KZ', en: 'en-GB' }

const KK_MONTHS = ['қаңтар', 'ақпан', 'наурыз', 'сәуір', 'мамыр', 'маусым', 'шілде', 'тамыз', 'қыркүйек', 'қазан', 'қараша', 'желтоқсан']

/** Не во всех браузерах есть казахские названия месяцев, поэтому для kk они свои. */
function kkDate(iso: string, short: boolean) {
  const date = new Date(iso)
  const month = KK_MONTHS[date.getMonth()]
  return `${date.getDate()} ${short ? month.slice(0, 3) : month}`
}

/** «25 декабря» */
export function formatDayMonth(iso: string, lang: Language) {
  if (lang === 'kk') return kkDate(iso, false)
  return new Intl.DateTimeFormat(LOCALES[lang], { day: 'numeric', month: 'long' }).format(new Date(iso))
}

/** «5 дек» */
export function formatDayMonthShort(iso: string, lang: Language) {
  if (lang === 'kk') return kkDate(iso, true)
  return new Intl.DateTimeFormat(LOCALES[lang], { day: 'numeric', month: 'short' })
    .format(new Date(iso))
    .replace('.', '')
}

/** 2026-12-25 → 25.12.2026 */
export function isoToDmy(iso: string) {
  const [y, m, d] = iso.split('-')
  return y && m && d ? `${d}.${m}.${y}` : ''
}

/** 25.12.2026 → 2026-12-25 (или null, если формат неверный) */
export function dmyToIso(value: string) {
  const match = /^(\d{1,2})\.(\d{1,2})\.(\d{4})$/.exec(value.trim())
  if (!match) return null
  const [, d, m, y] = match
  const date = new Date(Number(y), Number(m) - 1, Number(d))
  if (date.getFullYear() !== Number(y) || date.getMonth() !== Number(m) - 1 || date.getDate() !== Number(d)) return null
  return `${y}-${m.padStart(2, '0')}-${d.padStart(2, '0')}`
}

/** 30000 → «30 000» */
export function formatMoney(value: number, lang: Language) {
  return new Intl.NumberFormat(lang === 'en' ? 'en-GB' : 'ru-RU').format(value)
}

export function firstLetter(name: string) {
  return name.trim().charAt(0).toUpperCase()
}

/** Маска ввода даты: цифры превращаются в ДД.ММ.ГГГГ */
export function maskDate(value: string) {
  const digits = value.replace(/\D/g, '').slice(0, 8)
  const parts = [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4, 8)].filter(Boolean)
  return parts.join('.')
}

/** Имя в творительном падеже для «Чат с Мадиной» (простая эвристика для русских имён). */
export function instrumental(name: string, lang: string) {
  if (lang !== 'ru') return name
  if (/[ая]$/i.test(name)) return name.replace(/а$/i, 'ой').replace(/я$/i, 'ей')
  if (/[йь]$/i.test(name)) return name.replace(/[йь]$/i, 'ем')
  if (/[бвгджзклмнпрстфхцчшщ]$/i.test(name)) return `${name}ом`
  return name
}

export function localIsoDate(date = new Date()) {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}
