import { LINKS, SOCIALS } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import { DownloadButton, SteamButton } from '../components/ui.jsx'

const logo = 'visual/logo/logo-light.webp'

export default function Footer() {
  const { go } = useJourney()
  return (
    <footer className="footer">
      <div className="buffer" aria-hidden="true" />
      <div className="foot-in">
        <div className="foot-main"><img className="foot-logo" src={logo} alt="Loco: Rails &amp; Tails" width="900" height="564" loading="lazy" decoding="async" /><p className="last">End of the line.<br />Start of the wishlist.</p><div className="pair"><SteamButton big /><DownloadButton big /></div></div>
        <div><h2>Follow</h2>{SOCIALS.map((s) => <a key={s.name} href={s.url} target="_blank" rel="noreferrer">{s.name}</a>)}</div>
        <div><h2>On Steam</h2><a href={LINKS.steam} target="_blank" rel="noreferrer">Store page</a><a href={LINKS.hub} target="_blank" rel="noreferrer">Community hub</a><a href={LINKS.news} target="_blank" rel="noreferrer">News</a></div>
        <div><h2>Contact</h2><a href={`mailto:${LINKS.email}`}>{LINKS.email}</a><h2 className="gap">Credits</h2><p>Developed and published by Hot Potato Games.</p></div>
      </div>
      <div className="fine"><p>Design prototype, not the official website. Loco: Rails &amp; Tails and its trademarks belong to Hot Potato Games. Steam is a trademark of Valve Corporation.</p><button type="button" onClick={() => go('home')}>Back to the first station</button></div>
    </footer>
  )
}
