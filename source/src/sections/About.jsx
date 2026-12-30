import { useState } from 'react'
import { motion } from 'framer-motion'
import { FACTS, MECHANICS } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import { Pic, art } from '../components/Art.jsx'
import { Rise, Station } from '../components/ui.jsx'
import { play, playWhistle } from '../lib/sound.js'

const N = 6
const MISSING = [1, 2, 4]

// Tiny playable taste of the main job: fill the gaps, then the train can pass
function LayTheTrack() {
  const { reduced } = useJourney()
  const [laid, setLaid] = useState([])
  const done = laid.length === MISSING.length
  const lay = (i) => { const n = [...laid, i]; setLaid(n); play('hammer', { rate: 0.94 + n.length * 0.06 }); if (n.length === MISSING.length) setTimeout(playWhistle, 350) }
  return (
    <div className="lay" style={{ '--strip': `url(${art('strip')})`, '--track': `url(${art('lay_track')})` }}>
      <div className="lay-top"><h3>Build the rails</h3><p aria-live="polite">{done ? 'Track complete. The train is through.' : `${MISSING.length - laid.length} ${MISSING.length - laid.length === 1 ? 'gap' : 'gaps'} left. Tap to lay the missing track.`}</p></div>
      <div className="lay-line">
        {Array.from({ length: N }, (_, i) => MISSING.includes(i) && !laid.includes(i)
          ? <button key={i} type="button" data-sound="none" onClick={() => lay(i)} aria-label={`Lay missing track, piece ${i + 1}`}><span>+</span></button>
          : <motion.i key={i} initial={MISSING.includes(i) ? { y: -60, rotate: -14 } : false} animate={{ y: 0, rotate: 0 }} transition={{ type: 'spring', stiffness: 420, damping: 15 }} />)}
        <motion.div className="lay-train" initial={false} animate={{ left: done ? '106%' : '-3%' }} transition={done ? { duration: reduced ? 0 : 2.6, ease: [0.5, 0, 0.6, 1], delay: 0.35 } : { duration: 0 }}>
          <img src={art('lay_train')} alt="" width="1200" height="500" draggable="false" />
        </motion.div>
      </div>
      {done && <button type="button" className="btn btn-teal" onClick={() => setLaid([])}>Pull it up and go again</button>}
    </div>
  )
}

export default function About() {
  return (
    <Station id="about" tone="tone-wood" title="The train will not wait for you" intro="Loco: Rails & Tails is a race against time with a fight on top. Your crew has to get the train to the next station with every piece of expected cargo, and the line is never quite finished.">
      <LayTheTrack />
      <ul className="mechanics">
        {MECHANICS.map((m, i) => (
          <li key={m.id}><Rise delay={i * 0.06} tilt={i % 2 ? 2 : -2}><div className="mech"><div className="pic"><Pic name={m.id} alt={m.alt} /></div><div className="mech-copy"><h3>{m.title}</h3><p>{m.text}</p></div></div></Rise></li>
        ))}
      </ul>
      <dl className="facts">{FACTS.map((f) => <div key={f.label}><dt>{f.label}</dt><dd>{f.n}</dd></div>)}</dl>
    </Station>
  )
}
