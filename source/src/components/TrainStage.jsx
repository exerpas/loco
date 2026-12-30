import { useEffect, useRef, useState } from 'react'
import { useMotionValueEvent } from 'framer-motion'
import { STATIONS } from '../data/content.js'
import { useJourney } from '../lib/journey.jsx'
import { packSound, play, playCannon, playWhistle, startSound } from '../lib/sound.js'

const logo = 'visual/logo/logo.webp'

// Fixed canvas behind the page. The 3D world loads after the first paint.
export default function TrainStage() {
  const canvas = useRef(null)
  const veil = useRef(null)
  const shown = useRef(performance.now()) // the board stays up long enough to be seen
  const { progress, paused, reduced, world } = useJourney()
  const [state, setState] = useState('loading')
  const [pct, setPct] = useState(0)
  // The opening: loading board, then the train film, then steam that hides the change to the page
  const [scene, setScene] = useState(() => (reduced ? null : 'load'))
  const live = useRef(scene)
  const go = (s) => { live.current = s; setScene(s) }
  const steam = () => {
    if (!live.current || live.current === 'steam' || live.current === 'ready' || live.current === 'clear') return
    go('steam')
    play('burst')
    // Everything that changes between film and page changes while the steam is solid
    setTimeout(() => {
      const to = document.getElementById(window.location.hash.slice(1))
      if (to && to.id !== 'home') to.scrollIntoView(); else window.scrollTo(0, 0)
      go('ready'); world.current?.finish()
      setTimeout(() => { go('clear'); setTimeout(() => go(null), 1300) }, 260)
    }, 660)
  }

  useEffect(() => {
    if (!live.current) return
    history.scrollRestoration = 'manual'
    window.scrollTo(0, 0)
    const late = setTimeout(() => live.current === 'load' && steam(), 60000) // only if the 3D world never arrives
    const key = (e) => e.key === 'Escape' && steam()
    window.addEventListener('keydown', key)
    return () => { clearTimeout(late); window.removeEventListener('keydown', key) }
  }, [])
  useEffect(() => {
    document.documentElement.classList.toggle('is-opening', !!scene && scene !== 'clear' && scene !== 'ready')
    return () => document.documentElement.classList.remove('is-opening')
  }, [scene])

  useEffect(() => {
    let dead = false
    let api
    // Wait for the first paint and a quiet moment before touching the 3D
    const idle = new Promise((r) => { const go = () => (window.requestIdleCallback ? requestIdleCallback(r, { timeout: 900 }) : setTimeout(r, 200)); requestAnimationFrame(() => requestAnimationFrame(go)) })
    idle.then(() => import('../three/world.js'))
      .then(({ createWorld }) => createWorld(canvas.current, { stations: STATIONS.map((s) => s.sign), reduced, onSound: (n) => play(n, { on: 'train', every: 8 }), onCut: () => { const v = veil.current; v.classList.remove('pass'); void v.offsetWidth; v.classList.add('pass'); play('hiss', { on: 'train', gain: 1.6 }) }, getProgress: () => progress.get(), onProgress: (p) => !dead && setPct(Math.round(p * 100)) }))
      .then((w) => {
        if (dead) return w.dispose()
        api = world.current = w
        api.setProgress(progress.get()); shown.current = Math.max(shown.current, performance.now() - 900)
        if (import.meta.env.DEV) window.__loco = api
        setState('ready')
        if (live.current === 'load') { packSound(); startSound(); const film = () => {
            if (dead || live.current !== 'load') return
            // Loaded in a background tab: keep the logo and play the film once someone is looking
            if (document.hidden) return document.addEventListener('visibilitychange', film, { once: true })
            go('film'); api.open(steam)
          }
          setTimeout(film, Math.max(0, 1600 - (performance.now() - shown.current))) }
      })
      .catch((e) => { console.error(e); setState('failed'); steam() })
    const norm = (e) => { const r = canvas.current.getBoundingClientRect(); return [((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2] }
    const move = (e) => e.pointerType === 'mouse' && !reduced && api?.setPointer(...norm(e))
    // The engine whistles when clicked, the gun wagon fires
    const click = (e) => {
      if (!e.target.closest?.('[data-see-through]') || e.target.closest('a,button')) return
      const hit = api?.hits(...norm(e))
      if (hit === 'cannon') playCannon()
      else if (hit) { api.whistle(); playWhistle() }
    }
    window.addEventListener('pointermove', move, { passive: true })
    window.addEventListener('click', click)
    return () => { dead = true; window.removeEventListener('pointermove', move); window.removeEventListener('click', click); api?.dispose(); world.current = null }
  }, [progress, reduced, world])

  useMotionValueEvent(progress, 'change', (v) => world.current?.setProgress(v))
  useEffect(() => { world.current?.setPaused(paused) }, [paused, state, world])

  return (
    <>
      <div className="stage" aria-hidden="true"><canvas ref={canvas} className={state === 'ready' ? 'is-ready' : ''} /><div className="veil" ref={veil}>{[0, 1, 2, 3].map((c) => <img key={c} src={`./visual/textures/cloud${c}.webp`} alt="" />)}</div></div>
      {scene && (
        <div className={`opening is-${scene}`}>
          <div className="opening-load splash" role="status"><img src={logo} alt="Loco: Rails & Tails" width="1040" height="659" /><p><i style={{ transform: `scaleX(${pct / 100})` }} /><span>Stoking the boiler… {pct}%</span></p></div>
          {(scene === 'steam' || scene === 'ready' || scene === 'clear') && <div className="opening-steam" aria-hidden="true">{[0, 1, 2, 3, 1, 0, 3, 2, 0].map((c, i) => <img key={i} src={`./visual/textures/cloud${c}.webp`} alt="" />)}</div>}
        </div>
      )}
      {state === 'loading' && !scene && <p className="boiler" role="status"><i style={{ width: `${pct}%` }} /><span>Stoking the boiler… {pct}%</span></p>}
    </>
  )
}
