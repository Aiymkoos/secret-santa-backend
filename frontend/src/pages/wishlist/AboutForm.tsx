import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import type { AboutMe } from '../../api/types'
import { wishlistApi } from '../../api/wishlist'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Loader, TitleBlock, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

function Form({ initial }: { initial: AboutMe }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const [sizes, setSizes] = useState(initial.sizes)
  const [interests, setInterests] = useState(initial.interests)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    const found: Record<string, string> = {}
    if (sizes.trim().length > 300) found.sizes = t('about.error.long', { max: 300 })
    if (interests.trim().length > 500) found.interests = t('about.error.long', { max: 500 })
    setErrors(found)
    if (Object.keys(found).length > 0) return
    setLoading(true)
    try {
      await wishlistApi.setAbout(groupId, { sizes: sizes.trim(), interests: interests.trim() })
      navigate(`/groups/${groupId}/wishlist`, { replace: true })
    } catch (e) {
      setFormError(t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit}>
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}/wishlist`} />
          <TitleBlock title={t('about.title')} subtitle={t('about.hint')} />
          <Input label={t('about.sizes')} placeholder={t('about.sizes.placeholder')} value={sizes} onChange={(e) => setSizes(e.target.value)} error={errors.sizes} />
          <Input label={t('about.interests')} placeholder={t('about.interests.placeholder')} value={interests} onChange={(e) => setInterests(e.target.value)} error={errors.interests} />
          {formError && (
            <p className="form-error" role="alert">
              {formError}
            </p>
          )}
        </div>
        <Button type="submit" loading={loading}>
          {t('common.save')}
        </Button>
      </form>
    </main>
  )
}

export default function AboutForm() {
  const groupId = useGroupId()
  const { data } = useAsync(() => wishlistApi.getAbout(groupId), groupId)
  if (!data) {
    return (
      <main className="screen">
        <TopBar fallback={`/groups/${groupId}/wishlist`} />
        <div className="stack__center">
          <Loader />
        </div>
      </main>
    )
  }
  return <Form initial={data} />
}
