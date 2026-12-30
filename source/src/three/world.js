import { fileUrl } from '../lib/files.js'
import { spawnBuilder } from './spawn.js'
import * as THREE from 'three'
import { BIOMES, SEG, START, trackZ, groundY, gorge } from './palette.js'
import { createMaterials, shared } from './materials.js'
import { createTerrain, geometry } from './terrain.js'
import { createScenery, createStations } from './scenery.js'
import { createTrain } from './train.js'
import { createWildlife } from './crew.js'
import { createLife } from './life.js'
import sizes from './sizes.json'
import { createSky, createClouds, createPuffs, createMotes } from './atmosphere.js'
import { createPost } from './post.js'

// Camera marks along the route: [route position, camera offset, look-at offset, focus blur]
// Offsets are measured from the engine. Between stations the shot changes with the scroll.
const MODELS = ['train', 'crew', 'built', 'nature']

export const SHOTS = [
  [0, [8.2, 3.1, 17.5], [-5.4, 6.3, 0], 0.75],
  [0.45, [12.5, 2.0, 8.5], [-3, 3.0, 0], 1],
  [1.0, [-5, 9.5, 18], [-5, 1.8, 0], 0],
  [1.62, [13, 5.6, 14.5], [-4, 1.8, 0], 0.35],
  [1.86, [9.5, 2.4, 10.5], [-4, 2.4, 0], 0.7],
  [2.1, [10, 6.5, 14], [-4, 2.4, 0], 0],
  [2.75, [-16, 3.0, 11.5], [-8, 2.5, 0], 0.7],
  [3.1, [-12, 7.5, 16], [-5, 2.4, 0], 0],
  [3.62, [12, 7.4, 17], [-5, 0.6, 0], 0.3],
  [3.88, [11, 2.5, 9.5], [-4, 2.6, 0], 0.7],
  [4.2, [9, 5.5, 14], [-5, 2.6, 0], 0],
  [4.8, [-26, 3.6, 9.5], [-17, 2.4, 0], 0.8],
  [5.15, [-8, 7, 18], [-7, 2.8, 0], 0],
  [5.8, [11, 2.2, 11], [-5, 3.0, 0], 0.75],
  [6.15, [10, 6.5, 16], [-4, 2.6, 0], 0],
  [6.75, [-3, 2.6, 13], [-8, 2.6, 0], 0.7],
  [7, [6, 4.6, 20], [-5, 4.4, 0], 0],
]

const { lerp, clamp, smoothstep } = THREE.MathUtils

// Quality steps, lightest first. The page starts in the middle and moves on its own.
const LEVELS = [
  { px: 0.75e6, ao: false, dof: false, fur: 0, shadowEvery: 4 },
  { px: 1.05e6, ao: false, dof: false, fur: 6, shadowEvery: 3 },
  { px: 1.5e6, ao: false, dof: false, fur: 10, shadowEvery: 2 },
  { px: 2.1e6, ao: false, dof: true, fur: 14, shadowEvery: 2 },
  { px: 2.6e6, ao: true, dof: true, fur: 18, shadowEvery: 1 },
]
const TOTAL = Object.values(sizes).reduce((a, b) => a + b)
const rest = () => new Promise((r) => setTimeout(r)) // lets the page scroll and paint between steps

function firstLevel(gl) {
  if (window.__level !== undefined) return window.__level
  const ext = gl.getExtension('WEBGL_debug_renderer_info')
  const name = ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : ''
  if (/swiftshader|llvmpipe|software|basic render/i.test(name)) return -1
  if (matchMedia('(pointer: coarse)').matches) return Math.min(window.innerWidth, window.innerHeight) < 560 ? 1 : 2
  if (/intel|uhd|iris|vega \d|radeon\(tm\) graphics/i.test(name)) return 1
  return /rtx|radeon rx|apple m\d/i.test(name) ? 3 : 2
}

