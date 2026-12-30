import { MODES } from '../data/content.js'
import { Pic } from '../components/Art.jsx'
import { Depth, Rise, Station, Tilt } from '../components/ui.jsx'

export default function Modes() {
  return (
    <Station id="modes" tone="tone-swamp" title="Pick your carriage" intro="Three ways to ride, all listed on the game’s Steam page.">
      <ul className="modes">
        {MODES.map((m, i) => (
          <li key={m.id}><Rise delay={i * 0.08} className="full">
            <Tilt className="ticket">
              <div className="ticket-art pic"><Pic name={m.id} alt={m.alt} w={1000} h={720} /></div>
              <Depth z={26} className="ticket-body">
                <h3>{m.title}</h3><p className="line-in">{m.line}</p><p>{m.text}</p>
                <div className="seats" aria-label={m.seats === 1 ? 'One player' : 'Up to four players'} role="img">{[0, 1, 2, 3].map((n) => <i key={n} className={n < m.seats ? 'on' : ''} />)}<span>{m.seats === 1 ? '1 player' : 'Up to 4 players'}</span></div>
              </Depth>
            </Tilt>
          </Rise></li>
        ))}
      </ul>
      <p className="ribbon"><b>Friends far away?</b> Steam also lists Remote Play Together, which streams a local session to people elsewhere.</p>
    </Station>
  )
}
