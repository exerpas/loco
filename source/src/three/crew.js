import * as THREE from 'three'
import { makeToon } from './toon.js'
import { trackZ, groundY, SEG, pond, rng } from './palette.js'

const meshes = (parts, mats, parent, cast = true) => parts.map(({ cls, geo }) => { const m = new THREE.Mesh(geo, mats[cls]); m.castShadow = cast; m.receiveShadow = true; parent.add(m); return m })

// Fur: the hairy part of a skin drawn again as a stack of thin layers in one call
const MAX = 18
function furGeometry(geo) {
  const g = new THREE.InstancedBufferGeometry()
  for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k])
  const a = geo.attributes.color, ix = geo.index.array, keep = []
  for (let i = 0; i < ix.length; i += 3) if (a.getW(ix[i]) + a.getW(ix[i + 1]) + a.getW(ix[i + 2]) > 0.12) keep.push(ix[i], ix[i + 1], ix[i + 2])
  g.setIndex(keep)
  g.setAttribute('shell', new THREE.InstancedBufferAttribute(new Float32Array(MAX), 1))
  return g
}
function setLayers(g, n) { const s = g.attributes.shell; for (let i = 0; i < n; i++) s.setX(i, (i + 1) / n); s.needsUpdate = true; g.instanceCount = n }

// Tail with a real bone chain. Every joint is a damped spring that chases the one
// before it, so bends travel from root to tip.
const BONES = 8
function makeTail(ctx, furs, name, parent, { pos, out = 1.35, yaw = 0, curl = -1.1, scale = 1, stiff = 60, idle = 1 }) {
  const root = new THREE.Group()
  root.position.set(...pos); root.rotation.set(0, yaw, 0); root.scale.setScalar(scale)
  parent.add(root)
  const tilt = new THREE.Group(); tilt.rotation.x = out; root.add(tilt)
  let len = 0
  for (const { geo } of ctx.lib[name]) { geo.computeBoundingBox(); len = Math.max(len, geo.boundingBox.max.y) }
  const seg = len / BONES
  const bones = Array.from({ length: BONES }, (_, i) => { const b = new THREE.Bone(); b.position.y = i ? seg : 0; return b })
  bones.forEach((b, i) => i && bones[i - 1].add(b))
  const skeleton = new THREE.Skeleton(bones)
  ctx.lib[name].forEach(({ cls, geo }, k) => {
    const p = geo.getAttribute('position'), n = p.count
    const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4)
    for (let i = 0; i < n; i++) {
      const t = Math.min(BONES - 1.001, Math.max(0, p.getY(i) / seg - 0.5)), b = Math.floor(t), f = t - b
      si[i * 4] = b; si[i * 4 + 1] = b + 1; const w = f * f * (3 - 2 * f); sw[i * 4] = 1 - w; sw[i * 4 + 1] = w
    }
    const g = geo.clone(); g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4))
    const m = new THREE.SkinnedMesh(g, ctx.mats[cls]); m.castShadow = m.receiveShadow = true; m.frustumCulled = false
    if (!k) m.add(bones[0])
    tilt.add(m); m.bind(skeleton)
    if (cls === 'fur') { const f = furGeometry(g), h = new THREE.SkinnedMesh(f, ctx.furTail); h.frustumCulled = false; h.receiveShadow = true; tilt.add(h); h.bind(skeleton, m.bindMatrix); furs.push([f, h]) }
  })
  const ax = new Float32Array(BONES), az = new Float32Array(BONES), vx = new Float32Array(BONES), vz = new Float32Array(BONES)
  const ph = pos[0] * 3.1 + pos[2]
  return (t, dt, s) => {
    const mood = 0.6 + 0.4 * Math.sin(t * 0.37 + ph) // some moments lazier than others
    for (let i = 0; i < BONES; i++) {
      const u = i / (BONES - 1)
      const wag = Math.sin(t * (2.1 + mood) + ph - u * 2.4) * 0.17 * idle * mood * (0.4 + u)
      const gust = Math.sin(t * 1.3 + ph * 2 - u * 3) * 0.05 * s.wind
      const flutter = Math.sin(t * 13 + ph - u * 6) * 0.03 * Math.min(1, Math.abs(s.speed) * 0.05) * u
      // drag sweeps the tail backwards; braking throws it forward again
      const drag = THREE.MathUtils.clamp(s.speed * 0.012 - s.accel * 0.002, -0.2, 0.2)
      const tx = curl / BONES * (0.5 + u) + Math.sin(t * 1.1 + ph - u * 2) * 0.05 + s.bump * 0.35 * u
      const tz = wag + gust + flutter + drag * (0.5 + u * 0.7) * Math.cos(yaw)
      const k = stiff * (1 - u * 0.55)
      vx[i] += ((tx - ax[i]) * k - vx[i] * 9) * dt; ax[i] += vx[i] * dt
      vz[i] += ((tz - az[i]) * k - vz[i] * 9) * dt; az[i] += vz[i] * dt
      if (i) { ax[i] += (ax[i - 1] - ax[i]) * 0.04; az[i] += (az[i - 1] - az[i]) * 0.06 }
      bones[i].rotation.set(ax[i], 0, az[i])
    }
  }
}

