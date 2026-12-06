import { Trash, UsersThree } from '@phosphor-icons/react'
import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { USE_MOCKS } from '../../api/config'
import { groupsApi } from '../../api/groups'
import { usersApi } from '../../api/users'
import { useAuth } from '../../auth/AuthContext'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { ArtIcon, EmptyState, Modal, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'

export default function DeleteAccount() {
  const { t, tPlural } = useI18n()
  const navigate = useNavigate()
  const { signOut } = useAuth()
  const [params] = useSearchParams()
  const groups = useAsync(() => groupsApi.list(), 'groups')
  const [confirm, setConfirm] = useState(false)
  const [word, setWord] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const organized = (groups.data ?? []).filter((g) => g.is_organizer)
  // в моках можно посмотреть вариант без организованных групп: ?variant=plain
  const organizer = organized.length > 0 && !(USE_MOCKS && params.get('variant') === 'plain')

  async function remove() {
    setBusy(true)
    try {
      if (organizer && USE_MOCKS) await Promise.all(organized.map((g) => groupsApi.remove(g.id)))
      await usersApi.deleteMe(password)
      signOut()
      navigate('/', { replace: true })
    } catch (e) {
      setError(t(generalErrorKey(e)))
      setBusy(false)
    }
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback="/settings" />
          <ScreenHeader title={t('delete.title')} />
        </div>
        <div className="stack__center">
          {organizer ? (
            <EmptyState
              art={<ArtIcon><UsersThree size={72} /></ArtIcon>}
              title={tPlural('delete.organizer.heading', organized.length)}
              text={USE_MOCKS ? t('delete.organizer.text') : 'Организация перейдёт другому участнику. Пустые группы будут удалены.'}
            />
          ) : (
            <EmptyState art={<ArtIcon><Trash size={72} /></ArtIcon>} title={t('delete.heading')} text={t('delete.text')} />
          )}
        </div>
        <div className="stack__actions">
          {organizer ? (
            <>
              <Button variant="secondary" className="btn--outline-danger" onClick={() => setConfirm(true)}>
                {USE_MOCKS ? t('delete.organizer.deleteAll') : t('settings.deleteAccount')}
              </Button>
              {USE_MOCKS && <Button variant="secondary" onClick={() => navigate(`/groups/${organized[0]?.id}/members`)}>{t('delete.organizer.transfer')}</Button>}
            </>
          ) : (
            <>
              <Button variant="secondary" className="btn--outline-danger" onClick={() => setConfirm(true)}>
                {t('settings.deleteAccount')}
              </Button>
              <Button variant="secondary" onClick={() => navigate('/settings', { replace: true })}>
                {t('common.cancel')}
              </Button>
            </>
          )}
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
        </div>
      </div>
      {confirm && (
        <Modal
          danger
          loading={busy}
          confirmDisabled={word.trim().toUpperCase() !== t('delete.confirm.word')}
          title={t('delete.confirm.title')}
          text={t('delete.confirm.text')}
          confirmLabel={t('delete.confirm.ok')}
          onConfirm={remove}
          onCancel={() => {
            setConfirm(false)
            setWord('')
          }}
        >
          <Input label={t('delete.confirm.field')} placeholder={t('delete.confirm.word')} autoCapitalize="characters" value={word} onChange={(e) => setWord(e.target.value)} />
          {!USE_MOCKS && <Input label="Пароль для входа по email" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />}
        </Modal>
      )}
    </main>
  )
}
