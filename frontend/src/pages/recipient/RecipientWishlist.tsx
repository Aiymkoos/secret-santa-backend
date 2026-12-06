import { Prohibit, Ruler, Sparkle } from '@phosphor-icons/react'
import { giftsApi } from '../../api/gifts'
import { Button } from '../../components/ui/Button'
import { ListItem, Loader, ScreenHeader, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { formatMoney } from '../../lib/format'
import { useNavigate } from 'react-router-dom'
import { useGroup, useGroupId } from '../groups/helpers'

export default function RecipientWishlist() {
  const { t, lang } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const group = useGroup()
  const { data, loading, error, reload } = useAsync(() => giftsApi.recipientWishlist(groupId), groupId)
  const name = group.data?.recipient?.name ?? ''
  const base = `/groups/${groupId}`

  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={`${base}/recipient`} />
          <ScreenHeader title={t('recipient.wishlistOf', { name })} />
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
              {data.avoid && <ListItem icon={<Prohibit size={20} />} name="" title={t('wishlist.avoid')} subtitle={data.avoid} />}
              {data.about?.sizes && <ListItem icon={<Ruler size={20} />} name="" title={t('about.sizes')} subtitle={data.about.sizes} />}
              {data.about?.interests && <ListItem icon={<Sparkle size={20} />} name="" title={t('about.interests')} subtitle={data.about.interests} />}
              <div className="list">
                {data.items.length === 0 && <p className="title-block__subtitle">{t('recipient.wishlist.empty')}</p>}
                {data.items.map((item) => {
                  const parts = [item.price != null ? t('wishlist.priceUpTo', { price: formatMoney(item.price, lang) }) : '', item.url ? t('wishlist.link') : '', item.comment].filter(Boolean)
                  return (
                    <div key={item.id} className="wish-with-shops">
                    <ListItem
                      name={item.title}
                      title={item.title}
                      subtitle={parts.join(' · ') || undefined}
                      chevron={Boolean(item.url)}
                      onClick={item.url ? () => window.open(item.url, '_blank', 'noopener,noreferrer') : undefined}
                    />
                    {(item.shops?.kaspi || item.shops?.wildberries) && (
                      <div className="shop-links">
                        {item.shops.kaspi && (
                          <a className="shop-link" href={item.shops.kaspi} target="_blank" rel="noopener noreferrer">
                            {t('recipient.findIn', { shop: 'Kaspi' })}
                          </a>
                        )}
                        {item.shops.wildberries && (
                          <a className="shop-link" href={item.shops.wildberries} target="_blank" rel="noopener noreferrer">
                            {t('recipient.findIn', { shop: 'Wildberries' })}
                          </a>
                        )}
                      </div>
                    )}
                    </div>
                  )
                })}
              </div>
            </>
          )}
        </div>
        <Button onClick={() => navigate(`${base}/chat`)}>{t('recipient.writeAnon')}</Button>
      </div>
    </main>
  )
}
