import { LINKS, UPDATES } from '../data/content.js'
import { Pic } from '../components/Art.jsx'
import { Icon, Rise, Shot, Station, SteamButton } from '../components/ui.jsx'

export default function Updates() {
  return (
    <Station id="updates" tone="tone-mine" title="News from the mine shaft" intro="Announcements from the developers, newest first."
      aside={<a className="btn btn-line" href={LINKS.news} target="_blank" rel="noreferrer">All news on Steam<Icon name="out" size={16} /></a>}>
      <div className="news">
        {UPDATES.map((u, i) => (
          <Rise key={u.iso} delay={i * 0.08} className="full"><a className="story" href={u.url} target="_blank" rel="noreferrer">
            <Shot file={u.shot} alt="" />
            <div><time dateTime={u.iso}>{u.date}</time><h3>{u.title}</h3><p>{u.text}</p><span className="more">Read on Steam<Icon name="out" size={16} /></span></div>
          </a></Rise>
        ))}
        <Rise delay={0.16} className="full"><div className="story next">
          <span className="shot"><Pic name="works" alt="A striped barrier closes unfinished track inside a mine" w={960} h={540} /></span>
          <div><h3>Track under construction</h3><p>The next dispatch lands here. The planned release is 2027 and no exact day has been announced.</p><SteamButton>Get notified</SteamButton></div>
        </div></Rise>
      </div>
    </Station>
  )
}
