/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { en } from './en'
import { kk } from './kk'
import { ru, type Dictionary, type MessageKey } from './ru'

export type Language = 'kk' | 'ru' | 'en'

const dictionaries: Record<Language, Partial<Dictionary>> = { ru, en, kk }
const KEY = 'santa_lang'

type Params = Record<string, string | number>

function initialLanguage(): Language {
  try {
    const saved = localStorage.getItem(KEY)
    if (saved === 'kk' || saved === 'ru' || saved === 'en') return saved
  } catch {
    /* ignore */
  }
  return 'ru'
}

function fill(template: string, params?: Params) {
  if (!params) return template
  return template.replace(/\{(\w+)\}/g, (_, name: string) => String(params[name] ?? `{${name}}`))
}

interface I18nState {
  lang: Language
  setLang: (lang: Language) => void
  t: (key: MessageKey, params?: Params) => string
  /** Строка с формой по числу: ключи вида `base.one` / `base.few` / `base.many` */
  tPlural: (base: string, count: number, params?: Params) => string
}

const I18nContext = createContext<I18nState | null>(null)

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Language>(initialLanguage)

  const setLang = useCallback((next: Language) => {
    setLangState(next)
    document.documentElement.lang = next
    try {
      localStorage.setItem(KEY, next)
    } catch {
      /* ignore */
    }
  }, [])

  const t = useCallback(
    (key: MessageKey, params?: Params) => fill(dictionaries[lang][key] ?? ru[key], params),
    [lang],
  )

  const tPlural = useCallback(
    (base: string, count: number, params?: Params) => {
      const category = new Intl.PluralRules(lang).select(count)
      const dict = { ...ru, ...dictionaries[lang] } as Record<string, string>
      const template = dict[`${base}.${category}`] ?? dict[`${base}.many`] ?? dict[`${base}.other`] ?? ''
      return fill(template, { count, ...params })
    },
    [lang],
  )

  const value = useMemo(() => ({ lang, setLang, t, tPlural }), [lang, setLang, t, tPlural])
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

export function useI18n(): I18nState {
  const ctx = useContext(I18nContext)
  if (!ctx) throw new Error('useI18n must be used inside <I18nProvider>')
  return ctx
}
