import { Fragment, useRef, type CSSProperties, type ReactNode } from 'react'
import { useFitScale } from '../../hooks/useFitScale'
import './tree.css'

// Иллюстрация «ёлка из полароидов» с экрана Welcome (Figma: Вход / Welcome → Illustration).
// Координаты — центры элементов в системе фрейма иллюстрации 354×542; Y0 — сдвиг, чтобы обрезать пустоту сверху.
const ART_W = 354
const ART_H = 400
const Y0 = 70

interface PlacedProps {
  cx: number
  cy: number
  w: number
  h: number
  rotate?: number
  children: ReactNode
}

function Placed({ cx, cy, w, h, rotate = 0, children }: PlacedProps) {
  const style: CSSProperties = {
    left: cx - w / 2,
    top: cy - Y0 - h / 2,
    width: w,
    height: h,
    transform: rotate ? `rotate(${rotate}deg)` : undefined,
  }
  return (
    <div className="tree__item" style={style}>
      {children}
    </div>
  )
}

function Sparkle({ size, opacity }: { size: number; opacity: number }) {
  const c = size / 2
  const d = size * 0.11
  const path = `M${c} 0L${c + d} ${c - d}L${size} ${c}L${c + d} ${c + d}L${c} ${size}L${c - d} ${c + d}L0 ${c}L${c - d} ${c - d}L${c} 0Z`
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} fill="none" aria-hidden="true">
      <path d={path} fill="#F3ECE0" opacity={opacity} />
    </svg>
  )
}

// Фото экспортированы из Figma уже с наклоном (прозрачные углы), поэтому крутим только белую рамку,
// а картинку ставим по центру фото внутри рамки без поворота. Размеры — px @1x (файлы @2x).
const POLAROIDS = [
  { n: 1, cx: 180.63, cy: 202.69, rotate: -10, w: 103, h: 94.5 },
  { n: 2, cx: 234.52, cy: 265.07, rotate: 5, w: 97, h: 88 },
  { n: 3, cx: 180.84, cy: 347, rotate: -9, w: 101.5, h: 93.5 },
  { n: 4, cx: 83.85, cy: 355.68, rotate: -2, w: 93, h: 83.5 },
  { n: 5, cx: 267.85, cy: 359.68, rotate: 2, w: 93, h: 83.5 },
  { n: 6, cx: 139.63, cy: 263.69, rotate: 10, w: 103, h: 94.5 },
]

const SPARKLES = [
  { cx: 57, cy: 165, size: 14, opacity: 0.9 },
  { cx: 302, cy: 153, size: 18, opacity: 0.95 },
  { cx: 337, cy: 247, size: 10, opacity: 0.8 },
  { cx: 25, cy: 247, size: 12, opacity: 0.8 },
  { cx: 342, cy: 350, size: 12, opacity: 0.8 },
  { cx: 9, cy: 367, size: 8, opacity: 0.6 },
  { cx: 282, cy: 107, size: 10, opacity: 0.7 },
  { cx: 95, cy: 113, size: 10, opacity: 0.7 },
]

const STROKE = '#E2CCA3'

