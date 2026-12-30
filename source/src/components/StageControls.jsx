import { useEffect, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useJourney } from '../lib/journey.jsx'
import { listen, play, playWhistle, setSound, useSound } from '../lib/sound.js'
import { Icon } from './ui.jsx'

const DIALS = [['music', 'Music'], ['ambience', 'Ambience'], ['effects', 'Train and effects']]

export default function StageControls() {
  const { paused, setPaused, reduced, world, active } = useJourney()
  const sound = useSound()
  const [open, setOpen] = useState(false)
  const box = useRef(null)
  const first = useRef(true)

  useEffect(() => listen(() => world.current?.sound()), [world])
  // Every station rings its bell when the train gets there
  useEffect(() => { if (first.current) { first.current = false; return } play('bell', { every: 6, rate: 0.94 + (active % 3) * 0.06 }) }, [active])
  useEffect(() => {
    if (!open) return
    const shut = (e) => (e.type === 'keydown' ? e.key === 'Escape' : !box.current.contains(e.target)) && setOpen(false)
    window.addEventListener('pointerdown', shut); window.addEventListener('keydown', shut)
    return () => { window.removeEventListener('pointerdown', shut); window.removeEventListener('keydown', shut) }
  }, [open])

  return (
    <div className={`controls ${active === 0 ? 'at-home' : ''}`} ref={box}>
      <AnimatePresence>
        {open && (
          <motion.div id="mixer" className="mixer" role="group" aria-label="Sound settings" initial={{ opacity: 0, x: 24, scale: 0.92 }} animate={{ opacity: 1, x: 0, scale: 1 }} exit={{ opacity: 0, x: 24, scale: 0.92 }} transition={{ type: 'spring', stiffness: 380, damping: 28 }}>
            <button type="button" className={`btn ${sound.on ? 'btn-brass' : 'btn-cream'}`} aria-pressed={sound.on} onClick={() => setSound({ on: !sound.on })}><Icon name={sound.on ? 'sound' : 'mute'} />{sound.on ? 'Sound is on' : 'Sound is off'}</button>
            {DIALS.map(([k, name]) => (
              <label key={k}><span>{name}</span><input type="range" min="0" max="1" step="0.05" value={sound[k]} disabled={!sound.on} style={{ '--v': `${sound[k] * 100}%` }} onChange={(e) => { setSound({ [k]: +e.target.value }); if (k === 'effects') play('tap', { every: 0.12 }) }} /></label>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
      <button className="round" type="button" title="Sound" aria-label="Sound settings" aria-expanded={open} aria-controls="mixer" onClick={() => setOpen(!open)}><Icon name={sound.on ? 'sound' : 'mute'} size={22} /></button>
      <button className="round at-home-only" type="button" data-sound="none" title="Blow the whistle" aria-label="Blow the whistle" onClick={() => { playWhistle(); world.current?.whistle() }}><Icon name="whistle" size={22} /></button>
      {!reduced && <button className="round at-home-only" type="button" title={paused ? 'Resume motion' : 'Pause motion'} aria-label={paused ? 'Resume background motion' : 'Pause background motion'} onClick={() => setPaused(!paused)}><Icon name={paused ? 'play' : 'pause'} /></button>}
    </div>
  )
}
