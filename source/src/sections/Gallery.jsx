import { useCallback, useRef, useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { LINKS, SHOTS, TRAILER } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import Dialog from '../components/Dialog.jsx'
import { Icon, Shot, Station } from '../components/ui.jsx'

const poster = 'visual/trailer/trailer-poster.webp'

export default function Gallery() {
  const { reduced, setTrailer } = useJourney()
  const strip = useRef(null)
  const [at, setAt] = useState(0)
  const [zoom, setZoom] = useState(null)
  const slide = (i) => {
    const n = Math.max(0, Math.min(SHOTS.length - 1, i))
    const el = strip.current.children[n]
    strip.current.scrollTo({ left: el.offsetLeft - (strip.current.clientWidth - el.clientWidth) / 2, behavior: reduced ? 'auto' : 'smooth' })
  }
  const onScroll = () => {
    const s = strip.current, mid = s.scrollLeft + s.clientWidth / 2
    let best = 0
    ;[...s.children].forEach((c, i) => { const b = s.children[best]; if (Math.abs(c.offsetLeft + c.clientWidth / 2 - mid) < Math.abs(b.offsetLeft + b.clientWidth / 2 - mid)) best = i })
    setAt(best)
  }
  const step = useCallback((d) => setZoom((z) => (z + d + SHOTS.length) % SHOTS.length), [])
  const close = useCallback(() => setZoom(null), [])
  const z = zoom === null ? null : SHOTS[zoom]

  return (
    <Station id="gallery" tone="tone-ice" title="Views from the window" intro="Drag, swipe or use the arrows. Pick any frame to see it larger."
      aside={<div className="arrows" data-sound="flap"><button className="round" type="button" onClick={() => slide(at - 1)} disabled={at === 0} aria-label="Previous picture"><Icon name="left" /></button><button className="round" type="button" onClick={() => slide(at + 1)} disabled={at === SHOTS.length - 1} aria-label="Next picture"><Icon name="right" /></button></div>}>
      <ul className="strip" data-sound="flap" ref={strip} onScroll={onScroll} aria-label="Pictures">
        {SHOTS.map((s, i) => (
          <li key={s.title} className={i === at ? 'now' : ''}>
            <button type="button" onClick={() => setZoom(i)} aria-label={`Enlarge: ${s.title}`} onKeyDown={(e) => { if (e.key === 'ArrowRight') slide(i + 1); if (e.key === 'ArrowLeft') slide(i - 1) }}>
              <Shot file={s.file} alt={s.alt} /><b>{s.title}<Icon name="expand" size={18} /></b>
            </button>
          </li>
        ))}
      </ul>
      <div className="pips" aria-hidden="true">{SHOTS.map((s, i) => <i key={s.title} className={i === at ? 'on' : ''} />)}</div>
      <button type="button" className="reel-card" onClick={() => setTrailer(true)}>
        <span className="shot"><img src={poster} alt="" loading="lazy" width="1920" height="1080" /><span className="bigplay"><Icon name="play" size={26} /></span></span>
        <span className="cap"><b>{TRAILER.title}</b>See the rails, the bandits and the chaos in motion.<em>Watch Trailer</em></span>
      </button>
      <AnimatePresence>
        {z && (
          <Dialog key="zoom" label={z.title} onClose={close} onStep={step}>
            <Shot key={zoom} className="film" file={z.file} full alt={z.alt} eager />
            <div className="dialog-bar">
              <button className="round" type="button" onClick={() => step(-1)} aria-label="Previous"><Icon name="left" /></button>
              <h3>{z.title}</h3><p>{zoom + 1} of {SHOTS.length}</p>
              <a className="btn btn-brass" href={LINKS.steam} target="_blank" rel="noreferrer">See it on Steam<Icon name="out" size={16} /></a>
              <button className="round" type="button" onClick={() => step(1)} aria-label="Next"><Icon name="right" /></button>
            </div>
          </Dialog>
        )}
      </AnimatePresence>
    </Station>
  )
}
