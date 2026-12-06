import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { authApi } from '../api/auth'
import { getToken, saveToken } from './tokenStorage'

interface AuthState {
  token: string | null
  isAuthed: boolean
  signIn: (token: string) => void
  signOut: () => void
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getToken())

  // Внутри Telegram Mini App входим автоматически по подписанным данным Telegram (initData).
  useEffect(() => {
    const webApp = window.Telegram?.WebApp
    const initData = webApp?.initData
    if (getToken() || !initData) return
    let alive = true
    authApi
      .telegramMiniApp(initData)
      .then(({ access_token }) => {
        if (!alive) return
        saveToken(access_token)
        setToken(access_token)
      })
      .catch(() => undefined)
    return () => {
      alive = false
    }
  }, [])

  const signIn = useCallback((value: string) => {
    saveToken(value)
    setToken(value)
  }, [])

  const signOut = useCallback(() => {
    saveToken(null)
    setToken(null)
  }, [])

  const value = useMemo(
    () => ({ token, isAuthed: Boolean(token), signIn, signOut }),
    [token, signIn, signOut],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
