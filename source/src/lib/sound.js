// The sound of the page. Everything runs through three groups with their own volume:
// music, ambience and effects. Files come from tools/sound/make.py and load when needed.
import { fileUrl } from './files.js'
import { useSyncExternalStore } from 'react'
import meta from './sounds.json'

const url = (n) => fileUrl(`sound/${n}.mp3`)
const PLACES = ['desert', 'desert', 'swamp', 'ice', 'mine', 'desert', 'night', 'night'] // one per station
const LANDS = [...new Set(PLACES)]
const TUNE = [1, 0.8, 0.9, 0.5, 0, 0.9, 0.55, 0.45] // how much of the whistled melody each station gets
const TONE = [14000, 12000, 9000, 4200, 900, 12000, 3200, 2600] // and how open the band sounds

// Loudness each source should have at the listener (LUFS for loops, peak dB for single sounds).
// The gaps between these numbers are what keeps the sources apart: tune first, train next, land behind.
const LEVEL = { bed: -31, lead: -31, desert: -31, swamp: -31, ice: -32, mine: -31, night: -31, roll: -34, boiler: -44 }
const PEAK = { chuff0: -21, chuff1: -22, chuff2: -22, hiss: -31, whistle: -15, bell: -27, cannon: -10, brake: -28, tap: -25, stamp: -22, hammer: -18, crate: -20, burst: -20, flap: -26, tick: -34, twang: -22 }
const ROOM = { whistle: [1.6, 0.4], cannon: [1.1, 0.25], burst: [1.2, 0.5] } // seconds, how far the rest drops
const db = (v) => 10 ** (v / 20)
const lane = (n) => db(LEVEL[n] - meta.loops[n].l)
const MID = 0.7 // where the three dials start

const KEY = 'loco-sound-2'
let state = { on: true, live: false, music: MID, ambience: MID, effects: MID }
try { state = { ...state, ...JSON.parse(localStorage.getItem(KEY) || '{}'), live: false } } catch { /* private mode */ }
const ears = new Set()
const set = (o) => { state = { ...state, ...o }; ears.forEach((f) => f()); const { on, music, ambience, effects } = state; try { localStorage.setItem(KEY, JSON.stringify({ on, music, ambience, effects })) } catch { /* fine */ } }
export const useSound = () => useSyncExternalStore((f) => { ears.add(f); return () => ears.delete(f) }, () => state)

let ctx, out, bus, tone, train, dip = [], probe = () => null, held = false, timer
const files = new Map(), loops = {}, last = {}

// Bytes can be fetched before the first click, so the opening is not silent
const bytes = new Map()
const get = (n) => { if (!bytes.has(n)) bytes.set(n, fetch(url(n)).then((r) => { if (!r.ok) throw new Error(n); return r.arrayBuffer() })); return bytes.get(n) }
export const packSound = () => { if (state.on) ['sfx', 'desert', 'roll', 'boiler', 'bed', 'lead'].forEach((n) => get(n).catch(() => bytes.delete(n))) }
const load = (n) => {
  if (!files.has(n)) files.set(n, get(n).finally(() => bytes.delete(n)).then((b) => ctx.decodeAudioData(b)).catch(() => { setTimeout(() => files.delete(n), 8000); return null }))
  return files.get(n)
}
const glide = (param, v, time = 0.2) => param.setTargetAtTime(v, ctx.currentTime, time)

// Loops are asked for by volume. The first request loads and starts them, long silence stops them.
function loop(name, vol, { group = 'ambience', time = 0.6, rate = 1, at } = {}) {
  let l = loops[name]
  if (!l) {
    if (vol < 0.004) return
    l = loops[name] = { gain: ctx.createGain(), quiet: 0 }
    l.gain.gain.value = 0; l.gain.connect(group === 'music' ? tone : group === 'train' ? train : bus[group])
    load(name).then((buf) => {
      if (!buf || loops[name] !== l) { if (loops[name] === l) delete loops[name]; return }
      const s = l.src = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.loopStart = meta.pad; s.loopEnd = meta.pad + meta.loops[name].d; s.connect(l.gain)
      const len = meta.loops[name].d, off = at ? ((ctx.currentTime - at) % len + len) % len : Math.random() * len
      s.start(0, meta.pad + off)
    })
  }
  l.quiet = vol < 0.004 ? l.quiet + 1 : 0
  if (l.quiet > 160 && l.src) { l.src.stop(); l.gain.disconnect(); delete loops[name]; if (group === 'ambience') files.delete(name); return }
  glide(l.gain.gain, vol * lane(name), time)
  if (l.src) glide(l.src.playbackRate, rate, 0.25)
}

