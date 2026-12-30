// Decides what stands where. Pure data, so it runs in the background worker.
import { BIOMES, SEG, GORGES, trackZ, trackAngle, groundY, pond, gorge, rng } from './palette.js'

export const X0 = -64
export const X1 = SEG * 7 + 74
export const STATION = BIOMES.map((_, i) => (i ? i * SEG + 9 : 17.5))
const CELL = 26 // props are grouped by distance along the line, so whatever is off screen costs nothing

// name, stations, count, nearest, farthest from the track, scale, share in front, where: land | shore | water
const PROPS = [
  ['cliffSand', [0, 1, 5, 6, 7], 6, 20, 38, [1.1, 2.0], 0, 'land'],
  ['spireSand', [0, 5, 6], 3, 17, 34, [1.0, 1.7], 0, 'land'],
  ['cliffMoss', [2], 7, 20, 38, [1.1, 1.9], 0, 'land'],
  ['spireMoss', [2], 3, 18, 34, [0.9, 1.5], 0, 'land'],
  ['cliffSnow', [3], 7, 19, 38, [1.1, 1.9], 0, 'land'],
  ['cliffCave', [4], 7, 15, 34, [1.0, 1.8], 0, 'land'],
  ['spireCave', [4], 6, 12, 30, [0.9, 1.6], 0, 'land'],
  ['tree', [2], 9, 7.5, 30, [0.95, 1.5], 0, 'land'],
  ['tree2', [2], 9, 8.5, 34, [0.9, 1.5], 0, 'land'],
  ['pine', [3], 11, 7, 32, [0.8, 1.35], 0.04, 'land'],
  ['pine2', [3], 10, 9, 34, [0.8, 1.3], 0, 'land'],
  ['pineGreen', [2], 4, 14, 32, [0.8, 1.2], 0, 'land'],
  ['cactusA', [0, 1, 5, 6], 8, 6, 26, [0.75, 1.25], 0.12, 'land'],
  ['cactusB', [0, 1, 5, 6], 8, 3.9, 18, [0.7, 1.2], 0.4, 'land'],
  ['agave', [0, 1, 5, 6, 7], 12, 3.2, 16, [0.6, 1.1], 0.4, 'land'],
  ['deadtree', [0, 1, 5, 6, 7], 3, 6, 20, [0.8, 1.3], 0.1, 'land'],
  ['rockASand', [0, 1, 5, 6, 7], 9, 5, 24, [0.4, 1.3], 0.35, 'land'],
  ['rockBSand', [0, 1, 5, 6, 7], 7, 5.4, 26, [0.5, 1.3], 0.25, 'land'],
  ['pebblesSand', [0, 1, 5, 6, 7], 16, 2.7, 14, [0.7, 1.5], 0.45, 'land'],
  ['bush', [2], 34, 3.8, 26, [0.7, 1.5], 0.35, 'land'],
  ['fern', [2], 60, 3.0, 20, [0.6, 1.2], 0.45, 'land'],
  ['reeds', [2], 60, 4.6, 22, [0.7, 1.1], 0.4, 'shore'],
  ['lily', [2], 38, 5, 22, [0.8, 1.4], 0.4, 'water'],
  ['stump', [2], 6, 4, 14, [0.8, 1.2], 0.3, 'land'],
  ['rockAMoss', [2], 9, 5, 24, [0.5, 1.4], 0.3, 'land'],
  ['rockBMoss', [2], 6, 6, 26, [0.6, 1.3], 0.2, 'land'],
  ['pebblesMoss', [2], 12, 2.8, 12, [0.7, 1.4], 0.4, 'land'],
  ['crystal', [3], 15, 4.8, 24, [0.55, 1.35], 0.3, 'land'],
  ['snowmound', [3], 14, 4.4, 24, [0.6, 1.3], 0.3, 'land'],
  ['rockASnow', [3], 9, 5, 24, [0.5, 1.4], 0.3, 'land'],
  ['rockBSnow', [3], 7, 6, 26, [0.6, 1.3], 0.2, 'land'],
  ['pebblesSnow', [3], 12, 2.8, 12, [0.7, 1.4], 0.4, 'land'],
  ['rockACave', [4, 7], 9, 5, 20, [0.6, 1.5], 0.25, 'land'],
  ['rockBCave', [4, 7], 8, 6, 24, [0.7, 1.6], 0.15, 'land'],
  ['pebblesCave', [4], 14, 2.8, 12, [0.7, 1.5], 0.4, 'land'],
  ['gold', [4], 11, 3.9, 15, [0.6, 1.2], 0.35, 'land'],
  ['glowcrystal', [4], 14, 4.2, 20, [0.7, 1.6], 0.3, 'land'],
]
const COVER = [ // ground cover: name, stations, clumps, plants per clump, spread
  ['grassDry', [0, 1, 5, 6], 120, 5, 1.3], ['poppies', [0, 1], 22, 3, 1.2],
  ['grass', [2], 430, 7, 1.7], ['grassLow', [2], 360, 7, 2.0], ['flowers', [2], 60, 4, 1.3], ['grassNight', [7], 120, 5, 1.3],
]

