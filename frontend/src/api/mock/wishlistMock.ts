import { ApiError } from '../http'
import type { WishItem, WishItemPayload, Wishlist, AboutMe } from '../types'
import { delay } from './delay'
import { persisted } from './persist'
import { store } from './store'

const seed = (): Record<string, Wishlist> => ({
  '1': { items: [{ id: 1, title: 'Наушники', url: 'https://shop.kz/headphones', price: 30000, comment: '', photo: null }], avoid: '' },
  '2': {
    items: [
      { id: 1, title: 'Наушники', url: 'https://shop.kz/headphones', price: 30000, comment: '', photo: null },
      { id: 2, title: 'Книга «Атомные привычки»', url: '', price: 8000, comment: '', photo: null },
      { id: 3, title: 'Свечи', url: '', price: null, comment: 'без аромата', photo: null },
    ],
    avoid: 'Алкоголь, парфюм, сладкое',
  },
})

const db = persisted<Record<string, Wishlist>>('wishlists', seed)

function list(groupId: number): Wishlist {
  const all = db.get()
  return (all[String(groupId)] ??= { items: [], avoid: '' })
}

function sync(groupId: number) {
  db.save()
  store.update(groupId, { my_wishlist_count: list(groupId).items.length })
}

const about = new Map<number, AboutMe>()

export const mockWishlist = {
  async get(groupId: number): Promise<Wishlist> {
    await delay(250)
    return structuredClone(list(groupId))
  },
  async add(groupId: number, payload: WishItemPayload): Promise<WishItem> {
    await delay()
    const wl = list(groupId)
    const item: WishItem = { ...payload, id: Date.now() }
    wl.items.push(item)
    sync(groupId)
    return item
  },
  async update(groupId: number, itemId: number, payload: WishItemPayload): Promise<WishItem> {
    await delay()
    const wl = list(groupId)
    const item = wl.items.find((i) => i.id === itemId)
    if (!item) throw new ApiError(404, 'Item not found')
    Object.assign(item, payload)
    sync(groupId)
    return item
  },
  async remove(groupId: number, itemId: number): Promise<void> {
    await delay()
    const wl = list(groupId)
    wl.items = wl.items.filter((i) => i.id !== itemId)
    sync(groupId)
  },
  async getAbout(groupId: number): Promise<AboutMe> {
    await delay(100)
    return about.get(groupId) ?? { sizes: '', interests: '' }
  },
  async setAbout(groupId: number, value: AboutMe): Promise<void> {
    await delay(200)
    about.set(groupId, value)
  },
  async setAvoid(groupId: number, avoid: string): Promise<void> {
    await delay(200)
    list(groupId).avoid = avoid
    sync(groupId)
  },
}
