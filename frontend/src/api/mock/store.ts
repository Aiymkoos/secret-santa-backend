import type { Group, GroupPayload } from '../types'

/**
 * Мок-хранилище. Живёт в localStorage, чтобы данные переживали перезагрузку страницы.
 * Когда появится бэкенд, этот файл вместе с папкой mock/ просто не используется (USE_MOCKS=false).
 */
const KEY = 'santa_mock_db_v1'

interface Db {
  groups: Group[]
  nextId: number
}

const year = new Date().getFullYear()

function member(id: number, name: string, wishlist_count: number, role: 'organizer' | 'member' = 'member') {
  return { id, name, role, wishlist_count, joined_at: `${year}-12-05` }
}

function seed(): Db {
  const base = {
    organizer_name: 'Айгерим',
    currency: 'KZT',
    budget: 30000,
    draw_date: `${year}-12-20`,
    gift_date: `${year}-12-25`,
    description: 'Правила, место встречи',
    purchased_count: 0,
    received_count: 0,
    my_wishlist_count: 3,
  }
  return {
    nextId: 4,
    groups: [
      {
        ...base,
        id: 1,
        name: 'Офис 2026',
        is_organizer: true,
        status: 'collecting',
        invite_code: 'XMAS-4821',
        members: [
          member(1, 'Айгерим', 3, 'organizer'),
          member(2, 'Мадина', 2),
          member(3, 'Данияр', 0),
          member(4, 'Тимур', 1),
          member(5, 'Алия', 4),
          member(6, 'Ербол', 0),
          member(7, 'Дина', 0),
          member(8, 'Арман', 3),
        ],
      },
      {
        ...base,
        id: 2,
        name: 'Семья',
        is_organizer: false,
        status: 'drawn',
        invite_code: 'FAM-1907',
        purchased_count: 3,
        recipient: { id: 2, name: 'Мадина' },
        members: [member(1, 'Айгерим', 3, 'organizer'), member(2, 'Мадина', 2), member(3, 'Данияр', 3), member(4, 'Тимур', 2), member(5, 'Арман', 3)],
      },
      {
        ...base,
        id: 3,
        name: 'Друзья',
        is_organizer: true,
        status: 'gift_day',
        invite_code: 'FRND-5530',
        purchased_count: 9,
        received_count: 2,
        recipient: { id: 2, name: 'Мадина' },
        members: Array.from({ length: 12 }, (_, i) => member(i + 1, ['Арман', 'Мадина', 'Данияр', 'Тимур', 'Алия', 'Ербол', 'Дина', 'Нурлан', 'Асем', 'Руслан', 'Салтанат', 'Бауыржан'][i] ?? 'Гость', 2, i === 0 ? 'organizer' : 'member')),
      },
    ],
  }
}

function load(): Db {
  try {
    const raw = localStorage.getItem(KEY)
    if (raw) return JSON.parse(raw) as Db
  } catch {
    /* ignore */
  }
  return seed()
}

let db = load()

function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(db))
  } catch {
    /* ignore */
  }
}

export const store = {
  list: () => db.groups,
  get: (id: number) => db.groups.find((g) => g.id === id),
  findByCode: (code: string) => db.groups.find((g) => g.invite_code.toLowerCase() === code.trim().toLowerCase()),
  create(payload: GroupPayload, organizerName: string): Group {
    const id = db.nextId++
    const group: Group = {
      id,
      ...payload,
      organizer_name: organizerName,
      is_organizer: true,
      status: 'collecting',
      currency: 'KZT',
      invite_code: `XMAS-${String(1000 + Math.floor(Math.random() * 9000))}`,
      members: [{ id: 1, name: organizerName, role: 'organizer', wishlist_count: 0, joined_at: new Date().toISOString().slice(0, 10) }],
      purchased_count: 0,
      received_count: 0,
      my_wishlist_count: 0,
    }
    db.groups.push(group)
    save()
    return group
  },
  update(id: number, patch: Partial<Group>) {
    const group = db.groups.find((g) => g.id === id)
    if (group) Object.assign(group, patch)
    save()
    return group
  },
  remove(id: number) {
    db.groups = db.groups.filter((g) => g.id !== id)
    save()
  },
  reset() {
    db = seed()
    save()
  },
  save,
}
