import { useNavigate, useParams } from 'react-router-dom'
import { giftsApi } from '../../api/gifts'
import { Button } from '../../components/ui/Button'
import { ListItem, Loader, ScreenHeader, SectionLabel, TopBar } from '../../components/ui/kit'
import { useAsync } from '../../hooks/useAsync'
import { useI18n } from '../../i18n'
import { useGroupId } from '../groups/helpers'

export default function RevealPair() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const groupId = useGroupId()
  const { pairId } = useParams()
  const { data, loading } = useAsync(() => giftsApi.reveal(groupId), groupId)
  const pair = data?.find((p) => p.id === Number(pairId))
  const back = `/groups/${groupId}/reveal/list`
  return (
    <main className="screen">
      <div className="stack">
        <div className="stack__grow">
          <TopBar fallback={back} />
          {loading && (
            <div className="stack__center">
              <Loader />
            </div>
          )}
          {pair && (
            <>
              <ScreenHeader title={`${pair.giver} → ${pair.recipient}`} />
              {pair.gift && (
                <div className="block">
                  <SectionLabel>{t('reveal.pair.gift')}</SectionLabel>
                  <ListItem name={pair.gift} title={pair.gift} subtitle={t('reveal.pair.fromWishlist', { name: pair.recipient })} />
                </div>
              )}
            </>
          )}
        </div>
        <Button onClick={() => navigate(back, { replace: true })}>{t('reveal.pair.back')}</Button>
      </div>
    </main>
  )
}
