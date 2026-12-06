import { useState, type ChangeEvent, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { usersApi } from '../../api/users'
import type { UserProfile } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Avatar, Loader, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { photoToDataUrl } from '../../lib/image'

function Form({ me }: { me: UserProfile }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const [name, setName] = useState(me.name)
  const [photo, setPhoto] = useState<string | null>(me.avatar_url ?? null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function pick(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    try {
      setPhoto(await photoToDataUrl(file))
      setError('')
    } catch {
      setError(t('settings.profile.photoError'))
    }
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!name.trim()) return setError(t('settings.profile.nameError'))
    setLoading(true)
    try {
      await usersApi.updateMe({ name: name.trim(), avatar_url: photo })
      navigate('/settings', { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback="/settings" />
          <ScreenHeader title={t('settings.profile')} />
          <div className="avatar-editor">
            {photo ? <img className="avatar-editor__photo" src={photo} alt="" /> : <Avatar name={name || '?'} size={96} />}
            <label className="avatar-editor__change">
              {t('settings.profile.photo')}
              <input type="file" accept="image/*" hidden onChange={pick} />
            </label>
          </div>
          <Input label={t('settings.profile.name')} hint={t('settings.profile.name.hint')} value={name} onChange={(e) => setName(e.target.value)} error={error} />
        </div>
        <Button type="submit" loading={loading}>
          {t('common.save')}
        </Button>
      </form>
    </main>
  )
}

export default function EditProfile() {
  const { data } = useAsync(() => usersApi.getMe(), 'me')
  if (!data) {
    return (
      <main className="screen">
        <TopBar fallback="/settings" />
        <div className="stack__center">
          <Loader />
        </div>
      </main>
    )
  }
  return <Form me={data} />
}
