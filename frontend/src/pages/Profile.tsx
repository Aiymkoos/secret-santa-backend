import { useEffect, useState, type ChangeEvent, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { usersApi } from '../api/users'
import { generalErrorKey } from '../auth/errors'
import { CameraIcon } from '../components/icons'
import { BackButton } from '../components/ui/BackButton'
import { Button } from '../components/ui/Button'
import { Input } from '../components/ui/Input'
import { SegmentedControl } from '../components/ui/SegmentedControl'
import { useNextPath } from '../hooks/useNextPath'
import { useI18n, type Language } from '../i18n'

export default function Profile() {
  const { t, lang, setLang } = useI18n()
  const navigate = useNavigate()
  const { next } = useNextPath()

  const [name, setName] = useState('')
  const [nameError, setNameError] = useState('')
  const [formError, setFormError] = useState('')
  const [avatar, setAvatar] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    let alive = true
    usersApi
      .getMe()
      .then((me) => {
        if (!alive) return
        setName((current) => current || me.name)
        if (me.avatar_url) setAvatar((current) => current ?? me.avatar_url ?? null)
      })
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [])

  useEffect(() => {
    return () => {
      if (avatar?.startsWith('blob:')) URL.revokeObjectURL(avatar)
    }
  }, [avatar])

  function handleFile(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file) setAvatar(URL.createObjectURL(file))
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!name.trim()) {
      setNameError(t('error.name.required'))
      return
    }
    setNameError('')
    setFormError('')
    setLoading(true)
    try {
      // Загрузка файла аватара на сервер не описана в памятке: отправляем только URL, если он есть.
      await usersApi.updateMe({ name: name.trim(), language: lang })
      navigate(next, { replace: true })
    } catch (error) {
      setFormError(t(generalErrorKey(error)))
    } finally {
      setLoading(false)
    }
  }

  const languages: { value: Language; label: string }[] = [
    { value: 'ru', label: 'Русский' },
    { value: 'kk', label: 'Қазақша' },
    { value: 'en', label: 'English' },
  ]

  return (
    <main className="screen">
      <div>
        <BackButton />
      </div>

      <div className="screen__main profile">
        <h1 className="title title--h2">{t('profile.title')}</h1>

        <form className="form" onSubmit={handleSubmit} noValidate>
          <label className="avatar-picker" aria-label={t('profile.avatar.change')}>
            <span className="avatar-picker__circle">
              {avatar ? <img src={avatar} alt="" /> : <span>{name.trim().charAt(0).toUpperCase()}</span>}
            </span>
            <span className="avatar-picker__badge">
              <CameraIcon />
            </span>
            <input type="file" accept="image/*" hidden onChange={handleFile} />
          </label>

          <div className="form__fields">
            <Input
              label={t('field.name')}
              placeholder={t('field.name.placeholder')}
              autoComplete="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              error={nameError}
            />
            <SegmentedControl label={t('profile.language')} options={languages} value={lang} onChange={setLang} />
          </div>

          <div className="form__actions">
            <Button type="submit" loading={loading}>
              {t('profile.continue')}
            </Button>
            {formError && (
              <p className="form-error" role="alert">
                {formError}
              </p>
            )}
          </div>
        </form>
      </div>
    </main>
  )
}
