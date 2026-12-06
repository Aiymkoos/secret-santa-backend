import { useLayoutEffect, useState, type RefObject } from 'react'

/** Масштаб, при котором блок width×height целиком помещается в контейнер (но не больше 1). */
export function useFitScale(ref: RefObject<HTMLElement | null>, width: number, height: number) {
  const [scale, setScale] = useState(1)

  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const update = () => {
      const { clientWidth, clientHeight } = el
      if (clientWidth && clientHeight) setScale(Math.min(1, clientWidth / width, clientHeight / height))
    }
    update()
    const observer = new ResizeObserver(update)
    observer.observe(el)
    return () => observer.disconnect()
  }, [ref, width, height])

  return scale
}
