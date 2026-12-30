import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { useMotionValue, useReducedMotion } from 'framer-motion'
import { STATIONS } from '../data/content.js'

const Ctx = createContext(null)
export const useJourney = () => useContext(Ctx)

// Turns scroll position into a route position: 0 is the first station, 1 the
// second, and so on. The 3D train and the nav rail both read this one value.
export function JourneyProvider({ children }) {
  const progress = useMotionValue(0)
  const [active, setActive] = useState(0)
  const [paused, setPaused] = useState(false)
  const reduced = !!useReducedMotion()
  const [trailer, setTrailer] = useState(false)
  const world = useRef(null)
  const tops = useRef([])

  useEffect(() => {
    const read = () => {
      const t = tops.current
      const y = window.scrollY + window.innerHeight * 0.4
      let u = 0
      for (let i = 0; i < t.length - 1; i++) if (y >= t[i]) u = i + Math.min(1, (y - t[i]) / (t[i + 1] - t[i]))
      const start = (window.innerHeight * 0.4) / (t[1] || 1) // so the page top is exactly station 0
      if (u < 1) u = Math.max(0, (u - start) / (1 - start))
      progress.set(u)
      setActive(t.reduce((a, top, i) => (y >= top ? i : a), 0))
    }
    const measure = () => {
      tops.current = STATIONS.map((s) => { const e = document.getElementById(s.id); return e ? e.getBoundingClientRect().top + window.scrollY : 0 })
      read()
    }
    // Decorations rest while their section is off screen
    const io = new IntersectionObserver((es) => es.forEach((e) => e.target.classList.toggle('asleep', !e.isIntersecting)), { rootMargin: '120px' })
    document.querySelectorAll('main > *').forEach((e) => io.observe(e))
    const ro = new ResizeObserver(measure)
    ro.observe(document.body)
    measure()
    window.addEventListener('scroll', read, { passive: true })
    window.addEventListener('resize', measure)
    return () => { ro.disconnect(); io.disconnect(); window.removeEventListener('scroll', read); window.removeEventListener('resize', measure) }
  }, [progress])

  const go = useCallback((id) => {
    const el = document.getElementById(id)
    if (!el) return
    window.scrollTo({ top: id === 'home' ? 0 : el.getBoundingClientRect().top + window.scrollY - (document.querySelector('.nav')?.offsetHeight ?? 92) - 14, behavior: reduced ? 'auto' : 'smooth' })
    el.focus({ preventScroll: true })
  }, [reduced])

  const value = useMemo(() => ({ progress, active, go, paused, setPaused, reduced, world, trailer, setTrailer }), [progress, active, go, paused, reduced, trailer])
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
