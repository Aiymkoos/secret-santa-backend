import type { AppNotification, DeliveryAddress, GiftIdea, LinkPreview, Pool, PoolPayload } from '../types'
import { delay } from './delay'
import { persisted } from './persist'

const IDEAS: GiftIdea[][] = [
  [
    { id: 1, title: 'Умная колонка', price: 25000, note: 'к наушникам из вишлиста' },
    { id: 2, title: 'Набор для чая', price: 12000 },
    { id: 3, title: 'Плед из флиса', price: 15000 },
  ],
  [
    { id: 4, title: 'Подставка для телефона', price: 6000 },
    { id: 5, title: 'Настольная игра', price: 18000 },
    { id: 6, title: 'Термос', price: 9000, note: 'без сладкого и алкоголя' },
  ],
]
let round = 0

const delivery = persisted<Record<string, DeliveryAddress>>('delivery', () => ({}))
const pools = persisted<Record<string, Pool>>('pools', () => ({
  '2': {
    gift: 'колонка',
    url: '',
    target: 25000,
    participants: 5,
    contributions: [
      { member: 'Айгерим', amount: 5000 },
      { member: 'Данияр', amount: 5000 },
      { member: 'Тимур', amount: 5000 },
    ],
  },
}))

const notifications: AppNotification[] = [
  { id: 1, kind: 'draw', title: 'Жеребьёвка прошла', text: 'Откройте приложение, чтобы узнать, кому вы дарите.', when: 'Сегодня, 10:00', unread: true },
  { id: 2, kind: 'chat', title: 'Новое сообщение', text: 'Ваш получатель ответил в анонимном чате.', when: 'Вчера, 21:14', unread: true },
  { id: 3, kind: 'reminder', title: 'До вручения 3 дня', text: '25 декабря обмен подарками. Не забудьте купить подарок.', when: '22 дек', unread: true },
  { id: 4, kind: 'received', title: 'Подарок получен', text: 'Получатель отметил подарок и сказал спасибо.', when: '20 дек', unread: false },
]

export const mockBonus = {
  /** Подбор идей: каждый вызов отдаёт следующую подборку */
  async ideas(): Promise<GiftIdea[]> {
    await delay(1600)
    return IDEAS[round++ % IDEAS.length] ?? []
  },
  async linkPreview(): Promise<LinkPreview> {
    await delay(1500)
    return { title: 'Наушники JBL Tune 770NC', price: 29990, comment: 'Чёрные', photo: null }
  },
  async getDelivery(groupId: number): Promise<DeliveryAddress | null> {
    await delay(200)
    return delivery.get()[String(groupId)] ?? null
  },
  async saveDelivery(groupId: number, address: DeliveryAddress): Promise<void> {
    await delay()
    delivery.get()[String(groupId)] = address
    delivery.save()
  },
  async getPool(groupId: number): Promise<Pool | null> {
    await delay(250)
    return structuredClone(pools.get()[String(groupId)] ?? null)
  },
  async createPool(groupId: number, payload: PoolPayload): Promise<Pool> {
    await delay()
    const pool: Pool = { gift: payload.gift, url: payload.url, target: payload.target, participants: Math.max(1, payload.participants.split(',').filter((x) => x.trim()).length), contributions: [] }
    pools.get()[String(groupId)] = pool
    pools.save()
    return pool
  },
  async contribute(groupId: number, amount: number): Promise<void> {
    await delay()
    const pool = pools.get()[String(groupId)]
    if (!pool) return
    pool.contributions.push({ member: 'Вы', amount })
    pools.save()
  },
  async notifications(): Promise<AppNotification[]> {
    await delay(200)
    return structuredClone(notifications)
  },
  async importMembers(): Promise<void> {
    await delay(800)
  },
}
