import { Link } from 'react-router-dom'

const LINKS = ['/', '/register', '/login', '/forgot', '/forgot/sent', '/profile', '/invite/DEMO', '/invite/BAD', '/groups', '/groups/new', '/groups/join', '/groups/1', '/groups/2', '/groups/3', '/groups/1/invite', '/groups/1/settings', '/groups/1/edit', '/groups/1/members', '/groups/1/members/3', '/groups/2/wishlist', '/groups/1/wishlist', '/groups/2/wishlist/new', '/groups/2/wishlist/1', '/groups/2/wishlist/avoid', '/groups/1/draw', '/groups/1/draw/exclusions', '/groups/2/recipient', '/groups/1/recipient', '/groups/2/recipient/bought', '/groups/2/recipient/wishlist', '/groups/2/chat', '/groups/3/chat', '/groups/3/chat/santa', '/groups/2/chat/santa', '/groups/3/status', '/groups/3/status/confirm', '/groups/3/progress', '/groups/1/progress', '/groups/2/reveal', '/groups/3/reveal', '/groups/3/reveal/list', '/groups/3/reveal/pair/1', '/groups/3/reveal/thanks', '/settings', '/settings/profile', '/settings/notifications', '/settings/language', '/settings/delete', '/settings/delete?variant=plain', '/system/offline', '/system/error', '/system/loading', '/groups/2/ideas', '/groups/2/wishlist/new?url=https://kaspi.kz/shop/p/jbl-tune-770nc', '/groups/2/delivery', '/groups/2/delivery/send', '/groups/2/pool/new', '/groups/2/pool', '/groups/1/import', '/groups/1/import/preview', '/notifications', '/telegram', '/telegram/bot', '/telegram/invite']

/** Список экранов для быстрой проверки верстки. Доступен только в dev. */
export default function DevScreens() {
  return (
    <main className="screen">
      <div className="screen__main">
        <h1 className="title title--h2">Экраны</h1>
        <ul className="dev-list">
          {LINKS.map((to) => (
            <li key={to}>
              <Link to={to}>{to}</Link>
            </li>
          ))}
        </ul>
      </div>
    </main>
  )
}
