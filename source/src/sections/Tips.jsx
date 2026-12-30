import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { CRATES } from '../data/content.js'
import { Station } from '../components/ui.jsx'

export default function Tips() {
  const [open, setOpen] = useState([1])
  const flip = (i) => setOpen((o) => (o.includes(i) ? o.filter((n) => n !== i) : [...o, i]))
  const all = open.length === CRATES.length
  return (
    <Station id="tips" tone="tone-sunset" title="Crack open the cargo" intro="Every crate hides a tip for your first run or a true story about the game."
      aside={<button className="btn btn-line" type="button" onClick={() => setOpen(all ? [] : CRATES.map((_, i) => i))}>{all ? 'Nail them shut' : 'Open them all'}</button>}>
      <ul className="crates">
        {CRATES.map((c, i) => { const on = open.includes(i); return (
          <li key={c.title}>
            <button type="button" data-sound="crate" className={`crate ${on ? 'open' : ''}`} aria-expanded={on} onClick={() => flip(i)}>
              <span className="inside"><small>{c.kind}</small><b>{c.title}</b><span>{on ? c.text : ''}</span></span>
              <AnimatePresence initial={false}>
                {!on && <motion.span className="lid" exit={{ y: -150, rotate: i % 2 ? 24 : -24, opacity: 0 }} initial={{ y: -90, opacity: 0 }} animate={{ y: 0, rotate: 0, opacity: 1 }} whileHover={{ rotate: [0, -1.6, 1.6, 0], y: -5 }} transition={{ duration: 0.38 }}><i /><b>{c.kind}</b></motion.span>}
              </AnimatePresence>
            </button>
          </li>
        ) })}
      </ul>
      <div className="haul"><span role="status">{open.length} of {CRATES.length} crates opened</span><div><motion.i animate={{ width: `${(open.length / CRATES.length) * 100}%` }} /></div></div>
    </Station>
  )
}
