// One entry per station. The world blends between neighbours as the train rolls.
export const BIOMES = [
  { id: 'desert', top: '#1f86d8', low: '#ffdcae', ground: '#eda35c', ground2: '#d9803f', rock: '#b9532d', hill: '#e2906a', sun: '#ffe3b4', sunI: 3.7, amb: 1.0, night: 0, mote: '#ffe2b0', cloud: '#ffffff', shade: '#7a4f9a' },
  { id: 'town', top: '#2f8fd0', low: '#ffc78e', ground: '#e0905a', ground2: '#c56a3c', rock: '#a9482c', hill: '#d98768', sun: '#ffd49a', sunI: 3.6, amb: .95, night: 0, mote: '#ffdca6', cloud: '#fff2e2', shade: '#7a4488' },
  { id: 'swamp', top: '#2c9aa6', low: '#dcefb0', ground: '#839f4a', ground2: '#587a38', rock: '#5c5a40', hill: '#7fae86', sun: '#fff0b8', sunI: 3.3, amb: .95, night: 0, mote: '#f3ff9a', cloud: '#fbffee', shade: '#2c5a6a' },
  { id: 'ice', top: '#2a7edc', low: '#dff3ff', ground: '#f1f7ff', ground2: '#c3dcf5', rock: '#8d8aa4', hill: '#a9c8ea', sun: '#fff4e4', sunI: 3.0, amb: 1.05, night: 0, mote: '#ffffff', cloud: '#ffffff', shade: '#4a6fc0' },
  { id: 'mine', top: '#14173f', low: '#46569f', ground: '#7276ab', ground2: '#565b90', rock: '#4d5290', hill: '#3b4482', sun: '#b9c8ff', sunI: 2.5, amb: 1.15, night: 1, mote: '#ffd873', cloud: '#5a68a8', shade: '#1c1c50' },
  { id: 'sunset', top: '#5a2f8f', low: '#ffa566', ground: '#d18c66', ground2: '#ad6152', rock: '#8c3b3f', hill: '#b55a72', sun: '#ffc08a', sunI: 3.3, amb: .85, night: .45, mote: '#ffcf92', cloud: '#ffc3a6', shade: '#5a2a78' },
  { id: 'dusk', top: '#2c2168', low: '#f57f94', ground: '#a65b72', ground2: '#7f4468', rock: '#6b335c', hill: '#8a4880', sun: '#ff9d9a', sunI: 2.9, amb: 1.0, night: .85, mote: '#ffbccb', cloud: '#f59ab4', shade: '#352062' },
  { id: 'night', top: '#0c1040', low: '#5a58ae', ground: '#625a94', ground2: '#494277', rock: '#443d74', hill: '#443f86', sun: '#b2c0ff', sunI: 2.4, amb: 1.1, night: 1, mote: '#ffe39a', cloud: '#6a69b4', shade: '#1a1a4c' },
]

export const SEG = 70 // world units between two stations
export const START = 6
export const RAIL_Y = 0.36
export const GORGES = [{ x: 1.74 * SEG, w: 9 }, { x: 3.7 * SEG, w: 10.5 }] // crossed on timber bridges

const smooth = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); // also works with a > b
  return t * t * (3 - 2 * t) }
export const smoothstep = smooth
export const trackZ = (x) => 2.6 * Math.sin(x * 0.035) + 1.4 * Math.sin(x * 0.013 + 1)
export const trackSlope = (x) => 2.6 * 0.035 * Math.cos(x * 0.035) + 1.4 * 0.013 * Math.cos(x * 0.013 + 1)
export const trackAngle = (x) => -Math.atan(trackSlope(x))

// 0..7 with a soft hand-over in the last third of every segment
export function zoneAt(x, z = 0) {
  const u = Math.min(BIOMES.length - 1, Math.max(0, (x + 12 + Math.sin(z * 0.35) * 3 + Math.sin(z * 0.11) * 5) / SEG))
  const k = Math.min(BIOMES.length - 2, Math.floor(u))
  return [k, smooth(0.66, 0.9, u - k)]
}

export function rng(seed) {
  let s = seed >>> 0
  return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

const h2 = (x, z) => { const h = Math.sin(x * 127.1 + z * 311.7) * 43758.5453; return h - Math.floor(h) }
export function noise2(x, z) {
  const a = Math.floor(x), b = Math.floor(z), u = smooth(0, 1, x - a), v = smooth(0, 1, z - b)
  return (h2(a, b) * (1 - u) + h2(a + 1, b) * u) * (1 - v) + (h2(a, b + 1) * (1 - u) + h2(a + 1, b + 1) * u) * v
}
const fbm = (x, z) => noise2(x, z) * 0.55 + noise2(x * 2.1 + 9, z * 2.1) * 0.3 + noise2(x * 4.3, z * 4.3 + 5) * 0.15

export const wetness = (x, z) => { const [k, f] = zoneAt(x, z); return (k === 2 ? 1 - f : k === 1 ? f : 0) + (k === 3 ? 1 - f : k === 2 ? f : 0) }
export function pond(x, z) {
  const w = wetness(x, z)
  if (w < 0.02) return 0
  const d = Math.abs(z - trackZ(x))
  return smooth(0.49, 0.57, noise2(x * 0.085 + 3, z * 0.12 + 1) * 0.75 + noise2(x * 0.21, z * 0.23) * 0.25) * smooth(3.6, 5.4, d) * w * smooth(251, 246, x) * smooth(129, 134, x)
}
export const gorge = (x, z) => Math.max(...GORGES.map((g) => { const c = g.x + Math.sin(z * 0.16) * 1.6 + noise2(z * 0.5, g.x) * 1.4; return 1 - smooth(g.w * 0.42, g.w * 0.5, Math.abs(x - c)) }))

export function groundY(x, z) {
  const tz = trackZ(x), d = Math.abs(z - tz), back = z < tz
  const roll = (fbm(x * 0.06, z * 0.07) - 0.42) * smooth(4.5, 15, d) * (back ? 3.0 : 1.1)
  const rise = back ? smooth(12, 46, d) * 6.5 * (0.45 + fbm(x * 0.025, 3) * 1.1) : -smooth(7, 24, d) * 0.9
  const small = (noise2(x * 0.5, z * 0.5) - 0.5) * 0.16 * smooth(2.2, 5, d)
  const p = pond(x, z)
  const y = (roll + rise + small) * (1 - p * 0.94) - p * 0.62 + (1 - smooth(1.7, 2.7, d)) * 0.05
  return y - gorge(x, z) * 10.5
}
