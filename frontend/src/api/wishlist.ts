import { USE_MOCKS } from './config'
import { request } from './http'
import { mockWishlist } from './mock/wishlistMock'
import type { AboutMe, WishItem, WishItemPayload, Wishlist } from './types'

export type ServerWish = { id: number; title: string; link: string | null; comment: string | null; is_anti_wish: boolean; marketplace_links?: { kaspi?: string; wildberries?: string } }
export function adaptWishes(items: ServerWish[]): Wishlist {
  return {
    items: items.filter((w) => !w.is_anti_wish).map((w) => {
      // Цена хранится в тексте комментария («Цена: N ₸»): достаём её обратно, чтобы не дублировать при правке.
      const raw = w.comment ?? ''
      const match = raw.match(/(?:^|\n)Цена: (\d+) ₸\s*$/)
      return { id: w.id, title: w.title, url: w.link ?? '', price: match ? Number(match[1]) : null, comment: match ? raw.slice(0, match.index).trim() : raw, photo: null, shops: w.marketplace_links }
    }),
    avoid: items.filter((w) => w.is_anti_wish).map((w) => w.title).join('\n'),
  }
}
function payloadFor(w: WishItemPayload) {
  const price = w.price == null ? '' : `Цена: ${w.price} ₸`
  return { title: w.title, link: w.url || null, comment: [w.comment, price].filter(Boolean).join('\n') || null, is_anti_wish: false }
}
export const wishlistApi = {
  async get(groupId: number): Promise<Wishlist> {
    if (USE_MOCKS) return mockWishlist.get(groupId)
    return adaptWishes(await request<ServerWish[]>(`/groups/${groupId}/wishlist`))
  },
  async add(groupId: number, payload: WishItemPayload): Promise<WishItem> {
    if (USE_MOCKS) return mockWishlist.add(groupId, payload)
    const wish = await request<ServerWish>(`/groups/${groupId}/wishlist`, { method: 'POST', body: payloadFor(payload) })
    return adaptWishes([wish]).items[0]
  },
  async update(groupId: number, itemId: number, payload: WishItemPayload): Promise<WishItem> {
    if (USE_MOCKS) return mockWishlist.update(groupId, itemId, payload)
    const wish = await request<ServerWish>(`/groups/${groupId}/wishlist/${itemId}`, { method: 'PATCH', body: payloadFor(payload) })
    return adaptWishes([wish]).items[0]
  },
  remove(groupId: number, itemId: number): Promise<void> {
    if (USE_MOCKS) return mockWishlist.remove(groupId, itemId)
    return request<void>(`/groups/${groupId}/wishlist/${itemId}`, { method: 'DELETE' })
  },
  async getAbout(groupId: number): Promise<AboutMe> {
    if (USE_MOCKS) return mockWishlist.getAbout(groupId)
    const data = await request<{ sizes: string | null; interests: string | null }>(`/groups/${groupId}/me`)
    return { sizes: data.sizes ?? '', interests: data.interests ?? '' }
  },
  async setAbout(groupId: number, value: AboutMe): Promise<void> {
    if (USE_MOCKS) return mockWishlist.setAbout(groupId, value)
    await request(`/groups/${groupId}/me`, { method: 'PUT', body: { sizes: value.sizes || null, interests: value.interests || null } })
  },
  async setAvoid(groupId: number, avoid: string): Promise<void> {
    if (USE_MOCKS) return mockWishlist.setAvoid(groupId, avoid)
    const path = `/groups/${groupId}/wishlist`
    const previous = (await request<ServerWish[]>(path)).filter((w) => w.is_anti_wish)
    const wanted = new Set(avoid.split('\n').map((line) => line.trim()).filter(Boolean))
    const current = new Set(previous.map((w) => w.title))
    for (const title of wanted) {
      if (!current.has(title)) await request(path, { method: 'POST', body: { title, link: null, comment: null, is_anti_wish: true } })
    }
    for (const wish of previous) {
      if (!wanted.has(wish.title)) await request(`${path}/${wish.id}`, { method: 'DELETE' })
    }
  },
}