export async function createWorld(canvas, { stations, reduced, onProgress, onSound = () => {}, onCut = () => {}, getProgress = () => 0 } = {}) {
  const small = Math.min(window.innerWidth, window.innerHeight) < 560
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false })
  let level = firstLevel(renderer.getContext())
  // No graphics card available to the browser: small picture, few frames, smooth page
  const lite = level === -1
  if (lite) level = 0
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = THREE.PCFSoftShadowMap
  renderer.shadowMap.autoUpdate = false
  renderer.toneMapping = THREE.NoToneMapping // the grade pass handles it

  const scene = new THREE.Scene()
  scene.fog = new THREE.Fog('#fff', 48, 215)
  const camera = new THREE.PerspectiveCamera(36, 1, 0.4, 460)

  // ---- textures here, everything heavy in the worker
  const tl = new THREE.TextureLoader()
  const tex = (f, srgb) => new Promise((ok, no) => tl.load(fileUrl(`visual/textures/${f}`), (t) => { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; ok(t) }, undefined, no))
  const pics = Promise.all([tex('noise.png'), tex('wood.jpg'), tex('puffs.png'), tex('rock.webp'), tex('foliage.webp', true), ...[0, 1, 2, 3].map((i) => tex(`cloud${i}.webp`, true))])
  const worker = spawnBuilder()
  const lib = {}, queue = []
  let plan
  const ready = new Promise((ok, no) => {
    worker.onerror = (e) => no(new Error(e.message || 'worker failed'))
    worker.onmessage = ({ data: d }) => {
      if (d.type === 'bytes') onProgress?.(Math.min(0.8, (d.got / TOTAL) * 0.8))
      else if (d.type === 'models') for (const n in d.lib) lib[n] = d.lib[n].map((p) => ({ cls: p.cls, geo: geometry(p) }))
      else if (d.type === 'layout') plan = d
      else if (d.type === 'error') no(new Error(d.message))
      else if (d.type === 'done') ok()
      else queue.push(d)
    }
  })
  worker.postMessage({ urls: Object.fromEntries(MODELS.map((n) => [n, fileUrl(`visual/models-3d/${n}.json`)])), low: small })
  const [noise, wood, puffTex, rock, foliage, ...cloudTex] = await pics
  noise.anisotropy = wood.anisotropy = 4; rock.anisotropy = 4; foliage.anisotropy = 2; foliage.wrapS = foliage.wrapT = THREE.ClampToEdgeWrapping
  await ready
  worker.terminate()

  const mats = createMaterials({ noise, wood, rock, foliage })
  const ctx = { lib, mats }
  const sky = createSky(scene)
  const clouds = createClouds(scene, cloudTex)
  const ground = createTerrain(scene)
  for (const d of queue) { ground.add(d.g, d.type === 'rail') }
  await rest()
  const scenery = createScenery(scene, ctx)
  for (let i = 0; i < plan.items.length; i++) { scenery.place(plan.items[i]); if (i % 60 === 59) await rest() }
  scenery.wire(plan.wire)
  createStations(scene, stations)
  await rest()
  const train = createTrain(ctx)
  scene.add(train.group)
  const wildlife = createWildlife(scene, ctx)
  const life = createLife(scene)
  const puffs = createPuffs(scene, puffTex, small ? 110 : 210)
  const motes = createMotes(scene, small ? 140 : 360)
  onProgress?.(0.84)
  await rest()

  const hemi = new THREE.HemisphereLight('#fff', '#a87858', 0.5)
  const sun = new THREE.DirectionalLight('#fff', 3)
  sun.castShadow = true
  sun.shadow.mapSize.setScalar(small ? 1024 : 2048)
  Object.assign(sun.shadow.camera, { left: -38, right: 26, top: 24, bottom: -20, near: 5, far: 100 })
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.045; sun.shadow.radius = 3.2
  const fill = new THREE.DirectionalLight('#9fc4ff', 0.35) // cool bounce from the open sky
  const beam = new THREE.SpotLight('#ffdf9a', 0, 42, 0.46, 0.75, 1.1)
  const fire = new THREE.PointLight('#ff8a35', 0, 7, 1.6)
  train.loco.add(beam, beam.target, fire)
  beam.position.set(2.7, 3.1, 0); beam.target.position.set(16, -0.5, 0); fire.position.set(-1.4, 1.9, 0)
  const lamp = new THREE.PointLight('#ffc878', 0, 13, 1.5)
  scene.add(hemi, sun, sun.target, fill, lamp)

  const post = createPost(renderer, scene, camera)
  const C = Object.fromEntries(['top', 'low', 'sun', 'mote', 'cloud', 'shade', 'ground', 'hill'].map((k) => [k, new THREE.Color()]))
  const A0 = new THREE.Color(), B0 = new THREE.Color()
  const blendAt = (v) => {
    const k = clamp(Math.floor(v), 0, BIOMES.length - 2), f = v - k, m = smoothstep(f, 0.5, 0.9), a = BIOMES[k], b = BIOMES[k + 1]
    for (const key in C) C[key].set(a[key]).lerp(B0.set(b[key]), m)
    return { f, mix: m, night: lerp(a.night, b.night, m), sunI: lerp(a.sunI, b.sunI, m), amb: lerp(a.amb, b.amb, m) }
  }

  // Reflections: one small sky for every half station, all made before the page is revealed
  const envs = [], ENVS = BIOMES.length * 3 - 2
  let envAt
  {
    const pmrem = new THREE.PMREMGenerator(renderer), es = new THREE.Scene(), eSky = createSky(es)
    const floor = new THREE.Mesh(new THREE.CircleGeometry(280, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial()); floor.position.y = -14
    const soft = new THREE.Mesh(new THREE.PlaneGeometry(120, 70), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); soft.position.set(60, 150, 130); soft.lookAt(0, 0, 0) // big soft window for highlights
    es.add(floor, soft)
    const bake = (i) => {
      const { night } = blendAt(Math.floor(i / 3) + [0, 0.65, 0.76][i % 3])
      eSky.u.top.value.copy(C.top); eSky.u.low.value.copy(C.low); eSky.u.sunC.value.copy(C.sun); eSky.u.sunD.value.set(0.5, 0.62, 0.6).normalize(); eSky.u.night.value = night
      floor.material.color.copy(C.ground).multiplyScalar(0.55); soft.material.color.copy(C.sun).multiplyScalar(2.4 - night * 1.3)
      envs[i] = pmrem.fromScene(es, 0.02, 1, 400).texture
    }
    envAt = (i) => { if (!envs[i]) { const keep = [C.top, C.low, C.sun, C.ground, C.hill].map((c) => c.clone()); bake(i); [C.top, C.low, C.sun, C.ground, C.hill].forEach((c, k) => c.copy(keep[k])) } return envs[i] }
  }
  scene.environment = envAt(0)

  let u = 0, target = 0, x = START, speed = 0, accel = 0, paused = false, running = true, raf = 0, last = 0, drawn = 0, t = 0, dirty = true, override = null, disposed = false, ratio = 1, frame = 0, held = false
  let soft = 0, pull = 0, quiet = false, steam = 0, dust = 0, hiss = 0, lookW = 0, aim = 0.15, shake = 0
  const ptr = new THREE.Vector2(), ptrT = new THREE.Vector2()
  const pos = new THREE.Vector3(), look = new THREE.Vector3(), chimney = new THREE.Vector3(), tmp = new THREE.Vector3(), vel = new THREE.Vector3(), focus = new THREE.Vector3()
  const ray = new THREE.Raycaster(), plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -0.2)

  const size = {}
  let act = -1 // seconds into the opening, or -1
  function resize() {
    const w = canvas.clientWidth || window.innerWidth, h = canvas.clientHeight || window.innerHeight
    ratio = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt((lite ? 0.3e6 : LEVELS[level].px) / (w * h)))
    const same = size.w === w && size.h === h && size.r === ratio
    if (!same) {
      Object.assign(size, { w, h, r: ratio })
      renderer.setDrawingBufferSize(w, h, ratio) // one reallocation, not two
      post.composer.setSize(w, h, false)
    }
    // The canvas always fills the window. Behind the page the picture is framed for the
    // part below the menu, during the opening for the whole window.
    const bar = act >= 0 ? 0 : document.querySelector('.nav')?.offsetHeight ?? 0
    camera.aspect = w / (h - bar)
    camera.fov = camera.aspect < 0.8 ? 50 : camera.aspect < 1.2 ? 44 : 36
    if (bar) camera.setViewOffset(w, h - bar, 0, -bar, w, h); else camera.clearViewOffset()
    camera.updateProjectionMatrix()
    motes.u.px.value = h * ratio
    dirty = true
  }
  function setLevel(n) {
    level = clamp(n, 0, LEVELS.length - 1)
    const q = LEVELS[level]
    post.set({ ao: q.ao, dof: q.dof }); train.crew.setFur(q.fur)
    resize()
  }

  function shotAt(v) {
    let i = 0
    while (i < SHOTS.length - 2 && v >= SHOTS[i + 1][0]) i++
    const a = SHOTS[i], b = SHOTS[i + 1]
    const f = smoothstep(clamp((v - a[0]) / (b[0] - a[0]), 0, 1), 0, 1)
    return [a[1].map((n, j) => lerp(n, b[1][j], f)), a[2].map((n, j) => lerp(n, b[2][j], f)), lerp(a[3], b[3], f)]
  }

  // Opening shot: the camera waits on the track and the whole train comes at it
  const CUT = 4.1, STAGE = START + 34
  let roll = 0, braked = false // seconds left of the arrival at the first station
  const CRUISE = 0.28 // stations per second, about the pace of a trotting horse next to the track
  const ROLL = 4.6, RUN = 27
  let covered = false, cover = null, backdrop = null
  // The camera is already at the station, the train rolls in from the left
  function arrive() { u = target; pull = 0; roll = ROLL; braked = false; x = START + u * SEG - RUN; speed = (2 * RUN) / ROLL; accel = 0; shake = 0; puffs.clear(); seen = 0 }
  // A long jump through the menu would mean racing through half the country. Instead a bank
  // of steam passes, and the train arrives at the new station at its normal pace.
  let still = 0, held0 = 0, cutting = false
  function longJump(dt) {
    still = Math.abs(target - held0) < 0.0005 ? still + dt : 0; held0 = target
    if (cutting || still < 0.12 || Math.abs(target - u) < 1.35) return
    cutting = true; onCut(); setTimeout(() => { if (!disposed) { if (wish && level < ceiling) { setLevel(level + 1); trial = 240 } wish = 0; arrive() } cutting = false }, 330)
  }
  function openingShot() {
    const k = clamp(act / CUT, 0, 1), e = 1 - (1 - k) ** 1.7 // fast at first, then the brakes
    const nx = lerp(START - 28, STAGE - 6.4, e), side = smoothstep(k, 0.25, 0.95)
    const cx = STAGE + 1.4 - k * 0.6, cz = trackZ(cx) + lerp(2.7, 1.15, side)
    pos.set(cx, lerp(1.0, 1.75, side), cz)
    look.set(nx + lerp(1, 2.6, k), lerp(2.6, 2.35, k), trackZ(nx + 2))
    return nx
  }

  function paint(dt) {
    const film = act >= 0
    // The train is heavy: it gathers speed, cruises and brakes, and never overshoots
    if (reduced || paused || !dt) { u = target; pull = 0 } else {
      const gap = Math.abs(target - u), T = 1.05, top = CRUISE * Math.max(1, gap * 0.95), w = 2 / T, z = w * dt, e = 1 / (1 + z + 0.48 * z * z + 0.235 * z * z * z)
      const d = clamp(u - target, -top * T, top * T), aimAt = u - d, k = (pull + w * d) * dt
      pull = (pull - w * k) * e
      const next = aimAt + (d + k) * e
      if (target - u > 0 === next > target) { u = target; pull = 0 } else u = next
    }
    // Arrival: the camera already stands at the station, the train drives into the picture and brakes
    roll = Math.max(0, roll - dt)
    const behind = roll > 0 ? RUN * (roll / ROLL) ** 2 : 0
    if (roll > 0 && roll < 1.7 && !braked) { braked = true; onSound('brake') }
    const nx = film ? openingShot() : START + u * SEG - behind
    const s0 = speed
    speed = dt ? lerp(speed, clamp((nx - x) / dt, -60, 60), 0.35) : 0
    accel = dt ? lerp(accel, clamp((speed - s0) / dt, -160, 160), 0.2) : 0
    x = nx
    ptr.lerp(ptrT, dt ? Math.min(1, dt * 4) : 0)
    aim = Math.max(0, aim - dt * 0.35)
    lookW = lerp(lookW, aim > 0 ? 1 : 0, Math.min(1, dt * 3))
    shared.uTime.value = t

    // ---- palette
    const { f, mix, night, sunI, amb } = blendAt(film ? 0 : u)
    const env = envAt(film ? 0 : Math.min(ENVS - 1, Math.max(0, Math.floor(u)) * 3 + (f < 0.62 ? 0 : f < 0.72 ? 1 : f < 0.8 ? 2 : 3)))
    if (scene.environment !== env) scene.environment = env
    sky.u.top.value.copy(C.top); sky.u.low.value.copy(C.low); sky.u.sunC.value.copy(C.sun); sky.u.night.value = night
    scene.fog.color.copy(C.low).lerp(C.hill, 0.42)
    scene.fog.near = lerp(48, 30, night); scene.fog.far = lerp(215, 150, night)
    sun.color.copy(C.sun); sun.intensity = sunI
    hemi.color.copy(C.top).lerp(C.low, 0.5); hemi.groundColor.copy(C.ground); hemi.intensity = 1.15 * amb
    fill.color.copy(C.top).lerp(A0.set('#ffffff'), 0.35); fill.intensity = 0.85 * amb
    scene.environmentIntensity = 0.85 * amb
    shared.uNight.value = night
    shared.uSunC.value.copy(C.sun).multiplyScalar(sunI)
    shared.uRim.value.copy(C.low).lerp(C.top, 0.35).multiplyScalar(1.1)
    beam.intensity = night * 150 + (film ? 90 : 0)
    fire.intensity = (0.5 + night) * (9 + Math.sin(t * 13) * 1.6 + Math.sin(t * 23) * 1.2)
    clouds.mats.forEach((m) => { m.color.copy(C.cloud).multiplyScalar(1.55 - night * 0.5); m.opacity = 1 - night * 0.45 })
    post.grade.get('shade').value.copy(C.shade)

    // ---- camera
    const [cp, cl, blur] = override || shotAt(u)
    const narrow = camera.aspect < 0.8, back = narrow ? 1.35 : camera.aspect < 1.2 ? 1.14 : 1
    const cx = x + behind
    const z0 = trackZ(cx + cl[0] * 0.5)
    shake = lerp(shake, Math.min(0.35, Math.abs(speed) * 0.01), Math.min(1, dt * 2))
    const jx = Math.sin(t * 17) * 0.012 * shake, jy = Math.sin(t * 23 + 1) * 0.016 * shake
    if (!film) {
    pos.set(cx + cp[0] * back + ptr.x * 1.5, cp[1] * back + ptr.y * 0.8 + Math.sin(t * 0.4) * 0.06, z0 + cp[2] * back)
    pos.y = Math.max(pos.y, groundY(pos.x, pos.z) * (1 - gorge(pos.x, pos.z)) + 1.0)
    look.set(cx + cl[0] + (narrow ? 3.0 : 0) + ptr.x * 0.4, cl[1], z0)
    }
    camera.position.set(pos.x + (film ? 0 : jx), pos.y + (film ? 0 : jy), pos.z)
    camera.lookAt(look)
    camera.updateMatrixWorld()

    sky.mesh.position.copy(camera.position)
    sky.u.sunD.value.set(0.30, 0.235, -1).normalize()
    clouds.update(t, camera.position.x)
    sun.position.set(cx + 15, 30, 24); sun.target.position.set(cx - 6, 0, 0)
    fill.position.set(x - 20, 14, 26)
    shared.uSunV.value.set(21, 30, 24).normalize().transformDirection(camera.matrixWorldInverse)
    shared.uTrain.value.set(x, 0, trackZ(x), speed)
    const wind = 1 + Math.sin(t * 0.23) * 0.45 + Math.sin(t * 0.61 + 2) * 0.25
    shared.uWind.value = reduced ? 0 : wind
    if (aim > 0.02) { ray.setFromCamera(ptr, camera); if (ray.ray.intersectPlane(plane, tmp)) shared.uPointer.value.copy(tmp) } else shared.uPointer.value.y = lerp(shared.uPointer.value.y, -9, 0.04)

    // ---- actors
    train.update(x, t, dt, { u: film ? 0 : u, speed, accel, look: ptr, lookW, wind: reduced ? 0 : wind })
    scenery.update(t, x); wildlife.update(t, dt, x); life.update(t, dt, x, wind, puffs)
    { const lx = Math.round((x - 23) / 10) * 10 + 17; lamp.position.set(lx, 2.6, trackZ(lx) - 2.6); lamp.intensity = night * 14 }
    shared.uFurV.value.set(clamp(-speed * 0.02, -0.5, 0.5) + Math.sin(t * 2.3) * 0.06 * wind, 0, Math.sin(t * 1.7) * 0.05 * wind)

    // ---- smoke, steam, dust
    train.loco.updateMatrixWorld(true)
    chimney.set(1.98, 4.0, 0).applyMatrix4(train.loco.matrixWorld)
    if (dt) {
      const v = Math.abs(speed)
      steam += dt * (8 + Math.min(34, v * 1.8))
      while (steam > 1) {
        steam -= 1
        const beat = 0.75 + 0.5 * Math.max(0, Math.sin((x / 0.68) * 2))
        vel.set(speed * 0.18 + (Math.random() - 0.5) * 0.5, 3.1 + Math.random() * 0.9 + v * 0.05, (Math.random() - 0.5) * 0.5)
        tmp.copy(chimney); tmp.x -= speed * dt * Math.random()
        puffs.emit(tmp, vel, { time: 2.6 + Math.random() * 0.8, size: 0.62 * beat, grow: 2.7, lift: 0.35, drag: 0.9, alpha: 1, heat: 0.55 + night * 0.35, color: Math.random() > 0.8 ? '#e9e2ec' : '#ffffff' })
      }
      dust += dt * Math.min(26, v * 1.5)
      const g = gorge(x - 8, trackZ(x - 8))
      while (dust > 1) {
        dust -= 1
        const o = -24 + Math.random() * 27, px = x + o, side = Math.random() > 0.35 ? 1 : -1
        if (g > 0.3 && gorge(px, trackZ(px)) > 0.2) continue
        tmp.set(px, 0.22, trackZ(px) + side * (1.25 + Math.random() * 0.4)); vel.set(speed * 0.12, 0.7 + Math.random() * 0.6, side * (0.7 + Math.random()))
        A0.copy(C.ground).lerp(B0.set('#fff'), 0.28)
        puffs.emit(tmp, vel, { time: 1.5 + Math.random(), size: 0.34, grow: 3.4, lift: 0.05, drag: 1.6, alpha: 0.5, color: A0 })
      }
      hiss -= dt * (v < 2 ? 1 : 0.2)
      if (hiss < 0) { // cylinder cocks let off steam while standing
        if (hiss < -0.7) { hiss = 3 + Math.random() * 3; quiet = false }
        else if (!quiet) { quiet = true; onSound('hiss') }
        if (Math.random() < 0.6) for (const s of [1, -1]) { tmp.set(2.4, 0.62, s * 1.15).applyMatrix4(train.loco.matrixWorld); vel.set(0.5, 0.2, s * 2.2); puffs.emit(tmp, vel, { time: 1.1, size: 0.22, grow: 4.5, lift: 0.8, drag: 2.2, alpha: 0.62 }) }
      }
    }
    puffs.u.sunC.value.copy(C.sun).multiplyScalar(sunI * 0.92); puffs.u.skyC.value.copy(C.top).lerp(A0.set('#ffffff'), 0.55).multiplyScalar(0.92 * amb); puffs.u.bounce.value.copy(C.shade).lerp(C.low, 0.55).multiplyScalar(0.85 * amb); puffs.u.fogC.value.copy(scene.fog.color)
    puffs.update(dt, t, camera.position, wind * 1.1 + 0.2)
    motes.u.cx.value = camera.position.x; motes.u.color.value.copy(C.mote)
    motes.u.snow.value = clamp(1.25 - Math.abs((film ? 0 : u) + (mix - f) * 0.6 - 3.05) * 1.7, 0, 1)

    focus.set(cx + 0.6, 2.2, trackZ(cx) + 0.7)
    // Everything is sharp while the train comes in; the soft background fades in slowly afterwards
    soft = film || roll > 0 || reduced ? 0 : lerp(soft, blur * 0.7, Math.min(1, dt * 0.7))
    post.setFocus(focus, soft)
    renderer.shadowMap.needsUpdate = !dt || frame % LEVELS[level].shadowEvery === 0
    frame++
    post.composer.render(dt || 0.016)
  }

  // Watches real frame times. Slow frames lower the quality at once; steady ones
  // earn a try at the next step, but only while nobody is scrolling.
  // Steps up wait for the next bank of steam, where the change cannot be seen.
  let wish = 0, slow = 0, calm = 0, ceiling = LEVELS.length - 1, trial = 0, seen = 0
  function guard(ms) {
    if (lite || window.__level !== undefined || ms > 400 || ++seen < 20) return
    const bad = ms > 21.5
    slow = bad ? slow + (ms > 60 ? 5 : ms > 34 ? 2 : 1) : Math.max(0, slow - 0.6)
    calm = bad || Math.abs(speed) > 0.4 ? 0 : calm + 1
    if (trial) trial--
    if (slow > 16 && level > 0) { if (trial) ceiling = level - 1; setLevel(level - 1); slow = calm = seen = 0 }
    else if (calm > 240 && level < ceiling) { wish = 1; calm = 0 }
  }

  let seenTarget = 0, filmMs = 0, filmN = 0
  function loop(now) {
    raf = requestAnimationFrame(loop)
    if (!running) return
    if (lite && act < 0 && now - last < (Math.abs(target - seenTarget) > 0.0005 ? 600 : 140)) { seenTarget = target; return }
    seenTarget = target
    // Standing still behind a panel: half the frames are plenty
    const idle = u > 0.4 && Math.abs(target - u) < 0.002 && aim <= 0
    if (idle && now - last < 30) return
    const raw = (now - last) / 1000
    last = now
    const dt = clamp(raw, 0.001, lite ? 0.15 : 0.05)
    if (reduced || paused) {
      if (!dirty && now - drawn < 500) return
      dirty = false; drawn = now
      return paint(0)
    }
    t += dt
    if (act >= 0) {
      act += dt
      if (act > 0.6) { filmMs += raw * 1000; filmN++ }
      if (act > CUT * 0.86 && !covered) { covered = true; cover?.() }
      return paint(dt)
    }
    longJump(dt)
    prepare(now)
    if (roll <= 0) guard(raw * (idle ? 500 : 1000))
    paint(dt)
  }

  // Next stations are drawn once, tiny and out of sight, while nobody is scrolling, so
  // their models are already on the graphics card when the train gets there.
  const thumb = new THREE.WebGLRenderTarget(24, 14), warm = SHOTS.slice(1).map((s) => s[0])
  let lastWarm = 0
  function prepare(now) {
    if ((!warm.length && envs.filter(Boolean).length === ENVS) || now - lastWarm < 260 || Math.abs(target - u) > 0.01 || roll > 0) return
    lastWarm = now; seen = 0
    for (let i = 0; i < ENVS; i++) if (!envs[i]) { envAt(i); break }
    if (!warm.length) return
    const v = warm.shift(), [cp, cl] = shotAt(v), wx = START + v * SEG
    const p = camera.position.clone(), q = camera.quaternion.clone()
    camera.position.set(wx + cp[0], cp[1], trackZ(wx) + cp[2]); camera.lookAt(wx + cl[0], cl[1], trackZ(wx)); camera.updateMatrixWorld()
    scenery.update(t, wx); renderer.shadowMap.needsUpdate = false
    renderer.setRenderTarget(thumb); renderer.render(scene, camera); renderer.setRenderTarget(null)
    camera.position.copy(p); camera.quaternion.copy(q); camera.updateMatrixWorld(); scenery.update(t, x)
  }

  setLevel(level)
  const vis = () => { running = !document.hidden && !held; last = performance.now(); seen = 0 }
  window.addEventListener('resize', resize)
  document.addEventListener('visibilitychange', vis)
  // Every shader is compiled before the first picture; models of later stations follow in prepare()
  await renderer.compileAsync(scene, camera).catch(() => {})
  onProgress?.(0.95)
  target = u = clamp(getProgress(), 0, BIOMES.length - 1); x = START + u * SEG
  resize()
  if (reduced) { t = 3; paint(0) } else for (let i = 0; i < 2; i++) { t += 0.05; paint(0.05); await rest() }
  onProgress?.(1)
  raf = requestAnimationFrame((n) => { last = n; loop(n) })

  const boom = () => {
    train.cannon.updateWorldMatrix(true, false)
    tmp.set(1.35, 0, 0).applyMatrix4(train.cannon.matrixWorld)
    const d = new THREE.Vector3(1, 0, 0).transformDirection(train.cannon.matrixWorld)
    for (let i = 0; i < 16; i++) puffs.emit(tmp, d.clone().multiplyScalar(2 + Math.random() * 7).add(new THREE.Vector3((Math.random() - 0.5) * 2, Math.random() * 1.4, (Math.random() - 0.5) * 2)), { time: 1.3 + Math.random(), size: 0.4, grow: 3.2, drag: 3.2, heat: 1, alpha: 0.95 })
    train.fire(); wildlife.scare()
  }
  return {
    get level() { return level }, get x() { return x }, get t() { return t }, crew: train.crew,
    scene, renderer,
    stats() { renderer.info.autoReset = false; renderer.info.reset(); frame = 0; paint(0.016); const { calls, triangles } = renderer.info.render; renderer.info.autoReset = true; return { calls, triangles, level } },
    setProgress(v) { target = clamp(v, 0, BIOMES.length - 1); dirty = true },
    setPointer(px, py) { ptrT.set(px, py); aim = 1 },
    setPaused(v) { paused = v; dirty = true },
    // What the sound engine needs to know
    sound: () => ({ u: act >= 0 ? 0 : u, speed: running && !paused && !reduced ? Math.abs(speed) : 0, film: act >= 0 ? clamp(act / CUT, 0, 1) : -1 }),
    // The page holds the world while the trailer plays, so the video gets the whole machine
    hold(v) { held = v; vis() },
    // Plays the opening. onCover runs when the engine fills the picture; call finish() behind the steam.
    open(onCover) {
      cover = onCover; covered = false; speed = 0
      const at = (n, px, pz, ry, s) => { for (const { cls, geo } of lib[n] || []) { const m = new THREE.Mesh(geo, mats[cls]); m.position.set(px, 0, pz); m.rotation.y = ry; m.scale.setScalar(s); backdrop.add(m) } }
      backdrop = new THREE.Group()
      const land = new THREE.Mesh(new THREE.CircleGeometry(280, 40).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#dc8a4c', roughness: 1 })); land.position.set(-40, -0.9, 0); backdrop.add(land)
      at('rangeSandA', -112, -30, 1.5, 1.5); at('rangeSandB', -106, 34, 1.4, 1.5); at('rangeSandA', -30, 66, 3.1, 1.3); at('cliffSand', -18, 34, 2, 1.6); at('spireSand', -44, 24, 0, 1.5)
      scene.add(backdrop)
      act = 0; x = START - 28; shake = 1; running = !document.hidden; last = performance.now(); resize(); paint(0.016)
    },
    film(a) { act = a; for (let i = 0; i < 8; i++) { t += 0.04; act = a - (7 - i) * 0.04; paint(0.04) } running = false },
    finish() {
      if (act < 0) return
      act = -1; if (backdrop) { scene.remove(backdrop); backdrop = null }
      // the opening doubles as a speed test, its result is applied behind the steam
      const ms = filmN > 20 ? filmMs / filmN : 16
      if (!lite && window.__level === undefined && ms > 21) setLevel(level - (ms > 34 ? 2 : 1)); else resize()
      arrive()
    },
    whistle() {
      if (reduced || paused) return
      train.hop(); wildlife.scare()
      const w = new THREE.Vector3(-0.38, 3.0, 0).applyMatrix4(train.loco.matrixWorld)
      for (let i = 0; i < 14; i++) puffs.emit(w, new THREE.Vector3((Math.random() - 0.5) * 1.2, 4 + Math.random() * 3, (Math.random() - 0.5) * 1.2), { time: 1.4 + Math.random() * 0.6, size: 0.3, grow: 4, drag: 1.8, alpha: 0.9 })
    },
    // What is under the cursor: the cannon wagon fires, the rest whistles
    hits(px, py) {
      ray.setFromCamera(new THREE.Vector2(px, py), camera)
      if (ray.intersectObject(train.cannon, true).length || ray.intersectObject(train.cars.gunwagon, true).length) { if (!reduced && !paused) boom(); return 'cannon' }
      return ray.intersectObject(train.group, true).length ? 'train' : null
    },
    snap(v, shot, n = 30, dt = 0.05, drift = 0) { override = shot || null; for (let i = 0; i < n; i++) { u = target = v - drift * (1 - i / n); if (i === 0) x = START + u * SEG; t += dt; paint(dt) } running = false },
    dispose() {
      if (disposed) return
      disposed = true
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', resize)
      document.removeEventListener('visibilitychange', vis)
      scene.traverse((o) => { o.geometry?.dispose(); if (o.material) [].concat(o.material).forEach((m) => { m.map?.dispose(); m.dispose() }) })
      post.composer.dispose(); envs.forEach((e) => e?.dispose()); renderer.dispose()
    },
  }
}
