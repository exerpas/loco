import { useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { FAQ, SPECS } from '../data/content.js'
import { Icon, Station } from '../components/ui.jsx'

export default function Faq() {
  const [open, setOpen] = useState(0)
  return (
    <Station id="faq" tone="tone-paper" title="Ask the ticket office">
      <div className="faq">
        <div>
          {FAQ.map((f, i) => (
            <div key={f.q} className={`qa ${open === i ? 'open' : ''}`}>
              <h3><button type="button" id={`q${i}`} aria-expanded={open === i} aria-controls={`a${i}`} onClick={() => setOpen(open === i ? -1 : i)}>{f.q}<span><Icon name="down" size={18} /></span></button></h3>
              <AnimatePresence initial={false}>{open === i && <motion.div id={`a${i}`} role="region" aria-labelledby={`q${i}`} initial={{ height: 0 }} animate={{ height: 'auto' }} exit={{ height: 0 }} transition={{ duration: 0.25 }}><p>{f.a}</p></motion.div>}</AnimatePresence>
            </div>
          ))}
        </div>
        <div className="specs">
          <h3>What your PC needs</h3>
          <table><thead><tr>{SPECS[0].map((h, i) => <th key={i} scope="col">{h || <span className="sr">Part</span>}</th>)}</tr></thead><tbody>{SPECS.slice(1).map((r) => <tr key={r[0]}><th scope="row">{r[0]}</th><td>{r[1]}</td><td>{r[2]}</td></tr>)}</tbody></table>
        </div>
      </div>
    </Station>
  )
}
