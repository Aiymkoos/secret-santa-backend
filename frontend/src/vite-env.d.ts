/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL?: string
  readonly VITE_USE_MOCKS?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}

interface TelegramWebApp {
  initData: string
  initDataUnsafe?: { start_param?: string }
  ready: () => void
  expand?: () => void
}

interface Window {
  Telegram?: { WebApp?: TelegramWebApp }
}
