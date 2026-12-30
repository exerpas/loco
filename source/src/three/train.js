import * as THREE from 'three'
import { trackZ, trackAngle, RAIL_Y } from './palette.js'
import { createCrew } from './crew.js'

const WHEEL = { big: 0.68, small: 0.42 }
const SPEC = [ // name, distance behind the engine, axles
  ['loco', 0, [[-1.45, 'big'], [-0.02, 'big'], [1.3, 'small'], [2.35, 'small']]],
  ['tender', -4.75, [[-0.9, 'small'], [0.9, 'small']]],
  ['cargo', -8.95, [[-1.1, 'small'], [1.1, 'small']]],
  ['coach', -13.9, [[-1.5, 'small'], [1.5, 'small']]],
  ['gunwagon', -18.85, [[-1.1, 'small'], [1.1, 'small']]],
  ['caboose', -23.35, [[-1.05, 'small'], [1.05, 'small']]],
]

export function createTrain(ctx) {
  const { lib, mats } = ctx
  const D = new THREE.Object3D()
  const group = new THREE.Group()
  const cars = {}, list = [], wheels = []
  const add = (name, parent, p = [0, 0, 0]) => {
    const g = new THREE.Group()
    for (const { cls, geo } of lib[name]) { const m = new THREE.Mesh(geo, mats[cls]); m.castShadow = cls !== 'glass'; m.receiveShadow = true; g.add(m) }
    g.position.set(...p); parent.add(g)
    return g
  }
  for (const [name, offset, axles] of SPEC) {
    const g = new THREE.Group(), body = new THREE.Group() // body rides on springs above the wheels
    g.add(body); group.add(g); add(name, body)
    for (const [x, size] of axles) for (const s of [1, -1]) {
      wheels.push({ g, size, r: WHEEL[size], p: [x, WHEEL[size] + 0.04, s * (size === 'big' ? 0.86 : 0.8)], s })
    }
    cars[name] = body
    list.push({ g, body, offset, span: axles.length > 2 ? 1.6 : Math.abs(axles[0][0]), y: 0, vy: 0, roll: 0, vr: 0, pitch: 0, vp: 0, seed: offset * 1.7 })
  }
  // all wheels of one size are a single draw call
  const sets = ['big', 'small'].map((size) => {
    const mine = wheels.filter((w) => w.size === size)
    return { mine, meshes: lib[size === 'big' ? 'wheelBig' : 'wheelSmall'].map(({ cls, geo }) => { const m = new THREE.InstancedMesh(geo, mats[cls], mine.length); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; group.add(m); return m }) }
  })
  const [locoCar] = list
  const rods = [1, -1].map((s) => ({ s, side: add('rod', locoCar.g, [0, 0, s * 1.03]), main: add('mainrod', locoCar.g, [0, 0, s * 1.12]) }))
  const carriage = add('carriage', cars.gunwagon, [0.1, 1.17, 0])
  const cannon = new THREE.Group(); cannon.position.y = 0.68; carriage.add(cannon); add('cannon', cannon)
  const crew = createCrew(ctx, cars)
  let kick = 0, recoil = 0, roll = null, spin = 0

  return {
    group, loco: locoCar.g, cars, cannon, crew,
    hop() { kick = 1; crew.cheer() },
    fire() { recoil = 1; crew.cheer(2) },
    // s: speed, accel, bump, look, lookW, wind
    update(x, t, dt, s) {
      kick = Math.max(0, kick - dt * 1.1); recoil = Math.max(0, recoil - dt * 1.6)
      const h = Math.min(dt, 0.034), v = Math.min(1.4, Math.abs(s.speed) * 0.06)
      for (const c of list) {
        const cx = x + c.offset, a = cx + c.span, b = cx - c.span
        const za = trackZ(a), zb = trackZ(b)
        c.g.position.set(cx, RAIL_Y - 0.03, (za + zb) / 2)
        c.g.rotation.y = -Math.atan2(za - zb, a - b)
        // rail joints knock each wagon in turn, springs do the rest
        const joint = Math.pow(Math.max(0, Math.cos((cx / 3.9) * Math.PI * 2)), 24) * v
        const wave = kick > 0 ? Math.max(0, Math.sin((1 - kick) * 9 + c.offset * 0.22)) * kick * 26 : 0
        const lean = (trackAngle(cx + 2) - trackAngle(cx - 2)) * s.speed * 0.10
        c.vy += (-c.y * 190 - c.vy * 26 + joint * 1.1 + wave * 0.6) * h; c.y += c.vy * h
        c.vr += ((lean - c.roll) * 60 - c.vr * 16 + (joint - 0.02 * v) * Math.sin(c.seed + cx) * 0.6) * h; c.roll += c.vr * h
        c.vp += ((-s.accel * 0.0005 - c.pitch) * 80 - c.vp * 18 + joint * 0.08) * h; c.pitch += c.vp * h
        const idle = Math.sin(t * 7 + c.seed) * 0.004
        c.body.position.y = c.y + idle; c.body.rotation.set(THREE.MathUtils.clamp(c.roll, -0.08, 0.08), 0, THREE.MathUtils.clamp(c.pitch, -0.05, 0.05))
      }
      // Spokes that jump more than half their spacing between two pictures seem to turn
      // backwards, so the visible turn per picture is capped. The crank always runs true to travel direction.
      if (roll === null) roll = x
      const turn = x - roll; roll = x; spin += Math.abs(turn) > 6 ? 0 : THREE.MathUtils.clamp(turn, -0.13, 0.13)
      for (const { mine, meshes } of sets) {
        mine.forEach((w, i) => {
          w.g.updateMatrix(); D.position.set(...w.p); D.rotation.set(0, w.s < 0 ? Math.PI : 0, (w.s < 0 ? 1 : -1) * (spin / w.r)); D.updateMatrix(); D.matrix.premultiply(w.g.matrix)
          for (const m of meshes) m.setMatrixAt(i, D.matrix)
        })
        for (const m of meshes) m.instanceMatrix.needsUpdate = true
      }
      const a = -spin / WHEEL.big, pinX = Math.cos(a) * 0.3, pinY = 0.72 + Math.sin(a) * 0.3
      for (const { s: q, side, main } of rods) {
        const k = q > 0 ? 1 : -1
        side.position.set(-0.735 + pinX * k, 0.72 + (pinY - 0.72) * k, side.position.z)
        const px = -0.02 + pinX * k, py = 0.72 + (pinY - 0.72) * k
        main.position.set(px, py, main.position.z); main.rotation.z = Math.asin(THREE.MathUtils.clamp((0.8 - py) / 1.35, -1, 1))
      }
      // the gun crew tracks the cursor
      carriage.rotation.y += (-0.75 - s.look.x * 0.9 - carriage.rotation.y) * Math.min(1, dt * 3)
      cannon.rotation.z += (0.20 + s.look.y * 0.22 - cannon.rotation.z) * Math.min(1, dt * 3)
      const kx = recoil > 0.6 ? (1 - recoil) * 2.5 : recoil * 1.6
      cannon.position.x = -kx * 0.36
      crew.update(t, dt, { ...s, bump: list[3].vy * 0.03 })
    },
  }
}
