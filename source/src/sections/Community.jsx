import { LINKS, SOCIALS } from '../data/content.js'
import { Pic } from '../components/Art.jsx'
import { Icon, Rise, Station, Tilt } from '../components/ui.jsx'

export default function Community() {
  const [discord, ...rest] = SOCIALS
  const places = [...rest,
    { name: 'Steam discussions', url: LINKS.discussions, note: 'Questions and feedback', icon: 'e_talk' },
    { name: 'Email', url: `mailto:${LINKS.email}`, note: LINKS.email, icon: 'e_mail' }]
  return (
    <Station id="community" tone="tone-dusk" title="Join the crew" intro="Meet other engineers and talk straight to the people building the game.">
      <div className="crew">
        <Rise tilt={-1} className="full"><Tilt className="poster" max={3}>
          <a href={discord.url} target="_blank" rel="noreferrer">
            <div className="pic"><Pic name="wanted" alt="A beaver, a fox, a raccoon and a rabbit pose on a station platform beside an empty spot marked with a hat and a question mark" w={1120} h={720} /></div>
            <div className="poster-copy"><strong>Wanted</strong><span>One more tail for the crew</span><em>Join the Discord<Icon name="out" size={18} /></em></div>
          </a>
        </Tilt></Rise>
        <ul className="lines">
          {places.map((s, i) => <li key={s.name}><Rise delay={i * 0.04} className="full"><a href={s.url} {...(s.url.startsWith('mailto') ? {} : { target: '_blank', rel: 'noreferrer' })}>
            <Pic name={s.icon} w={288} h={288} /><span><b>{s.name}</b><small>{s.note}</small></span><Icon name="out" size={20} />
          </a></Rise></li>)}
        </ul>
      </div>
    </Station>
  )
}
