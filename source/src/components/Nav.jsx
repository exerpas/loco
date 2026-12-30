import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion, useMotionValue, useTransform } from 'framer-motion'
import { STATIONS } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import NavTrain from './NavTrain.jsx'
import { art } from './Art.jsx'
import { setSound, useSound } from '../lib/sound.js'
import { DownloadButton, Icon, SteamButton } from './ui.jsx'

const logo = 'visual/logo/logo-small.webp'

// The nav is the progress bar: links are stations on a rail, and a small
// engine drives from one to the next as the page scrolls.
export default function Nav() {
  const { progress, active, go, paused, setPaused, reduced } = useJourney()
  const [open, setOpen] = useState(false)
  const [stops, setStops] = useState([])
  const line = useRef(null)
  const x = useMotionValue(0)

  useEffect(() => {
    const el = line.current
    const measure = () => {
      const w = el.clientWidth
      const links = [...el.querySelectorAll('a')]
      const wide = links[0]?.offsetWidth > 0
      let k = 0
      const pts = STATIONS.map((s, i) => {
        if (!wide) return 30 + (i / (STATIONS.length - 1)) * (w - 60)
        if (!s.nav) return null
        const a = links[k++]
        return a.offsetLeft + a.offsetWidth / 2
      })
      setStops(pts.map((p, i) => p ?? (pts[i - 1] + pts[i + 1]) / 2))
    }
    const ro = new ResizeObserver(measure)
    ro.observe(el)
    document.fonts?.ready.then(measure)
    return () => ro.disconnect()
  }, [])

  useEffect(() => {
    if (!stops.length) return
    const set = (u) => { const i = Math.min(stops.length - 2, Math.floor(u)); x.set(stops[i] + (stops[i + 1] - stops[i]) * (u - i)) }
    set(progress.get())
    return progress.on('change', set)
  }, [stops, progress, x])

  useEffect(() => {
    if (!open) return
    const esc = (e) => e.key === 'Escape' && setOpen(false)
    window.addEventListener('keydown', esc)
    return () => window.removeEventListener('keydown', esc)
  }, [open])

  const jump = (id) => (e) => { e.preventDefault(); setOpen(false); go(id) }
  const current = STATIONS[active].nav ? active : active + 1
  const sound = useSound()
  const unit = typeof window !== 'undefined' && window.innerWidth <= 1080 ? 7.4 : 10.4
  const width = useTransform(x, (v) => Math.max(0, v))

  return (
    <nav className="nav" aria-label="Main">
      <div className="nav-in">
        <a className="mark" href="#home" onClick={jump('home')} aria-label="Loco: Rails & Tails, back to top"><img src={logo} alt="" width="260" height="161" /></a>
        <div className="line" ref={line}>
          <div className="links">
            {STATIONS.map((s, i) => s.nav && <a key={s.id} href={`#${s.id}`} onClick={jump(s.id)} aria-current={i === current ? 'location' : undefined}>{s.nav}</a>)}
          </div>
          <div className="rail" aria-hidden="true" style={{ '--track': `url(${art('nav_track')})`, '--k': `${unit}px` }}>
            {stops.map((p, i) => <b key={i} className={`${i <= active ? 'on' : ''} ${i === active ? 'here' : ''}`} style={{ left: p }}><img src={art('nav_stop')} alt="" /><img src={art('nav_go')} alt="" /></b>)}
            <motion.i className="done" style={{ width }} />
            <NavTrain x={x} unit={unit} />
          </div>
        </div>
        <div className="nav-cta"><SteamButton>Wishlist</SteamButton><DownloadButton /></div>
        <button className="burger" type="button" aria-expanded={open} aria-controls="menu" aria-label={open ? 'Close menu' : 'Open menu'} onClick={() => setOpen(!open)}><Icon name={open ? 'close' : 'menu'} size={24} /></button>
      </div>
      <AnimatePresence>
        {open && (
          <motion.div id="menu" className="sheet" initial={{ y: -24, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: -24, opacity: 0 }}>
            {STATIONS.map((s) => <a key={s.id} href={`#${s.id}`} onClick={jump(s.id)}>{s.nav || 'Tips & Fun Facts'}</a>)}
            <SteamButton />
            <DownloadButton />
            <button type="button" className="btn btn-line" onClick={() => setSound({ on: !sound.on })}><Icon name={sound.on ? 'sound' : 'mute'} />{sound.on ? 'Turn sound off' : 'Turn sound on'}</button>
            {!reduced && <button type="button" className="btn btn-line" onClick={() => setPaused(!paused)}><Icon name={paused ? 'play' : 'pause'} />{paused ? 'Resume background motion' : 'Pause background motion'}</button>}
          </motion.div>
        )}
      </AnimatePresence>
    </nav>
  )
}