// Big sounds get room: tune and land step back for a moment
function makeRoom(sec, depth) { const t = ctx.currentTime; for (const d of dip) { d.gain.cancelScheduledValues(t); d.gain.setTargetAtTime(depth, t, 0.05); d.gain.setTargetAtTime(1, t + sec, 0.5) } }

export function play(name, { gain = 1, rate = 1, pan = 0, delay = 0, every = 0, on = 'effects' } = {}) {
  if (!ctx || !state.on || held || ctx.state !== 'running') return
  const now = ctx.currentTime
  if (every && now - (last[name] ?? -99) < every) return
  last[name] = now
  load('sfx').then((buf) => {
    if (!buf || ctx.currentTime - now > 0.6) return // too late to make sense
    const [at, len] = meta.sfx[name], s = ctx.createBufferSource(), g = ctx.createGain(), p = ctx.createStereoPanner?.()
    s.buffer = buf; s.playbackRate.value = rate; g.gain.value = gain * db(PEAK[name] + 0.9)
    s.connect(g); if (p) { p.pan.value = pan; g.connect(p); p.connect(on === 'train' ? train : bus.effects) } else g.connect(on === 'train' ? train : bus.effects)
    s.start(ctx.currentTime + delay, at, len)
    if (ROOM[name]) setTimeout(() => makeRoom(...ROOM[name]), delay * 1000)
  })
}
export const playWhistle = () => play('whistle', { every: 2, pan: 0.2 })
export const playCannon = () => play('cannon', { every: 0.6, pan: -0.25 })

let run = 0, beat = 0, before = 0, bandAt = 0, film = -1
function tick() {
  if (!ctx || ctx.state !== 'running') return
  const now = ctx.currentTime, dt = Math.min(0.2, now - before); before = now
  const w = probe() || { u: 0, speed: 0, film: -1 }
  const u = Math.min(PLACES.length - 1, Math.max(0, w.u)), k = Math.floor(u), n = Math.min(PLACES.length - 1, k + 1), f = Math.min(1, Math.max(0, (u - k - 0.4) / 0.45))
  const want = {}
  want[PLACES[k]] = Math.cos(f * Math.PI / 2) ** 2; want[PLACES[n]] = (want[PLACES[n]] || 0) + Math.sin(f * Math.PI / 2) ** 2
  for (const p of LANDS) loop(p, Math.sqrt(want[p] || 0) * (w.film >= 0 ? 0.6 : 1), { time: 0.9 })

  // ---- the engine: a stroke for every half turn of the wheels. It is loud when it is the
  // star (opening, first station) and steps back behind the panels.
  const v = w.speed, close = w.film >= 0 ? 0.3 + w.film ** 2 * 0.9 : u < 0.4 ? 0.85 : 0.5
  run += v * dt
  if (v > 0.8 && run > 4.27 && now - beat > 0.2) { run = 0; play(`chuff${Math.floor(Math.random() * 3)}`, { on: 'train', gain: close * Math.min(1, 0.6 + v * 0.03), rate: 0.94 + Math.random() * 0.06 + Math.min(0.12, v * 0.006) }); beat = now }
  loop('roll', Math.min(1, v / 14) * close, { group: 'train', time: 0.3, rate: 0.8 + Math.min(0.4, v / 45) })
  loop('boiler', v > 3 ? 0 : close, { group: 'train', time: 0.6 })
  if (w.film >= 0) { if (film < 0) play('whistle', { gain: 0.6, delay: 0.5 }); if (film < 0.62 && w.film >= 0.62) play('brake', { on: 'train' }) }
  film = w.film

  // ---- the band
  loop('bed', w.film >= 0 ? 0.4 : 1, { group: 'music', time: 1.4, at: bandAt }); loop('lead', w.film >= 0 ? 0 : TUNE[Math.round(u)], { group: 'music', time: 1.8, at: bandAt })
  glide(tone.frequency, TONE[k] * (1 - f) + TONE[n] * f, 0.8)
}

