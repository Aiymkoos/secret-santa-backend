import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { AuthProvider } from './auth/AuthContext'
import { I18nProvider } from './i18n'
import './styles/tokens.css'
import './styles/global.css'

// Telegram Mini App: сообщаем клиенту, что интерфейс готов (вне Telegram объекта нет).
try {
  window.Telegram?.WebApp?.ready()
  window.Telegram?.WebApp?.expand?.()
} catch {
  /* не в Telegram */
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <I18nProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </I18nProvider>
    </BrowserRouter>
  </StrictMode>,
)
