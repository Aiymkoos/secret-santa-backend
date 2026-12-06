import { Prohibit, Ruler } from '@phosphor-icons/react'
import { useNavigate } from 'react-router-dom'
import { wishlistApi } from '../../api/wishlist'
import { Button } from '../../components/ui/Button'
import { ListItem, Loader, ScreenHeader, TitleBlock, TopBar, EmptyState, Illustration } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatMoney } from '../../lib/format'
import { useGroupId } from '../groups/helpers'

export default function Wishlist() {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const { data, loading, error, reload } = useAsync(() => wishlistApi.get(groupId), groupId)
  const about = useAsync(() => wishlistApi.getAbout(groupId), `about-${groupId}`)
  const aboutText = [about.data?.sizes, about.data?.interests].filter(Boolean).join(' · ')
  const base = `/groups/${groupId}/wishlist`
  const empty = data && data.items.length === 0 && !data.avoid

  if (empty) {
    return (
      <main className="screen">
        <div className="stack">
          <div className="stack__grow">
            <TopBar fallback={`/groups/${groupId}`} />
            <ScreenHeader title={t('wishlist.title')} />
          </div>
          <div className="stack__center" style={{ gap: 24 }}>
            <EmptyState art={<Illustration name="wishlist-empty" />} title={t('wishlist.empty.title')} text={t('wishlist.empty.text')} />
            <Button onClick={() => navigate(`${base}/new`)}>{t('wishlist.empty.add')}</Button>
            <Button variant="secondary" onClick={() => navigate(`${base}/avoid`)}>{t('wishlist.avoid')}</Button>
            <Button variant="secondary" onClick={() => navigate(`${base}/about`)}>{t('about.title')}</Button>
          </div>
        </div>
      </main>
    )
  }

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`/groups/${groupId}`} />
          <TitleBlock title={t('wishlist.title')} subtitle={t('wishlist.subtitle')} />
          {loading && (
            <div className="stack__center">
              <Loader />
            </div>
          )}
          {error != null && (
            <div className="stack__center">
              <Button variant="secondary" onClick={reload}>
                {t('common.retry')}
              </Button>
            </div>
          )}
          {data && (
            <>
              <div className="list">
                {data.items.map((item) => {
                  const parts = [item.price != null ? t('wishlist.priceUpTo', { price: formatMoney(item.price, lang) }) : '', item.url ? t('wishlist.link') : '', item.comment].filter(Boolean)
                  return <ListItem key={item.id} name={item.title} title={item.title} subtitle={parts.join(' · ') || undefined} chevron onClick={() => navigate(`${base}/${item.id}`)} />
                })}
              </div>
              <ListItem icon={<Prohibit size={20} />} name="" title={t('wishlist.avoid')} subtitle={data.avoid || t('wishlist.avoid.empty')} chevron onClick={() => navigate(`${base}/avoid`)} />
              <ListItem icon={<Ruler size={20} />} name="" title={t('about.title')} subtitle={aboutText || t('about.empty')} chevron onClick={() => navigate(`${base}/about`)} />
            </>
          )}
        </div>
        <Button onClick={() => navigate(`${base}/new`)}>{t('wishlist.add')}</Button>
      </div>
    </main>
  )
}
