import { Camera } from '@phosphor-icons/react'
import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { bonusApi } from '../../api/bonus'
import { wishlistApi } from '../../api/wishlist'
import { USE_MOCKS } from '../../api/config'
import type { WishItem } from '../../api/types'
import { generalErrorKey } from '../../auth/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Loader, Modal, Note, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

function Form({ item }: { item?: WishItem }) {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const back = `/groups/${groupId}/wishlist`
  const [params] = useSearchParams()
  const presetUrl = !item ? (params.get('url') ?? '') : ''
  const [importing, setImporting] = useState(Boolean(presetUrl))
  const [found, setFound] = useState(false)
  const lastImported = useRef('')

  const [title, setTitle] = useState(item?.title ?? '')
  const [url, setUrl] = useState(item?.url ?? presetUrl)
  const [price, setPrice] = useState(item?.price != null ? String(item.price) : '')
  const [comment, setComment] = useState(item?.comment ?? '')
  const [photo, setPhoto] = useState<string | null>(item?.photo ?? null)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  function runImport(link: string) {
    lastImported.current = link
    bonusApi
      .linkPreview(link)
      .then((preview) => {
        setTitle((current) => current || preview.title)
        setPrice((current) => current || (preview.price != null ? String(preview.price) : ''))
        setComment((current) => current || preview.comment)
        if (preview.photo) setPhoto(preview.photo)
        setFound(true)
      })
      .catch(() => undefined)
      .finally(() => setImporting(false))
  }

  useEffect(() => {
    if (presetUrl) runImport(presetUrl)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function onUrlBlur() {
    const link = url.trim()
    if (item || importing || !/^https?:\/\/\S+\.\S+/i.test(link) || link === lastImported.current || title.trim()) return
    setImporting(true)
    runImport(link)
  }

  function pickPhoto(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    if (file && !USE_MOCKS) {
      setErrors((current) => ({ ...current, photo: 'Загрузка фото пока не поддерживается.' }))
      event.target.value = ''
      return
    }
    if (file) setPhoto(URL.createObjectURL(file))
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    const found: Record<string, string> = {}
    if (!title.trim()) found.title = t('wishlist.error.title')
    if (url.trim() && !/^https?:\/\//i.test(url.trim())) found.url = t('wishlist.error.url')
    const digits = price.replace(/\s/g, '')
    if (digits && !/^\d+$/.test(digits)) found.price = t('wishlist.error.price')
    setErrors(found)
    if (Object.keys(found).length > 0) return
    const payload = { title: title.trim(), url: url.trim(), price: digits ? Number(digits) : null, comment: comment.trim(), photo }
    setLoading(true)
    setFormError('')
    try {
      if (item) await wishlistApi.update(groupId, item.id, payload)
      else await wishlistApi.add(groupId, payload)
      navigate(back, { replace: true })
    } catch (e) {
      setFormError(t(generalErrorKey(e)))
    } finally {
      setLoading(false)
    }
  }

  async function remove() {
    if (!item) return
    setLoading(true)
    try {
      await wishlistApi.remove(groupId, item.id)
      navigate(back, { replace: true })
    } catch (e) {
      setConfirmDelete(false)
      setFormError(t(generalErrorKey(e)))
      setLoading(false)
    }
  }

  return (
    <main className="screen">
      <form className="stack" onSubmit={submit} noValidate>
        <div className="stack__grow">
          <TopBar fallback={back} />
          <ScreenHeader title={item ? t('wishlist.item.edit') : t('wishlist.item.new')} />
          <div className="form__fields">
            {found && <Note>{t('link.found')}</Note>}
            <label className="photo-upload" aria-label={t('wishlist.item.photo')}>
              {photo ? <img src={photo} alt="" /> : <Camera size={40} />}
              {photo && (
                <span className="icon-btn photo-upload__badge">
                  <Camera size={22} />
                </span>
              )}
              <input type="file" accept="image/*" hidden onChange={pickPhoto} />
            </label>
            {errors.photo && <p className="form-error" role="alert">{errors.photo}</p>}
            <Input label={t('wishlist.item.title')} placeholder={importing ? t('link.loadingTitle') : t('wishlist.item.title.placeholder')} value={title} onChange={(e) => setTitle(e.target.value)} error={errors.title} />
            <Input label={t('wishlist.item.url')} placeholder={t('wishlist.item.url.placeholder')} inputMode="url" autoCapitalize="none" spellCheck={false} value={url} onChange={(e) => setUrl(e.target.value)} onBlur={onUrlBlur} error={errors.url} />
            <Input label={t('wishlist.item.price')} placeholder={importing ? t('link.loadingPrice') : t('wishlist.item.price.placeholder')} inputMode="numeric" value={price} onChange={(e) => setPrice(e.target.value)} error={errors.price} />
            {!item && <Input label={t('wishlist.item.comment')} placeholder={t('wishlist.item.comment.placeholder')} value={comment} onChange={(e) => setComment(e.target.value)} />}
          </div>
        </div>
        <div className="stack__actions">
          <Button type="submit" loading={loading && !confirmDelete} disabled={importing}>
            {importing ? t('link.searching') : t('common.save')}
          </Button>
          {item && (
            <Button variant="secondary" className="btn--outline-danger" onClick={() => setConfirmDelete(true)}>
              {t('wishlist.item.delete')}
            </Button>
          )}
          {formError && (
            <p className="form-error" role="alert">
              {formError}
            </p>
          )}
        </div>
      </form>
      {confirmDelete && item && (
        <Modal danger loading={loading} title={t('modal.deleteItem.title')} text={t('modal.deleteItem.text', { name: item.title })} confirmLabel={t('modal.deleteItem.confirm')} onConfirm={remove} onCancel={() => setConfirmDelete(false)} />
      )}
    </main>
  )
}

export function NewWishItem() {
  return <Form />
}

export function EditWishItem() {
  const { itemId } = useParams()
  const groupId = useGroupId()
  const { data, loading } = useAsync(() => wishlistApi.get(groupId), groupId)
  const item = data?.items.find((i) => i.id === Number(itemId))
  if (!item) {
    return (
      <main className="screen">
        <TopBar fallback={`/groups/${groupId}/wishlist`} />
        <div className="stack__center">{loading ? <Loader /> : null}</div>
      </main>
    )
  }
  return <Form key={item.id} item={item} />
}
