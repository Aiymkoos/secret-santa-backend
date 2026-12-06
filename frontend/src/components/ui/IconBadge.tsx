import type { ReactNode } from 'react'
import './ui.css'

export function IconBadge({ children }: { children: ReactNode }) {
  return (
    <div className="icon-badge" aria-hidden="true">
      {children}
    </div>
  )
}
