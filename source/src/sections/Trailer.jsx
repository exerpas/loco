import { useRef } from 'react'
import { motion, useScroll, useTransform } from 'framer-motion'
import { TRAILER } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import { Icon } from '../components/ui.jsx'

const poster = 'visual/trailer/trailer-poster.webp'

// Open-air picture house: the screen tilts up to face you as it scrolls in
export default function Trailer() {
  const ref = useRef(null)
  const { reduced, setTrailer } = useJourney()
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start end', 'center center'] })
  const rotateX = useTransform(scrollYProgress, [0, 1], [reduced ? 0 : 26, 0])
  const scale = useTransform(scrollYProgress, [0, 1], [reduced ? 1 : 0.86, 1])
  return (
    <section ref={ref} id="trailer" className="cinema" aria-labelledby="trailer-title" data-see-through>
      <motion.div className="screen" style={{ rotateX, scale, transformPerspective: 1400 }}>
        <div className="marquee"><h2 id="trailer-title">Tonight on the open range</h2><span className="bulbs" aria-hidden="true">{Array.from({ length: 24 }, (_, i) => <i key={i} />)}</span></div>
        <button type="button" className="canvas" onClick={() => setTrailer(true)} aria-label={`Watch trailer, ${TRAILER.length}`}>
          <img src={poster} alt="" width="1920" height="1080" loading="lazy" decoding="async" />
          <span className="watch"><Icon name="play" size={26} />Watch Trailer<small>{TRAILER.length}</small></span>
        </button>
        <i className="post l" aria-hidden="true" /><i className="post r" aria-hidden="true" />
      </motion.div>
    </section>
  )
}
