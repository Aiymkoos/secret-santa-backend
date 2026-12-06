import { usersApi } from '../../api/users'
import { ScreenHeader, SettingsGroup, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { LANGUAGES } from './languages'

export default function LanguagePage() {
  const { t, lang, setLang } = useI18n()
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback="/settings" />
          <ScreenHeader title={t('lang.title')} />
          <SettingsGroup
            label={t('lang.section')}
            rows={LANGUAGES.map((l) => ({
              title: l.label,
              selected: l.code === lang,
              onClick: () => {
                setLang(l.code)
                usersApi.updateMe({ language: l.code }).catch(() => {})
              },
            }))}
          />
        </div>
      </div>
    </main>
  )
}
