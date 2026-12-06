import { Link } from 'react-router-dom'
import { useI18n } from '../../i18n'
import './ui.css'

interface FooterAuthLinkProps {
  /** login: «Уже есть аккаунт? Войти»; signup: «Ещё нет аккаунта? Создать аккаунт» */
  type: 'login' | 'signup'
  search?: string
}

export function FooterAuthLink({ type, search = '' }: FooterAuthLinkProps) {
  const { t } = useI18n()
  const isLogin = type === 'login'
  return (
    <p className="footer-link">
      {t(isLogin ? 'auth.haveAccount' : 'auth.noAccount')}{' '}
      <Link to={{ pathname: isLogin ? '/login' : '/register', search }}>
        {t(isLogin ? 'auth.login' : 'auth.createAccount')}
      </Link>
    </p>
  )
}