export function TreeIllustration() {
  const boxRef = useRef<HTMLDivElement>(null)
  const scale = useFitScale(boxRef, ART_W, ART_H)

  return (
    <div className="tree" ref={boxRef} aria-hidden="true">
      <div className="tree__art" style={{ transform: `translate(-50%, -50%) scale(${scale})` }}>
        {/* контур ёлки */}
        <Placed cx={176} cy={279.5} w={322} h={281}>
          <svg width="322" height="281" viewBox="0 0 322 281" fill="none">
            <path
              d="M147 274C98.3333 266 49.6667 266 1 274C16.2834 235.654 38.2834 201.654 67 172C56.4667 168.4 47.1333 170.4 39 178C55.1849 141.978 77.8515 110.644 107 84C97.8 81.2 89.8 83.2 83 90C102.984 55.0605 128.984 25.3938 161 1C180.984 35.9395 206.984 65.6062 239 90C229.8 92.8 221.8 90.8 215 84C231.185 120.022 253.852 151.356 283 178C272.467 181.6 263.133 179.6 255 172C270.283 210.346 292.283 244.346 321 274C272.333 282 223.667 282 175 274"
              stroke={STROKE}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </Placed>

        {/* горшок */}
        <Placed cx={176} cy={443} w={64} h={44}>
          <svg width="64" height="44" viewBox="0 0 64 44" fill="none">
            <path
              d="M2 4C2.00025 4.58873 2.08421 6.20949 4.4699 13.4075C5.08801 15.2725 5.59465 16.323 6.45508 18.9092C7.31552 21.4955 8.56096 25.569 9.38978 28.0971C10.5098 31.5135 11.1709 33.0648 11.6047 35.0924C11.8465 36.4249 12.1322 38.3735 12.3635 39.6095C12.5949 40.8454 12.7633 41.3095 13 42H48M48 43C48 42.9655 48.0081 42.1335 48.0444 40.795C48.0643 40.0571 48.8716 37.9439 51.1979 32.9776C52.668 29.839 55.3477 25.7371 56.9064 23.0143C59.0882 19.203 59.8892 16.9467 60.5723 15.2037C61.0983 14.0878 61.7276 13.0343 62.3941 11.9476C62.6589 11.5092 62.7745 11.3005 63 11C62.6309 10.8426 61.5829 10.2256 60.6458 9.45884C59.3863 8.42836 56.4554 7.22141 53.3642 5.59599C51.65 4.69469 49.4732 3.98217 47.6923 3.38671C45.9114 2.79124 44.5497 2.42236 41.3437 2.18501C38.1378 1.94765 33.1289 1.85299 29.295 1.67147C25.461 1.48994 22.9539 1.22443 20.9647 1.0916C18.9755 0.958772 17.5803 0.966682 15.7665 1.13977C11.7488 1.52319 8.89457 2.03871 7.8064 2.15665C6.13018 2.33831 4.41976 3.3476 3.1311 3.53848C2.55118 3.63727 2.0458 3.80702 1.6424 4.04162C1.4469 4.16707 1.27011 4.3055 1 4.58236"
              stroke={STROKE}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </Placed>

        {/* звезда на макушке */}
        <Placed cx={173.27} cy={115.5} w={65} h={79}>
          <svg width="65" height="79" viewBox="0 0 65 79" fill="none" stroke={STROKE} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M32.0002 1L32.0002 78" />
            <path d="M20.0002 46L45.0002 21" />
            <path d="M20.0002 21L45.0002 46" />
            <path d="M1.00024 41.9313L63.534 24" />
          </svg>
        </Placed>

        {/* ствол */}
        <Placed cx={175.5} cy={390.5} w={31} h={79}>
          <svg width="31" height="79" viewBox="0 0 31 79" fill="none">
            <path
              d="M1 74L1 5C1 2.79086 2.79086 1 5 1H26C28.2091 1 30 2.79086 30 5L30 74C30 76.2091 28.2091 78 26 78H5C2.79086 78 1 76.2091 1 74Z"
              fill="#6F1611"
              stroke={STROKE}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </Placed>

        {/* полароиды: белая рамка + фото */}
        {POLAROIDS.map(({ n, cx, cy, rotate, w, h }) => {
          const rad = (rotate * Math.PI) / 180
          // центр фото смещён от центра рамки на 10px вверх (4px сверху против 24px снизу)
          const px = cx + 10 * Math.sin(rad)
          const py = cy - 10 * Math.cos(rad)
          return (
            <Fragment key={n}>
              <Placed cx={cx} cy={cy} w={98} h={108} rotate={rotate}>
                <div className="tree__card" />
              </Placed>
              <Placed cx={px} cy={py} w={w} h={h}>
                <img
                  className="tree__photo"
                  src={`/assets/welcome/photo-${n}.png`}
                  alt=""
                  draggable={false}
                  width={w}
                  height={h}
                />
              </Placed>
            </Fragment>
          )
        })}

        {/* линия на горшке */}
        <Placed cx={175.93} cy={437.62} w={36} h={5}>
          <svg width="36" height="5" viewBox="0 0 36 5" fill="none">
            <path
              d="M1.00012 1.06397C1.2757 1.10255 2.78416 1.64699 9.29677 2.61107C13.4482 3.22562 20.9176 3.04964 25.4292 3.04307C31.313 3.03451 33.1658 2.38925 33.9276 2.03346C34.2411 1.8638 34.4062 1.71625 34.5373 1.54718C34.6685 1.3781 34.7608 1.19198 34.8558 1.00021"
              stroke={STROKE}
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </Placed>

        {/* искры */}
        {SPARKLES.map(({ cx, cy, size, opacity }) => (
          <Placed key={`${cx}-${cy}`} cx={cx} cy={cy} w={size} h={size}>
            <Sparkle size={size} opacity={opacity} />
          </Placed>
        ))}
      </div>
    </div>
  )
}