export function createCrew(ctx, cars) {
  const { loco, cargo, coach, gunwagon, caboose } = cars
  const furs = []
  ctx.furHead = ctx.mats.shell(new THREE.Vector3(-0.75, -0.45, 0), 0.027)
  ctx.furTail = ctx.mats.shell(new THREE.Vector3(0, 1, 0), 0.085)
  ctx.addFur = (geo, parent) => { const f = furGeometry(geo); if (!f.index.count) return; const h = new THREE.Mesh(f, ctx.furHead); h.receiveShadow = true; h.frustumCulled = false; parent.add(h); furs.push([f, h]) }
  const FACE = -Math.PI / 2 // turned toward the viewer
  // y: soles are 1.4425 below the origin, the seat 0.905 (see crew.py)
  const chars = [
    makeToon(ctx, 'fox', loco, { pos: [-1.6, 2.27, 0.58], yaw: FACE + 0.42, scale: 0.88, place: 'cab' }),
    makeToon(ctx, 'raccoon', cargo, { pos: [1.36, 1.86 + 0.905 * 0.96, 0.02], yaw: FACE + 0.12, scale: 0.96, place: 'seat' }),
    makeToon(ctx, 'rabbit', gunwagon, { pos: [-1.02, 1.09 + 1.4425, 0.0], yaw: FACE + 0.22, scale: 1.0, place: 'deck' }),
    makeToon(ctx, 'beaver', caboose, { pos: [-1.50, 1.09 + 1.4425 * 0.70, 0.34], yaw: FACE - 0.2, scale: 0.70, place: 'porch' }),
  ]
  const tails = [
    makeTail(ctx, furs, 'tailPanda', coach, { pos: [-1.38, 2.12, 0.72], scale: 1.0, curl: -2.7, out: 1.75 }),
    makeTail(ctx, furs, 'tailWolf', coach, { pos: [0, 2.12, 0.72], scale: 1.0, curl: -2.2, out: 1.95 }),
    makeTail(ctx, furs, 'tailLion', coach, { pos: [1.38, 2.14, 0.74], scale: 0.95, curl: -2.6, out: 1.7, stiff: 42 }),
    makeTail(ctx, furs, 'tailFox', loco, { pos: [-2.18, 1.72, 0.55], scale: 0.95, curl: -2.0, out: 1.5, yaw: -0.75 }),
    makeTail(ctx, furs, 'tailRaccoon', cargo, { pos: [1.14, 1.98, -0.12], scale: 0.95, curl: -1.3, out: 2.35, yaw: -0.25 }),
    makeTail(ctx, furs, 'tailBeaver', caboose, { pos: [-1.56, 1.55, 0.22], scale: 0.72, curl: -0.4, out: 1.5, yaw: -1.35, stiff: 90, idle: 0.4 }),
  ]
  return {
    chars,
    // more layers mean denser hair; zero leaves the painted skin
    setFur(n) { for (const [g, m] of furs) { m.visible = n > 0; if (n) setLayers(g, Math.min(MAX, n)) } },
    cheer(i) { i === undefined ? chars.forEach((c, k) => setTimeout(() => c.cheer(), k * 130)) : chars[i].cheer() },
    update(t, dt, s) { for (const c of chars) c.update(t, dt, s); const h = Math.min(dt, 0.034); for (const f of tails) { f(t, h * 0.5, s); f(t + h * 0.5, h * 0.5, s) } },
  }
}

