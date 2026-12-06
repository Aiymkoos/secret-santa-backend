import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { wishlistApi } from '../../api/wishlist'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Loader, TitleBlock, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

function Form({ initial }: { initial: string }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const [value, setValue] = useState(initial)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent) {
    event.preventDefault()
    setLoading(true)
    try {
      await wishlistApi.setAvoid(groupId, value.trim())
      navigate(`/groups/${groupId}/wishlist`, { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit}>
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}/wishlist`} />
          <TitleBlock title={t('wishlist.avoid')} subtitle={t('wishlist.avoid.hint')} />
          <Input label={t('wishlist.avoid')} placeholder={t('wishlist.avoid.placeholder')} value={value} onChange={(e) => setValue(e.target.value)} error={error} />
        </div>
        <Button type="submit" loading={loading}>
          {t('common.save')}
        </Button>
      </form>
    </main>
  )
}

export default function AvoidForm() {
  const groupId = useGroupId()
  const { data } = useAsync(() => wishlistApi.get(groupId), groupId)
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
  return <Form initial={data.avoid} />
}
