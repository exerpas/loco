import { useCallback, useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { LINKS, TRAILER } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import { holdSound } from '../lib/sound.js'
import { Icon } from './ui.jsx'
import Dialog from './Dialog.jsx'

const poster = 'visual/trailer/trailer-poster.webp'

function Film({ onClose }) {
  const video = useRef(null)
  const { world } = useJourney()
  const [state, setState] = useState('loading') // loading, ready, error

  useEffect(() => {
    const w = world.current
    holdSound(true); w?.hold(true) // the 3D world rests while the film runs
    const v = video.current
    v.play().catch(() => {}) // if autoplay is refused, the controls are right there
    return () => { v.pause(); w?.hold(false); holdSound(false) }
  }, [world])

  const close = useCallback(() => {
    // fade the sound with the picture instead of cutting it
    const v = video.current
    const from = v.volume
    let i = 0
    const id = setInterval(() => { i++; v.volume = Math.max(0, from * (1 - i / 8)); if (i >= 8) { clearInterval(id); v.pause() } }, 28)
    onClose()
  }, [onClose])
  const full = () => { const v = video.current; (v.requestFullscreen?.() ?? Promise.resolve(v.webkitEnterFullscreen?.())).catch?.(() => {}) }

  return (
    <Dialog label={TRAILER.title} onClose={close} wide>
      <div className="film">
        <video ref={video} src={TRAILER.src} poster={poster} controls playsInline preload="auto" onCanPlay={() => setState('ready')} onWaiting={() => setState('loading')} onPlaying={() => setState('ready')} onError={() => setState('error')} />
        {state === 'loading' && <span className="reel" role="status"><i /><span className="sr">Loading trailer</span></span>}
        {state === 'error' && <p className="film-error">The trailer could not load here. <a href={LINKS.steam} target="_blank" rel="noreferrer">Watch it on Steam</a></p>}
      </div>
      <div className="dialog-bar"><h3>{TRAILER.title}</h3><p>{TRAILER.note}</p><button className="btn btn-brass" type="button" onClick={full}><Icon name="full" size={18} />Full screen</button></div>
    </Dialog>
  )
}

export default function TrailerPlayer() {
  const { trailer, setTrailer } = useJourney()
  const close = useCallback(() => setTrailer(false), [setTrailer])
  return <AnimatePresence>{trailer && <motion.div key="t"><Film onClose={close} /></motion.div>}</AnimatePresence>
}