export function createLayout(lowPower) {
  const rand = rng(91)
  const out = []
  const add = (name, list, o = {}) => {
    const cells = new Map()
    for (const it of list) { const k = Math.floor(it[0] / CELL); cells.has(k) ? cells.get(k).push(it) : cells.set(k, [it]) }
    for (const part of cells.values()) {
      const m = new Float32Array(part.length * 16)
      part.forEach(([x, y, z, ry = 0, s = 1, tilt = 0], i) => {
        const c = Math.cos(ry) * s, n = Math.sin(ry) * s, a = Math.cos(tilt), b = Math.sin(tilt)
        m.set([c, 0, -n, 0, n * b, s * a, c * b, 0, n * a, -s * b, c * a, 0, x, y, z, 1], i * 16)
      })
      out.push({ name, m, cast: o.cast !== false, receive: o.receive !== false, near: !!o.near })
    }
  }
  const inZone = (z) => z * SEG - 12 + rand() * (SEG - 5)
  const nearGorge = (x, z, pad = 2.4) => GORGES.some((g) => Math.abs(x - g.x) < g.w * 0.5 + pad) || gorge(x, z) > 0.01
  const taken = []
  const street = (z, x, d) => (z === 1 && x > SEG + 14 && x < SEG + 44 && d < 16) || (z === 6 && x > 6 * SEG + 18 && x < 6 * SEG + 42 && d < 16) || (z === 7 && d < 16 && x > 7 * SEG + 16 && x < 7 * SEG + 44) || (z === 3 && d < 15 && Math.abs(x - (3 * SEG + 28)) < 5)
  const less = lowPower ? 0.6 : 1

  for (const [name, zones, count, near, far, [s0, s1], front, where] of PROPS) {
    const big = /cliff|spire|tree|pine|cactusA/.test(name), wall = /cliff|spire/.test(name)
    for (const z of zones) {
      const list = []
      const n = Math.ceil(count * (big ? 1 : less))
      for (let tries = 0; list.length < n && tries < n * 24; tries++) {
        const x = inZone(z), side = rand() < front ? 1 : -1
        const d = near + Math.pow(rand(), 1.3) * (side > 0 ? Math.min(5.5, far - near) : far - near)
        const pz = trackZ(x) + side * d
        const w = pond(x, pz)
        if (where === 'land' ? w > 0.06 : where === 'water' ? w < 0.9 : w < 0.12 || w > 0.8) continue
        if (nearGorge(x, pz, big ? 4.5 : 1.6)) continue
        if (side < 0 && d < 8.5 && Math.abs(x - STATION[z]) < 5.6) continue // station platform
        if (side < 0 && street(z, x, d)) continue
        const s = (s0 + rand() * (s1 - s0)) * (side > 0 ? 0.62 : 1)
        const rad = wall ? 3.4 * s : big ? 1.7 * s : 0.6 * s
        if (taken.some(([a, b, r]) => (a - x) ** 2 + (b - pz) ** 2 < (r + rad) ** 2)) continue
        taken.push([x, pz, rad])
        list.push([x, where === 'water' ? -0.25 : groundY(x, pz) - (wall ? 0.35 : big ? 0.1 : 0.03), pz, /cliff/.test(name) ? (rand() - 0.5) * 1.1 : rand() * 6.28, s])
      }
      add(name, list, { cast: !/lily|pebbles|fern|reeds/.test(name), near: !big })
    }
  }
  for (const [name, zones, clumps, per, spread] of COVER) for (const z of zones) {
    const list = []
    for (let i = 0; i < clumps * less; i++) {
      const cx = inZone(z), side = rand() < 0.45 ? 1 : -1, cd = 3.1 + Math.pow(rand(), 1.4) * (side > 0 ? 8 : 20)
      for (let j = 0; j < per; j++) {
        const x = cx + (rand() - 0.5) * 2 * spread, pz = trackZ(x) + side * (cd + (rand() - 0.5) * 2 * spread)
        if (Math.abs(pz - trackZ(x)) < 2.7 || pond(x, pz) > 0.25 || nearGorge(x, pz, 0.6)) continue
        if (pz < trackZ(x) && Math.abs(pz - trackZ(x)) < 6.2 && Math.abs(x - STATION[z]) < 4.6) continue
        list.push([x, groundY(x, pz) - 0.02, pz, rand() * 6.28, 0.7 + rand() * 0.7])
      }
    }
    add(name, list, { cast: false, near: true })
  }

  // ---- track and everything people built
  const sleepers = []
  for (let x = X0 + 4; x < X1 - 4; x += 0.78) sleepers.push([x, 0.02, trackZ(x), trackAngle(x) + (rand() - 0.5) * 0.05, 1])
  add('sleeper', sleepers, { cast: false })
  for (const g of GORGES) add('trestle', [-2, -1, 0, 1, 2].map((i) => { const x = g.x + i * 2.96; return [x, 0.06, trackZ(x), trackAngle(x), 1] }))
  const on = (x, d, ry = 0, s = 1) => [x, groundY(x, trackZ(x) + d), trackZ(x) + d, trackAngle(x) + ry, s]
  const S = (z, x, d, ry, s) => on(z * SEG + x, d, ry, s)
  add('houseA', [S(1, 18, -10.6), S(6, 34.5, -10.8), S(7, 23.5, -10.6)])
  add('houseB', [S(1, 25, -10.9, 0.04), S(6, 22, -10.6), S(7, 36, -10.8)])
  add('houseC', [S(1, 32, -10.5, -0.03), S(6, 28.4, -10.9), S(7, 30, -10.7)])
  add('cabin', [S(3, 28, -11, 0.12, 1.05)])
  add('waterTower', [S(0, 27, -9.5), S(1, 40, -10), S(6, 14.5, -10.5), S(3, 38, -10.5, 0, 0.9)])
  add('windTower', [S(0, 15.5, -13), S(5, 20, -12.5)])
  add('hay', [S(1, 11.5, -6.5, 0.4), S(6, 45, -7.5, 1), S(0, 33, -7, 0.8)])
  add('barrels', [S(1, 37, -6.2), S(6, 41, -5.6), S(7, 41.5, -6), S(4, 18, -5.4), S(0, 13.4, -5.6)])
  add('crates', [S(1, 22, -5.4), S(4, 38, -5.2), S(7, 15.5, -5.8), S(3, 22, -6)])
  add('minecart', [S(4, 13.5, -5.4, 0.3), S(4, 29, -6.2, -0.5), S(4, 45, -5, 0.2)])
  add('portal', [S(4, 2, 0), S(4, 23, 0), S(4, 48, 0)].map(([x, , z, r]) => [x, 0, z, r, 1]))
  add('fence', [...Array(8)].map((_, i) => S(0, 26 + i * 2.95, -4.7)).concat([...Array(5)].map((_, i) => S(5, 26 + i * 2.95, -4.9)), [...Array(4)].map((_, i) => S(0, 36 + i * 2.95, 4.4))))
  const poles = []
  for (let x = X0 + 18; x < X1 - 20; x += 15) if (Math.floor((x + 12) / SEG) !== 4 && !nearGorge(x, trackZ(x) - 3.7, 0) && !STATION.some((s) => Math.abs(s - x) < 4.6)) poles.push(on(x, -3.7))
  add('pole', poles)
  const wire = []
  for (let i = 0; i < poles.length - 1; i++) {
    const [x, y, z] = poles[i], [a, b, c] = poles[i + 1]
    if (a - x > 40) continue
    for (const off of [-0.8, 0.8]) for (let k = 0; k < 10; k++) for (const t of [k / 10, (k + 1) / 10]) wire.push(x + 0.1 + (a - x) * t, y + 5.2 + (b - y) * t - Math.sin(t * Math.PI) * 0.55, z + (c - z) * t + off)
  }
  const lamps = []
  for (const z of [4, 5, 6, 7]) for (let i = 0; i < 5; i++) { const x = z * SEG + 17 + i * 10; if (!nearGorge(x, trackZ(x) - 3.2, 0)) lamps.push(on(x, -3.3)) }
  add('lamp', lamps)
  add('station', STATION.map((x) => [x, -0.02, trackZ(x) - 4.1, trackAngle(x), 1]))

  // ---- mountains: a nearer and a farther line, each made for the land it stands in
  const kind = ['Sand', 'Sand', 'Moss', 'Snow', 'Cave', 'Sand', 'Sand', 'Cave']
  const far = (x, k, i) => add(`range${k}${i % 2 ? 'B' : 'A'}`, [[x, 2.5 - (i % 2), trackZ(x) - 56 - (i % 2) * 17, (rand() - 0.5) * 0.25, 1 + rand() * 0.3 + (i % 2) * 0.35]], { cast: false, receive: false })
  far(-34, 'Sand', 1); far(-70, 'Sand', 0)
  kind.forEach((k, z) => { for (let i = 0; i < 2; i++) far(z * SEG + 4 + i * 35, k, i + z) })
  for (let i = 0; i < 5; i++) { const x = i * SEG * 1.72 - 20, k = kind[Math.min(7, Math.max(0, Math.round(x / SEG)))]; add(`range${k}${i % 2 ? 'A' : 'B'}`, [[x, 2, -104, 0.2, 2.1]], { cast: false, receive: false }) }
  return { items: out, wire: new Float32Array(wire) }
}
