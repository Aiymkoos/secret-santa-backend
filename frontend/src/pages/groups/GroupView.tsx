import { DotsThree } from '@phosphor-icons/react'
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { drawApi } from '../../api/draw'
import type { ExclusionPair, Group, Member } from '../../api/types'
import { Button } from '../../components/ui/Button'
import { IconButton, ListItem, Progress, SectionLabel, TopBar } from '../../components/ui/kit'
import { useI18n } from '../../i18n'
import { GroupGate, GroupMeta } from './shared'
import { isReady, useGroup } from './helpers'

function memberRow(member: Member, ready: boolean, t: ReturnType<typeof useI18n>['t']) {
  const organizer = member.role === 'organizer'
  if (ready) {
    return (
      <ListItem
        key={member.id}
        name={member.name}
        avatar={member.avatar_url}
        title={member.name}
        subtitle={organizer ? t('group.member.organizerShort') : undefined}
        trailing={t('group.member.wishlistShort')}
      />
    )
  }
  return (
    <ListItem
      key={member.id}
      name={member.name}
      avatar={member.avatar_url}
      title={member.name}
      subtitle={organizer ? t('group.member.organizer') : member.wishlist_count > 0 ? t('group.member.wishlistFilled') : t('group.member.wishlistEmpty')}
    />
  )
}

function ExclusionsInfo({ group }: { group: Group }) {
  const { t } = useI18n()
  const [pairs, setPairs] = useState<ExclusionPair[]>([])
  useEffect(() => {
    let alive = true
    drawApi
      .listExclusions(group.id)
      .then((rows) => alive && setPairs(rows))
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [group.id])
  const name = (id: number) => group.members.find((m) => m.id === id)?.name ?? '—'
  if (pairs.length === 0) return null
  return (
    <div className="block">
      <SectionLabel>{t('group.exclusions.title')}</SectionLabel>
      <div className="list">
        {pairs.map((p) => (
          <ListItem key={p.id} name={name(p.a)} title={`${name(p.a)} ↔ ${name(p.b)}`} subtitle={p.reason || t('group.exclusions.hint')} />
        ))}
      </div>
    </div>
  )
}

function Body({ group }: { group: Group }) {
  const { t, tPlural } = useI18n()
  const navigate = useNavigate()
  const base = `/groups/${group.id}`
  const ready = isReady(group)
  const total = group.members.length
  const filled = group.members.filter((m) => m.wishlist_count > 0).length
  const header = (
    <div className="group-header">
      <h1 className="screen-header__title">{group.name}</h1>
      <GroupMeta group={group} />
    </div>
  )
  const recipient = group.recipient

  if (group.status === 'collecting') {
    return (
      <>
        <div className="stack__grow">
          {header}
          <Progress label={t('group.progress.wishlists')} done={filled} total={total} />
          <ListItem name={t('group.myWishlist')} title={t('group.myWishlist')} subtitle={tPlural('group.wishlistItems', group.my_wishlist_count, { count: group.my_wishlist_count })} chevron onClick={() => navigate(`${base}/wishlist`)} />
          <div className="block">
            <SectionLabel>{t('group.members')}</SectionLabel>
            <div className="list">{group.members.map((m) => memberRow(m, ready, t))}</div>
          </div>
          {!group.is_organizer && <ExclusionsInfo group={group} />}
        </div>
        <div className="stack__actions">
          {group.is_organizer && ready ? (
            <>
              <Button onClick={() => navigate(`${base}/draw`)}>{t('group.startDraw')}</Button>
              <Button variant="secondary" onClick={() => navigate(`${base}/draw/exclusions`)}>
                {t('group.exclusions')}
              </Button>
            </>
          ) : (
            <>
              {group.is_organizer && <Button onClick={() => navigate(`${base}/draw`)}>{t('group.toDraw')}</Button>}
              <Button variant={group.is_organizer ? 'secondary' : 'primary'} onClick={() => navigate(`${base}/invite`)}>
                {t('group.inviteMore')}
              </Button>
            </>
          )}
        </div>
      </>
    )
  }

  if (group.status === 'drawn') {
    return (
      <>
        <div className="stack__grow">
          {header}
          <div className="block">
            <SectionLabel>{t('group.recipient')}</SectionLabel>
            {recipient && <ListItem name={recipient.name} avatar={recipient.avatar_url} title={recipient.name} subtitle={t('group.recipient.hint')} chevron onClick={() => navigate(`${base}/recipient`)} />}
          </div>
          <div className="list">
            <ListItem name={t('group.chat')} title={t('group.chat')} subtitle={t('group.chat.sub')} chevron onClick={() => navigate(`${base}/chat`)} />
            <ListItem name={t('chat.withSanta')} title={t('chat.withSanta')} subtitle={t('group.chat.santaSub')} chevron onClick={() => navigate(`${base}/chat/santa`)} />
            <ListItem name={t('pool.title')} title={t('pool.title')} chevron onClick={() => navigate(`${base}/pool`)} />
            <ListItem name={t('delivery.title')} title={t('delivery.title')} subtitle={t('delivery.entry')} chevron onClick={() => navigate(`${base}/delivery`)} />
            <ListItem
              name="М"
              title={t('group.myWishlist')}
              subtitle={tPlural('group.wishlistItems', group.my_wishlist_count, { count: group.my_wishlist_count })}
              chevron
              onClick={() => navigate(`${base}/wishlist`)}
            />
          </div>
          {group.is_organizer && <Progress label={t('group.progress.purchased')} done={group.purchased_count} total={total} />}
        </div>
        <div className="stack__actions">
          <Button variant="secondary" onClick={() => navigate(`${base}/recipient/bought`)}>
            {t('group.giftBought')}
          </Button>
          <Button variant="secondary" onClick={() => navigate(`${base}/reveal`)}>{t('reveal.title')}</Button>
        </div>
      </>
    )
  }

  return (
    <>
      <div className="stack__grow">
        {header}
        <div className="banner">
          <h2 className="banner__title">{t('group.giftDay.title')}</h2>
          <p className="banner__text">{t('group.giftDay.text')}</p>
        </div>
        <div className="block">
          <SectionLabel>{t('group.recipient')}</SectionLabel>
          {recipient && <ListItem name={recipient.name} avatar={recipient.avatar_url} title={recipient.name} subtitle={t('group.recipient.bought')} chevron onClick={() => navigate(`${base}/recipient`)} />}
        </div>
        {group.is_organizer && <Progress label={t('group.progress.received')} done={group.received_count} total={total} />}
      </div>
      <div className="stack__actions">
        <Button onClick={() => navigate(`${base}/reveal`)}>{t('group.reveal')}</Button>
        <Button variant="secondary" onClick={() => navigate(`${base}/status/confirm`)}>
          {t('group.confirmReceived')}
        </Button>
      </div>
    </>
  )
}

export default function GroupView() {
  const { t } = useI18n()
  const navigate = useNavigate()
  const state = useGroup()
  const gate = GroupGate({ state })
  if (gate || !state.data) return gate
  const group = state.data
  return (
    <main className="screen">
      <div className="stack">
        <TopBar
          fallback="/groups"
          right={
            <IconButton label={t('gsettings.title')} onClick={() => navigate(`/groups/${group.id}/settings`)}>
              <DotsThree size={22} weight="bold" />
            </IconButton>
          }
        />
        <Body group={group} />
      </div>
    </main>
  )
}