const levels = () => { if (!ctx) return; for (const g of ['music', 'ambience', 'effects']) glide(bus[g].gain, (state[g] / MID) ** 1.6, 0.08); glide(out.gain, state.on && !held ? 1 : 0, 0.12) }

// Browsers only allow sound after a click or a key, so this must be called from one
export function startSound() {
  if (!state.on) return
  try {
    if (!ctx) {
      ctx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: 'interactive' })
      // each group has its own band and place: tune in the middle without the bite, land wide
      // and thin, train a little to the right without the top. The limiter only catches accidents.
      const node = (type, f, g = 0, q = 0.7) => { const n = ctx.createBiquadFilter(); n.type = type; n.frequency.value = f; n.gain.value = g; n.Q.value = q; return n }
      const chain = (...n) => { n.reduce((x, y) => (x.connect(y), y)); return n[0] }
      const room = () => { const g = ctx.createGain(); dip.push(g); return g }
      const guard = ctx.createDynamicsCompressor(); guard.threshold.value = -5; guard.ratio.value = 14; guard.knee.value = 3; guard.attack.value = 0.003; guard.release.value = 0.15
      out = ctx.createGain(); out.gain.value = 0; chain(out, guard, ctx.destination)
      const vol = () => ctx.createGain()
      bus = { music: vol(), ambience: vol(), effects: vol() }
      chain(bus.music, node('highpass', 85), node('peaking', 2100, -4.5, 0.8), room(), out)
      chain(bus.ambience, node('highpass', 240), node('lowpass', 7500), room(), out)
      bus.effects.connect(out)
      train = ctx.createGain(); const side = ctx.createStereoPanner?.(); if (side) side.pan.value = 0.28
      chain(train, node('highpass', 55), node('lowpass', 3400), ...(side ? [side] : []), bus.effects)
      tone = node('lowpass', 12000, 0, 0.4); tone.connect(bus.music)
      for (const g in bus) bus[g].gain.value = (state[g] / MID) ** 1.6
      bandAt = ctx.currentTime; load('sfx'); timer = setInterval(tick, 50)
      document.addEventListener('visibilitychange', () => (document.hidden ? ctx.suspend() : state.on && ctx.resume()))
    }
    ctx.resume(); levels()
    if (!state.live) set({ live: true })
  } catch { clearInterval(timer) /* the page works without sound */ }
}
export function setSound(o) {
  set(o)
  if (o.on) startSound()
  levels()
  if (o.on === false && ctx) setTimeout(() => !state.on && ctx.suspend(), 500)
}
// The trailer brings its own sound
export function holdSound(v) { held = v; levels() }

// Everything clickable answers. data-sound picks a special one.
export function listen(getWorld) {
  probe = getWorld
  const find = (e) => e.target.closest?.('a, button, input[type=range]')
  const wake = () => { if (state.on && ctx?.state !== 'running') startSound() }
  const click = (e) => { const el = find(e); if (!el || el.type === 'range') return; const s = el.closest('[data-sound]')?.dataset.sound ?? (el.closest('.btn') ? 'stamp' : 'tap'); if (s !== 'none') play(s, { every: 0.08 }) }
  const keys = ['pointerdown', 'pointerup', 'touchend', 'keydown']
  keys.forEach((k) => window.addEventListener(k, wake, { passive: true })); window.addEventListener('click', click, true)
  return () => { keys.forEach((k) => window.removeEventListener(k, wake)); window.removeEventListener('click', click, true) }
}
if (import.meta.env.DEV) window.__sound = { get: () => ({ state, ctx, loops, w: probe(), out, bus }) }
