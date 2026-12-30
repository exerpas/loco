import { motion, useScroll, useTransform } from 'framer-motion'
import { useJourney } from '../lib/journey.jsx'
import { DownloadButton, Icon, SteamButton } from '../components/ui.jsx'

const logo = 'visual/logo/logo.webp'

export default function Hero() {
  const { reduced, setTrailer } = useJourney()
  const { scrollY } = useScroll()
  const lift = useTransform(scrollY, [0, 800], [0, reduced ? 0 : -140])
  return (
    <section id="home" tabIndex={-1} className="hero" data-see-through aria-labelledby="home-title">
      <motion.div className="hero-copy" style={{ y: lift }} data-see-through>
        <h1 id="home-title"><img src={logo} alt="Loco: Rails &amp; Tails" width="1040" height="659" fetchpriority="high" /></h1>
        <p>Chaotic Wild West co-op for one to four animal heroes. Lay the rails, fight off the bandits and get the cargo to the next station on time.</p>
        <div className="cta"><SteamButton big /><DownloadButton big /><button type="button" className="btn btn-big btn-cream" onClick={() => setTrailer(true)}><Icon name="play" />Watch Trailer</button></div>
      </motion.div>
    </section>
  )
}
