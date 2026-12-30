import { useRef, useState } from 'react'
import { motion, useMotionTemplate, useMotionValue, useScroll, useSpring, useTransform } from 'framer-motion'
import { DOWNLOAD, LINKS } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'

const steam = 'visual/logo/steam.png'

export const shotUrl = (name, full) => `visual/screenshots/${name}${full ? '-full' : ''}.webp`

const PATHS = {
  play: <path d="M7 4.5v15l13-7.5z" fill="currentColor" stroke="none" />,
  close: <path d="M5 5l14 14M19 5L5 19" />,
  left: <path d="M15 4l-8 8 8 8" />,
  right: <path d="M9 4l8 8-8 8" />,
  out: <path d="M8 5h11v11M19 5L6 18" />,
  menu: <path d="M3 6h18M3 12h18M3 18h18" />,
  pause: <path d="M8 5v14M16 5v14" />,
  expand: <path d="M4 10V4h6M20 14v6h-6M4 4l7 7M20 20l-7-7" />,
  full: <path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" />,
  heart: <path d="M12 20S4 14.6 4 9a4.3 4.3 0 0 1 8-2.2A4.3 4.3 0 0 1 20 9c0 5.6-8 11-8 11z" fill="currentColor" stroke="none" />,
  whistle: <path d="M3 9h11l7-3v6l-4 .6A6 6 0 1 1 5.5 12L3 12zM10 3v3M6 4l1 2" />,
  sound: <><path d="M4 9.5v5h3.500L12 19V5L7.500 9.500z" fill="currentColor" /><path d="M15.500 9a4 4 0 0 1 0 6M18 6.200a8 8 0 0 1 0 11.600" /></>,
  mute: <><path d="M4 9.5v5h3.500L12 19V5L7.500 9.500z" fill="currentColor" /><path d="M16 9.500l5 5M21 9.500l-5 5" /></>,
  down: <path d="M12 4v15M6 13l6 6 6-6" />,
}
export const Icon = ({ name, size = 20 }) => (
  <svg className="icon" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{PATHS[name]}</svg>
)

export function SteamButton({ big, children = 'Wishlist on Steam' }) {
  return <a className={`btn btn-brass ${big ? 'btn-big' : ''}`} href={LINKS.steam} target="_blank" rel="noreferrer"><img className="steam-logo" src={steam} alt="" width="26" height="26" />{children}</a>
}

// Every Download button looks in the same place. LOCO_DOWNLOAD may leave out the extension,
// then the first file that exists wins.
const KINDS = ['zip', 'exe', 'msi', 'rar', '7z', 'dmg', 'apk']
let found
// A page opened from a folder may not look at files, but a player that rejects one for its contents proves it exists
const onDisk = (path) => new Promise((ok) => { const a = new Audio(); a.preload = 'metadata'; a.onloadedmetadata = () => ok(true); a.onerror = () => ok(a.error.message === ''); a.src = path })
const there = (path) => location.protocol === 'file:' ? onDisk(path) : fetch(path, { method: 'HEAD', cache: 'no-store' }).then((r) => r.ok && !/text\/html/.test(r.headers.get('content-type') || '')).catch(() => false)
async function findFile() {
  if (found || /^https?:/i.test(DOWNLOAD)) return (found ||= DOWNLOAD)
  const paths = /\.\w{2,4}$/.test(DOWNLOAD) ? [DOWNLOAD] : KINDS.map((k) => `${DOWNLOAD}.${k}`)
  const ok = await Promise.all(paths.map(there))
  return (found = paths[ok.indexOf(true)])
}

export function DownloadButton({ big }) {
  const [note, setNote] = useState('')
  const get = async () => {
    const file = await findFile()
    if (!file) { setNote('The file is not here yet. Check back soon.'); setTimeout(() => setNote(''), 3800); return }
    const a = document.createElement('a')
    a.href = file; a.download = ''; document.body.append(a); a.click(); a.remove()
  }
  return <span className="get"><button type="button" className={`btn btn-teal ${big ? 'btn-big' : ''}`} onClick={get}><Icon name="down" />Download</button>{note && <span role="status">{note}</span>}</span>
}

// Card that leans toward the cursor. Children marked with a depth pop forward.
export function Tilt({ children, className = '', max = 9, ...rest }) {
  const { reduced } = useJourney()
  const ref = useRef(null)
  const x = useMotionValue(0), y = useMotionValue(0)
  const rx = useSpring(useTransform(y, [-0.5, 0.5], [max, -max]), { stiffness: 220, damping: 18 })
  const ry = useSpring(useTransform(x, [-0.5, 0.5], [-max, max]), { stiffness: 220, damping: 18 })
  const gx = useTransform(x, (v) => `${(v + 0.5) * 100}%`), gy = useTransform(y, (v) => `${(v + 0.5) * 100}%`)
  const shine = useMotionTemplate`radial-gradient(420px circle at ${gx} ${gy}, rgba(255,255,255,.28), transparent 60%)`
  const move = (e) => {
    if (reduced || e.pointerType !== 'mouse') return
    const r = ref.current.getBoundingClientRect()
    x.set((e.clientX - r.left) / r.width - 0.5); y.set((e.clientY - r.top) / r.height - 0.5)
  }
  return (
    <motion.div ref={ref} className={`tilt ${className}`} style={{ rotateX: rx, rotateY: ry, transformPerspective: 900 }} onPointerMove={move} onPointerLeave={() => { x.set(0); y.set(0) }} {...rest}>
      {children}
      <motion.span className="shine" style={{ background: shine }} aria-hidden="true" />
    </motion.div>
  )
}
export const Depth = ({ z = 30, className = '', children }) => <div className={className} style={{ transform: `translateZ(${z}px)` }}>{children}</div>

// Entrance that only moves things. Text is never hidden while it waits.
export const Rise = ({ children, delay = 0, tilt = 0, className = '' }) => (
  <motion.div className={className} initial={{ y: 46, rotate: tilt }} whileInView={{ y: 0, rotate: 0 }} viewport={{ once: true, margin: '0px 0px -8% 0px' }} transition={{ type: 'spring', stiffness: 120, damping: 17, delay }}>{children}</motion.div>
)

// Stretch of open track between two stations with a sign swinging in the wind
export function Crossing({ next, line }) {
  const ref = useRef(null)
  const { reduced } = useJourney()
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start end', 'end start'] })
  const swing = useSpring(useTransform(scrollYProgress, [0, 0.25, 0.5, 0.75, 1], [-9, 6, -4, 5, -7]), { stiffness: 60, damping: 7 })
  return (
    <div ref={ref} className="crossing" data-see-through>
      <motion.div className="hanger" style={{ rotate: reduced ? 0 : swing }}>
        <i /><i />
        <p><small>Next stop</small>{next}</p>
        <span>{line}</span>
      </motion.div>
    </div>
  )
}

// A station is a section with a board-like panel floating over the 3D world
export function Station({ id, tone, title, intro, children, aside }) {
  return (
    <section id={id} tabIndex={-1} className="station" aria-labelledby={`${id}-title`}>
      <div className={`board ${tone}`}>
        <b className="bolts" aria-hidden="true"><i /><i /><i /><i /></b>
        <header>
          <div><h2 id={`${id}-title`}>{title}</h2>{intro && <p className="intro">{intro}</p>}</div>
          {aside}
        </header>
        {children}
      </div>
    </section>
  )
}

export const Shot = ({ file, alt, full, className = '', eager }) => (
  <span className={`shot ${className}`}><img src={shotUrl(file, full)} alt={alt} loading={eager ? 'eager' : 'lazy'} decoding="async" width="880" height="495" /></span>
)
