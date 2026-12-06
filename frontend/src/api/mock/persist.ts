/** Маленькое хранилище в localStorage для мок-данных. Не нужно, когда подключён бэкенд. */
export function persisted<T>(key: string, seed: () => T) {
  const storageKey = `santa_mock_${key}`
  let value: T
  try {
    const raw = localStorage.getItem(storageKey)
    value = raw ? (JSON.parse(raw) as T) : seed()
  } catch {
    value = seed()
  }
  return {
    get: () => value,
    set(next: T) {
      value = next
      try {
        localStorage.setItem(storageKey, JSON.stringify(next))
      } catch {
        /* ignore */
      }
    },
    save() {
      this.set(value)
    },
  }
}
