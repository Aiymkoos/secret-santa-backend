// Типы — по памятке. Точные схемы смотреть в /docs запущенного бэкенда
// и поправить здесь при расхождении (поля name/email/password — предположение).

export interface TokenResponse {
  access_token: string
  token_type?: string
}

export interface RegisterPayload {
  name: string
  email: string
  password: string
  language?: 'kk' | 'ru' | 'en'
}

export interface LoginPayload {
  email: string
  password: string
}

export interface UserProfile {
  id?: number
  name: string
  email?: string
  avatar_url?: string | null
  language?: 'kk' | 'ru' | 'en'
  telegram_id?: number | null
}

export interface UpdateProfilePayload {
  name?: string
  avatar_url?: string | null
  language?: 'kk' | 'ru' | 'en'
}

/** Превью приглашения: GET /groups/invite/{code}. Поля — по памятке, сверить с /docs. */
export interface InvitePreview {
  name: string
  is_open?: boolean
  organizer_name?: string
  members_count: number
  gift_date?: string
  budget?: number
  currency?: string
}

export interface JoinedGroup {
  id: number
}

/* ---------- Группы (эндпоинты предполагаемые, сверить с /docs бэкенда) ---------- */
export type GroupStatus = 'collecting' | 'drawn' | 'gift_day'

export interface Member {
  id: number
  name: string
  avatar_url?: string | null
  role: 'organizer' | 'member' | 'unknown'
  wishlist_count: number
  /** ISO-дата вступления */
  joined_at: string
}

export interface Group {
  id: number
  name: string
  organizer_name: string
  is_organizer: boolean
  status: GroupStatus
  /** ISO-даты (YYYY-MM-DD) */
  draw_date: string
  gift_date: string
  budget: number | null
  currency: string
  description: string
  invite_code: string
  members: Member[]
  purchased_count: number
  received_count: number
  my_wishlist_count: number
  /** Есть только после жеребьёвки */
  recipient?: { id: number; name: string; avatar_url?: string | null }
  /** Я отметил подарок купленным */
  my_gift_bought?: boolean
  /** Я подтвердил получение подарка */
  my_gift_received?: boolean
}

export interface GroupPayload {
  name: string
  draw_date: string
  gift_date: string
  budget: number | null
  description: string
}

/* ---------- Вишлист ---------- */
export interface WishItem {
  id: number
  title: string
  url: string
  /** Примерная цена, ₸ */
  price: number | null
  comment: string
  /** URL фото (загрузка файлов на сервер не описана в памятке) */
  photo?: string | null
  shops?: { kaspi?: string; wildberries?: string }
}

export interface Wishlist {
  items: WishItem[]
  /** «Не дарить»: что точно не нужно */
  avoid: string
  /** Размеры и интересы получателя (приходят только дарителю) */
  about?: AboutMe
}

export interface AboutMe {
  sizes: string
  interests: string
}

export type WishItemPayload = Omit<WishItem, 'id'>

/* ---------- Жеребьёвка ---------- */
export interface ExclusionPair {
  id: number
  a: number
  b: number
  reason: string
}

export interface DrawPreview {
  /** Участники без вишлиста */
  missing: Member[]
  /** Если не пусто, жеребьёвка невозможна: участники с самым большим числом исключений */
  conflicts: { member: Member; count: number }[]
}

/* ---------- Чат (анонимный) ---------- */
/** giver: я Санта, пишу получателю. recipient: я получатель, переписываюсь со своим Сантой. */
export type ChatThread = 'giver' | 'recipient'

export interface ChatMessage {
  id: number
  mine: boolean
  text: string
  /** ISO-время */
  sent_at: string
  status: 'sent' | 'delivered' | 'read' | 'failed'
}

/* ---------- Статусы подарков ---------- */
export type GiftState = 'waiting' | 'bought' | 'received'

export interface GroupProgress {
  purchased: number
  received: number
  total: number
  members: { id: number; name: string; state: GiftState }[]
}

/* ---------- Раскрытие ---------- */
export interface RevealPair {
  id: number
  giver: string
  recipient: string
  /** Что подарили (из вишлиста получателя) */
  gift: string | null
  /** Открытка-благодарность от получателя */
  thanks: string | null
}

/* ---------- Бонусы (эндпоинты предполагаемые) ---------- */
export interface GiftIdea {
  id: number
  title: string
  price: number
  note?: string
}

export interface LinkPreview {
  title: string
  price: number | null
  comment: string
  photo: string | null
}

export interface DeliveryAddress {
  city: string
  point: string
  phone: string
  comment: string
}

export interface PoolContribution {
  member: string
  amount: number
  mine?: boolean
  /** Участник сам отметил, что передал деньги (подтверждения нет) */
  paid?: boolean
}

export interface Pool {
  gift: string
  url: string
  target: number
  contributions: PoolContribution[]
  participants: number
}

export interface PoolPayload {
  gift: string
  url: string
  target: number
  participants: string
}

export interface ImportRow {
  name: string
  email: string
  department: string
}

export interface AppNotification {
  id: number
  kind: 'draw' | 'chat' | 'reminder' | 'received'
  title: string
  text: string
  when: string
  unread: boolean
}
