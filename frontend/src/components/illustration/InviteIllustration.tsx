import { useState } from 'react'
import { GiftIcon } from '../icons'
import './invite.css'

const AVATARS = [
  { id: 1, size: 33, left: 53, top: 175, tint: '#c9806f' },
  { id: 2, size: 29, left: 184, top: 144, tint: '#e2cca3' },
  { id: 3, size: 27, left: 154, top: 29, tint: '#a85a4c' },
  { id: 4, size: 29, left: 48, top: 51, tint: '#f3afa6' },
]

function Ring({ size, left, top, r, opacity, seed }: { size: number; left: number; top: number; r: number; opacity?: number; seed: number }) {
  const c = size / 2
  const id = `rough-${seed}`
  return (
    <svg
      className="invite-art__ring"
      style={{ left, top, opacity }}
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <filter id={id} x="-10%" y="-10%" width="120%" height="120%">
          <feTurbulence type="fractalNoise" baseFrequency="0.0185" numOctaves="3" seed="7919" result="n" />
          <feDisplacementMap in="SourceGraphic" in2="n" scale="16" />
        </filter>
      </defs>
      <circle cx={c} cy={c} r={r} stroke="#E2CCA3" strokeWidth="2" strokeLinecap="round" filter={`url(#${id})`} />
    </svg>
  )
}

function Avatar({ id, size, left, top, tint }: (typeof AVATARS)[number]) {
  const [failed, setFailed] = useState(false)
  // PNG из Figma уже содержит белую обводку 2px, поэтому он на 4px больше круга
  if (!failed) {
    return (
      <img
        className="invite-art__photo"
        src={`/assets/invite/avatar-${id}.png`}
        alt=""
        style={{ width: size + 4, height: size + 4, left: left - 2, top: top - 2 }}
        onError={() => setFailed(true)}
      />
    )
  }
  return <div className="invite-art__avatar" style={{ width: size, height: size, left, top, background: tint }} />
}

export function InviteIllustration() {
  return (
    <div className="invite-art" aria-hidden="true">
      <Ring size={271} left={-15} top={-16} r={126.5} opacity={0.2} seed={1} />
      <Ring size={193} left={24} top={23} r={87.5} seed={2} />
      <div className="invite-art__gift">
        <GiftIcon />
      </div>
      {AVATARS.map((a) => (
        <Avatar key={a.id} {...a} />
      ))}
    </div>
  )
}
