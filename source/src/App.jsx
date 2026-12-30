import { MotionConfig } from 'framer-motion'
import { JourneyProvider } from './lib/journey.jsx'
import Nav from './components/Nav.jsx'
import TrainStage from './components/TrainStage.jsx'
import StageControls from './components/StageControls.jsx'
import { Crossing } from './components/ui.jsx'
import TrailerPlayer from './components/TrailerPlayer.jsx'
import Hero from './sections/Hero.jsx'
import Trailer from './sections/Trailer.jsx'
import About from './sections/About.jsx'
import Modes from './sections/Modes.jsx'
import Gallery from './sections/Gallery.jsx'
import Updates from './sections/Updates.jsx'
import Tips from './sections/Tips.jsx'
import Community from './sections/Community.jsx'
import Faq from './sections/Faq.jsx'
import Footer from './sections/Footer.jsx'

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <JourneyProvider>
        <TrainStage />
        <Nav />
        <main>
          <Hero />
          <Trailer />
          <About />
          <Crossing next="Game Modes" line="Mind the lily pads" />
          <Modes />
          <Crossing next="Gallery" line="Wrap up warm" />
          <Gallery />
          <Crossing next="Updates" line="Lamps on, please" />
          <Updates />
          <Crossing next="Tips & Fun Facts" line="Bring a crowbar" />
          <Tips />
          <Crossing next="Community" line="Room for one more" />
          <Community />
          <Crossing next="FAQ" line="Last stop tonight" />
          <Faq />
        </main>
        <Footer />
        <StageControls />
        <TrailerPlayer />
      </JourneyProvider>
    </MotionConfig>
  )
}