// Animals that live beside the line
export function createWildlife(scene, ctx) {
  const rand = rng(5)
  const dogs = [], frogs = []
  const place = (name, x, d, list, extra) => { const g = new THREE.Group(); meshes(ctx.lib[name], ctx.mats, g); const z = trackZ(x) + d; const y = name === 'frog' ? -0.2 : groundY(x, z); g.position.set(x, y, z); g.rotation.y = -Math.PI / 2 + (rand() - 0.5); scene.add(g); list.push({ g, y, x, z, o: rand() * 9, ...extra }) }
  for (const [x, d] of [[9.5, 3.5], [27, 3.7], [SEG + 6, 3.9], [5 * SEG + 21, 3.6], [5 * SEG + 24, -4.0], [6 * SEG + 16, 3.8]]) place('prairie', x, d, dogs)
  for (let i = 0, tries = 0; i < 6 && tries < 400; tries++) { const x = 2 * SEG + 4 + rand() * 52, d = (rand() > 0.5 ? 1 : -1) * (5 + rand() * 4); if (pond(x, trackZ(x) + d) > 0.95) { place('frog', x, d, frogs); i++ } }
  const birds = []
  for (let f = 0; f < 3; f++) for (let i = 0; i < 5; i++) {
    const g = new THREE.Group(); meshes(ctx.lib.birdBody, ctx.mats, g, false)
    const wings = [1, -1].map((s) => { const w = new THREE.Group(); ctx.lib.birdWing.forEach(({ geo }) => { const m = new THREE.Mesh(geo, ctx.mats.wing); w.add(m) }); w.scale.z = -s; g.add(w); return w })
    g.scale.setScalar(0.85); scene.add(g); birds.push({ g, wings, f, i, o: rand() * 6 })
  }
  let alarm = 0
  return {
    scare() { alarm = 1 },
    update(t, dt, trainX) {
      alarm = Math.max(0, alarm - dt * 0.3)
      for (const d of dogs) {
        if (Math.abs(d.x - trainX) > 45) continue
        const up = THREE.MathUtils.smoothstep(Math.sin(t * 0.7 + d.o), -0.55, -0.25) * (1 - THREE.MathUtils.smoothstep(alarm, 0, 0.12))
        d.g.position.y += (d.y - 0.95 * (1 - up) - d.g.position.y) * Math.min(1, dt * 9)
        d.g.rotation.y = -Math.PI / 2 + Math.sin(t * 0.8 + d.o) * 0.9; d.g.rotation.z = Math.sin(t * 6 + d.o) * 0.02
      }
      for (const f of frogs) {
        if (Math.abs(f.x - trainX) > 45) continue
        const c = (t * 0.32 + f.o) % 2, j = Math.min(1, (c % 1) * 3.2), dir = c < 1 ? 1 : -1
        f.g.position.x = f.x + (c < 1 ? j : 1 - j) * 1.1; f.g.position.y = f.y + Math.sin(j * Math.PI) * 0.75
        f.g.rotation.y = dir > 0 ? 0.2 : Math.PI + 0.2; f.g.rotation.z = Math.cos(j * Math.PI) * 0.4 * (j < 1 ? 1 : 0)
        f.g.scale.set(1, j < 1 ? 1.08 : 1 + Math.sin(t * 6 + f.o) * 0.03, 1)
      }
      for (const b of birds) {
        const s = 5.2 + b.f, w = 110
        const x = trainX - 55 + ((t * s + b.f * 37 + b.i * 1.7) % w)
        b.g.position.set(x - Math.abs(b.i - 2) * 1.5, 20.5 + b.f * 2.5 + Math.sin(t * 0.6 + b.o) * 0.8 + alarm * 5, -24 - b.f * 11 + (b.i - 2) * 1.9)
        const glide = Math.sin(t * 0.5 + b.o) > 0.35 && alarm < 0.1
        const a = glide ? 0.16 + Math.sin(t * 1.5 + b.o) * 0.05 : Math.sin(t * 9 + b.o) * 0.62
        b.wings[0].rotation.x = a; b.wings[1].rotation.x = -a
        b.g.rotation.z = Math.sin(t * 0.6 + b.o) * 0.08
      }
    },
  }
}
