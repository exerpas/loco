// A cartoon character with a real skeleton: hips, spine, chest, neck, two-joint arms with
// wrists, and legs that keep their feet on the floor. Joints, eye and brow places match
// tools/blender/crew.py. All angles in the poses are degrees.
import * as THREE from 'three'

const EYE = { fox: [0.200, 0.108, 0.335, 0.066, 0.086, 0.112, 0.30], raccoon: [0.196, 0.110, 0.325, 0.066, 0.086, 0.108, 0.30], rabbit: [0.180, 0.112, 0.345, 0.066, 0.090, 0.120, 0.34], beaver: [0.196, 0.108, 0.345, 0.066, 0.080, 0.102, 0.30] }
const BROW = { fox: [0.262, 0.112, 0.478], raccoon: [0.258, 0.114, 0.464], rabbit: [0.232, 0.118, 0.492], beaver: [0.262, 0.110, 0.474] }
const EARS = { fox: [-0.03, 0.165, 0.485], raccoon: [-0.03, 0.215, 0.455], rabbit: [-0.04, 0.095, 0.52], beaver: [-0.04, 0.245, 0.43] }
// x forward, y up, z toward the character's right
const J = { hips: [0, -0.80, 0], spine: [0, -0.62, 0], chest: [0, -0.36, 0], shoulder: [0, -0.11, 0.205], elbow: [0, -0.11, 0.42], wrist: [0, -0.11, 0.61], thigh: [0, -0.82, 0.115], knee: [0.01, -1.08, 0.125], ankle: [0, -1.30, 0.125] }
const TREE = [['hips'], ['spine', 'hips'], ['chest', 'spine'], ...['L', 'R'].flatMap((s) => [['shoulder' + s, 'chest'], ['elbow' + s, 'shoulder' + s], ['wrist' + s, 'elbow' + s], ['thigh' + s, 'hips'], ['knee' + s, 'thigh' + s], ['ankle' + s, 'knee' + s]])]
const INDEX = Object.fromEntries(TREE.map(([n], i) => [n, i]))
const place3 = (n) => { const s = n.at(-1) === 'L' ? -1 : 1, p = J[n] || J[n.slice(0, -1)]; return new THREE.Vector3(p[0], p[1], p[2] * s) }
const D = Math.PI / 180, S = Math.sin, up = (v) => Math.max(0, v), { clamp } = THREE.MathUtils
const ss = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }

// Which joints carry which point of the clay. Two or three per point, blended across the bends.
function weights(geo, limb) {
  const p = geo.getAttribute('position'), n = p.count, si = new Uint16Array(n * 4), sw = new Float32Array(n * 4)
  for (let i = 0; i < n; i++) {
    const y = p.getY(i), z = p.getZ(i), a = Math.abs(z), k = z < 0 ? 'L' : 'R', w = []
    if (limb) { const e = ss(0.37, 0.47, a), h = ss(0.585, 0.635, a); w.push(['shoulder' + k, 1 - e], ['elbow' + k, e * (1 - h)], ['wrist' + k, e * h]) } else {
      const leg = ss(-0.79, -0.87, y), b = 1 - leg, u = ss(-0.74, -0.56, y), v = ss(-0.50, -0.32, y), kn = ss(-1.03, -1.13, y), an = ss(-1.27, -1.325, y)
      w.push(['hips', b * (1 - u)], ['spine', b * u * (1 - v)], ['chest', b * u * v], ['thigh' + k, leg * (1 - kn)], ['knee' + k, leg * kn * (1 - an)], ['ankle' + k, leg * kn * an])
    }
    w.sort((q, r) => r[1] - q[1])
    for (let j = 0; j < 4; j++) if (w[j]) { si[i * 4 + j] = INDEX[w[j][0]]; sw[i * 4 + j] = w[j][1] }
  }
  geo.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); geo.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4))
}

// ---- poses. hip: x y z. hr, sp: lean, turn, tilt. arms: side (0 hangs, 90 out, 170 up), fwd,
// twist (90 lifts the forearm when the arm is out), elbow, wrist. n: nod, turn, tilt. feet: x, y, pitch.
const rest = (sit) => ({ hip: [0, 0, 0], hr: [0, 0, 0], sp: [2, 0, 0], L: sit ? [16, 34, 0, 46, 0] : [15, 4, 0, 20, 0], R: sit ? [16, 34, 0, 46, 0] : [15, 4, 0, 20, 0], n: [0, 0, 0], fL: sit ? [82, 78, 0] : [0, 0, 0], fR: sit ? [82, 78, 0] : [0, 0, 0], f: [1, 0.35, 0, 0] }) // f: lids open, cheeks up, brows up, brows worried
const pick = (v, a, b) => (v.a > 0.5 ? a : b)
const set = (q, ...n) => n.forEach((x, i) => { if (x !== null) q[i] = x })
const add = (q, ...n) => n.forEach((x, i) => { q[i] += x })

// t: seconds into the act, v: three random numbers that make every performance a little different
const ACTS = {
  wave(p, t, v) { const A = pick(v, p.L, p.R), m = v.a > 0.5 ? 1 : -1, w = S(t * (6.5 + v.b * 2)); set(A, 96 + v.c * 14, 12, 88, 62 + w * 26, w * 16); add(p.sp, 0, 0, -m * 5); add(p.hip, 0, 0, m * 0.025); add(p.n, 2, 0, m * 7 + w * 2); set(p.f, 1, 0.9, 0.7) },
  waveHigh(p, t, v) { const A = pick(v, p.L, p.R), m = v.a > 0.5 ? 1 : -1, w = S(t * 4.6); set(A, 150 + w * 16, 10, 20, 18, w * 22); add(p.sp, -3, 0, -m * 6 + w * 4 * m); add(p.hip, 0, -0.012 + up(w) * 0.014, m * 0.03); add(p.n, 6, 0, m * 5); set(p.f, 1.05, 0.8, 1) },
  waveShy(p, t, v) { const A = pick(v, p.L, p.R), m = v.a > 0.5 ? 1 : -1, w = S(t * 9); set(A, 26, 32, 18, 112 + w * 5, w * 20); add(p.n, -6, m * 8, m * 11); add(p.sp, 4, 0, m * 3); set(p.f, 0.9, 1.2, 0.5, 0.5) },
  waveBoth(p, t) { const w = S(t * 6), x = S(t * 6 + 0.7); set(p.L, 124 + w * 14, 8, 60, 40 + w * 14, w * 14); set(p.R, 124 + x * 14, 8, 60, 40 + x * 14, x * 14); add(p.hip, 0, -0.02 + Math.abs(S(t * 3)) * 0.02, S(t * 3) * 0.03); add(p.n, 5, 0, S(t * 3) * 6); set(p.f, 1.05, 0.9, 1) },
  jump(p, t) { const c = (t * 1.05) % 1, q = c < 0.3 ? S(c / 0.3 * Math.PI) : 0, air = c > 0.3 && c < 0.72 ? S((c - 0.3) / 0.42 * Math.PI) : 0, land = c > 0.72 ? S((c - 0.72) / 0.28 * Math.PI) : 0; add(p.hip, 0, -0.085 * q + 0.17 * air - 0.06 * land, 0); for (const f of [p.fL, p.fR]) add(f, 0, 0.17 * air, -28 * air); const h = 40 + 115 * Math.max(air, 0) + 20 * q; set(p.L, h, 10 - q * 40, 10, 36, 0); set(p.R, h, 10 - q * 40, 10, 36, 0); add(p.sp, q * 12 - air * 6, 0, 0); add(p.n, air * 10 - q * 6, 0, 0); set(p.f, 1.05, 0.8 + air * 0.4, 1) },
  salute(p, t, v) { const A = pick(v, p.R, p.L), k = ss(0, 0.45, t) * (1 - ss(2.6, 3, t % 3.4)); set(A, 15 + 82 * k, 4 + 26 * k, 78 * k, 20 + 116 * k, 0); add(p.sp, -4 * k, 0, 0); add(p.n, 4 * k, 0, 0); add(p.hip, 0, 0.008 * k, 0); set(p.f, 1, 0.5, 0.4) },
  lookout(p, t, v) { const A = pick(v, p.R, p.L), w = S(t * 1.25); set(A, 96, 32, 78, 132, 0); set(pick(v, p.L, p.R), 34, -8, 0, 78, 0); add(p.sp, 5, w * 10, 0); add(p.hr, 0, w * 5, 0); add(p.n, 0, w * 18, 0); set(p.f, 0.82, 0.8, 0.2) },
  clap(p, t, v) { const w = S(t * (10 + v.b * 2)), o = 20 + up(w) * 26; set(p.L, 20, 62, -64 + o, 62, 0); set(p.R, 20, 62, -64 + o, 62, 0); add(p.hip, 0, -0.012 + 0.012 * w, S(t * 5) * 0.02); add(p.n, 3 + w * 2, 0, S(t * 2.5) * 7); set(p.f, 1, 1.1, 0.9) },
  dance(p, t, v) { const b = t * (5.4 + v.b), w = S(b), x = S(b + 1.2); add(p.hip, 0, -0.045 + Math.abs(w) * 0.035, w * 0.055); add(p.hr, 0, w * 14, w * 5); add(p.sp, 2, -w * 24, -w * 8); set(p.L, 38 + x * 16, 30 + x * 34, 0, 88, 0); set(p.R, 38 - x * 16, 30 - x * 34, 0, 88, 0); add(p.n, S(b * 2) * 5, w * 10, -w * 8); p.fL[1] += up(w) * 0.05; p.fR[1] += up(-w) * 0.05; p.fL[2] -= up(w) * 18; p.fR[2] -= up(-w) * 18; set(p.f, 0.95, 1, 0.8) },
  twist(p, t) { const w = S(t * 7), d = 0.5 + 0.5 * S(t * 1.6); add(p.hip, 0, -0.03 - d * 0.085, 0); add(p.hr, 0, w * 20, 0); add(p.sp, 5, -w * 34, 0); set(p.L, 30, 34 + w * 26, 0, 82, 0); set(p.R, 30, 34 - w * 26, 0, 82, 0); add(p.n, 2, w * 10, 0); set(p.f, 0.8, 1.2, 0.9) },
  sway(p, t) { const w = S(t * 2.2), x = S(t * 2.2 - 0.5); add(p.hip, 0, -0.01, w * 0.045); add(p.sp, 0, 0, -w * 7); set(p.L, 22 + w * 7, 14, 0, 40 + x * 10, x * 8); set(p.R, 22 - w * 7, 14, 0, 40 - x * 10, -x * 8); add(p.n, 0, 0, -x * 12); set(p.f, 0.35, 1.2, 0.6) },
  laugh(p, t) { const w = S(t * 15), k = 0.6 + 0.4 * S(t * 1.7); set(p.L, 26, 26, -62, 92, 0); set(p.R, 26, 26, -62, 92, 0); add(p.sp, -7 * k + w * 1.6, 0, S(t * 2) * 4); add(p.n, 13 * k + w * 2.4, 0, S(t * 2) * 6); add(p.hip, 0, -0.012 + w * 0.006, 0); set(p.f, 0.12, 1.7, 1) },
  scratch(p, t, v) { const A = pick(v, p.R, p.L), m = v.a > 0.5 ? -1 : 1, w = S(t * 13); set(A, 112, 26, 96, 112 + w * 7, w * 10); add(p.n, -2, m * 6, -m * 13); add(p.sp, 0, 0, m * 3); set(p.f, 0.95, 0.4, 0.7, 0.9) },
  stretch(p, t) { const k = ss(0, 1.2, t) * (1 - ss(2.7, 3.7, t)); set(p.L, 15 + 140 * k, 6, 20 * k, 20 + 26 * S(k * 3), 0); set(p.R, 15 + 146 * k, 6, 20 * k, 20 + 30 * S(k * 3), 0); add(p.sp, -11 * k, 0, S(t * 1.2) * 6 * k); add(p.hip, 0, 0.018 * k, 0); add(p.n, 14 * k, 0, S(t) * 5 * k); set(p.f, 1 - 0.95 * k, 0.4 + 0.8 * k, 0.8 * k) },
  shiver(p, t) { const w = S(t * 27); set(p.L, 18 + w, 48, -58, 112, 0); set(p.R, 18 - w, 44, -58, 112, 0); add(p.sp, 9 + w * 0.8, w * 1.4, 0); add(p.hip, 0, -0.035 + S(t * 31) * 0.003, 0); add(p.n, -7, w * 2.4, 0); set(p.f, 0.72, 1, 0.4, 0.8) },
  snow(p, t) { const w = S(t * 1.7), x = S(t * 1.7 + 1); set(p.L, 62, 38 + w * 10, 40, 30, -20); set(p.R, 62, 38 + x * 10, 40, 30, -20); add(p.sp, -6, w * 9, 0); add(p.n, 19, w * 13, x * 6); set(p.f, 1.05, 0.9, 1.1) },
  point(p, t, v) { const A = pick(v, p.L, p.R), m = v.a > 0.5 ? 1 : -1, w = up(S(t * 3.4)); set(A, 78, 46 + w * 8, 30, 8 + (1 - w) * 22, 0); add(p.sp, 3, m * 7, 0); add(p.hr, 0, m * 3, 0); add(p.n, 2, m * 11, 0); set(p.f, 1.05, 0.7, 1) },
  pump(p, t, v) { const A = pick(v, p.R, p.L), w = S(t * 7.5); set(A, 88, 24, 88, 96 - w * 22, 0); set(pick(v, p.L, p.R), 30, -4, 0, 70, 0); add(p.hip, 0, -0.02 + w * 0.018, 0); add(p.sp, 2 - w * 3, 0, 0); add(p.n, w * 4, 0, 4); set(p.f, 0.95, 1, 0.6) },
  bow(p, t) { const k = S(clamp((t % 3.2) / 2.4, 0, 1) * Math.PI); set(p.L, 15 + 52 * k, 4 - 6 * k, 0, 20 + 8 * k, 0); set(p.R, 15 + 16 * k, 4 + 30 * k, -60 * k, 20 + 84 * k, 0); add(p.sp, 25 * k, 0, 0); add(p.hr, 12 * k, 0, 0); add(p.hip, -0.05 * k, -0.02 * k, 0); add(p.n, -12 * k, 0, 0); set(p.f, 1 - 0.7 * k, 0.9, 0.5) },
  banjo(p, t) { const w = S(t * 12), x = S(t * 2.6); set(p.R, 28, 14, -58, 92 + w * 8, w * 14); set(p.L, 44, 40, 10, 72 + x * 7, 0); add(p.sp, -3, 6, x * 4); add(p.hip, 0, -0.018 + Math.abs(S(t * 5.2)) * 0.014, x * 0.025); add(p.n, S(t * 5.2) * 5, 8, x * 8); p.fR[2] -= up(S(t * 5.2)) * 16; set(p.f, 0.4, 1.3, 0.8) },
  hipsNod(p, t) { set(p.L, 46, -14, 4, 92, 0); set(p.R, 46, -14, 4, 92, 0); add(p.sp, -3, S(t * 1.1) * 8, 0); add(p.hip, 0, 0, S(t * 0.9) * 0.025); add(p.n, S(t * 4) * 6, S(t * 1.1) * 12, 0); set(p.f, 0.85, 0.9, 0.4) },
  shrug(p, t) { const k = up(S(t * 2.1)); set(p.L, 24 + 20 * k, 24, 38 * k, 62 + 14 * k, -28 * k); set(p.R, 24 + 20 * k, 24, 38 * k, 62 + 14 * k, -28 * k); add(p.sp, -2 * k, 0, 0); add(p.n, 0, 0, 13 * k); set(p.f, 1, 0.7, 1.1 * k, 0.6 * k) },
  look(p, t, v) { const q = S(t * 0.9 + v.b * 6); add(p.sp, 0, q * 7, 0); add(p.n, S(t * 0.7) * 4, q * 19, S(t * 0.6) * 5); add(p.hip, 0, 0, q * 0.03); set(p.f, 0.95, 0.5, 0.2) },
  // sitting only
  kick(p, t) { const w = S(t * 3.6); set(p.fL, 80, 62 - w * 26, 0); set(p.fR, 80, 62 + w * 26, 0); set(p.L, 27, -14, 0, 14, 0); set(p.R, 27, -14, 0, 14, 0); add(p.sp, -5, 0, w * 3); add(p.n, 5, 0, -w * 8); set(p.f, 0.95, 1, 0.6) },
  drum(p, t) { const w = S(t * 9.5); set(p.L, 14, 40 + up(w) * 13, 0, 52 + up(w) * 24, up(w) * 18); set(p.R, 14, 40 + up(-w) * 13, 0, 52 + up(-w) * 24, up(-w) * 18); add(p.sp, 5, w * 4, 0); add(p.n, S(t * 9.5 * 0.5) * 7, w * 4, S(t * 2.4) * 8); set(p.fL, 82, 74 + up(S(t * 4.75)) * 7, 0); set(p.f, 0.6, 1.2, 0.7) },
  // the beaver's lantern
  lamp(p, t) { const w = S(t * 2.7); set(p.R, 72 + w * 13, 34, 26, 26, 0); add(p.sp, 0, -7, w * 4); add(p.n, 0, -13 + w * 5, w * 5); add(p.hip, 0, 0, w * 0.03); set(p.f, 1, 0.8, 0.6) },
}
// What each one likes to do in each kind of country. They draw from the bag in random order and
// refill it when it is empty, so nothing repeats back to back and it never ends.
const ANY = { fox: ['wave', 'waveHigh', 'pump', 'lookout', 'laugh', 'salute', 'scratch', 'point', 'wave'], raccoon: ['wave', 'waveBoth', 'kick', 'drum', 'clap', 'laugh', 'sway', 'waveShy', 'stretch'], rabbit: ['waveHigh', 'jump', 'dance', 'waveBoth', 'clap', 'twist', 'salute', 'banjo', 'laugh', 'wave'], beaver: ['lamp', 'salute', 'hipsNod', 'waveShy', 'shrug', 'lamp', 'look', 'bow', 'wave'] }
const HERE = [[], ['banjo', 'dance'], ['look', 'scratch', 'point'], ['shiver', 'snow', 'shiver'], ['lookout', 'look', 'point'], ['stretch', 'sway', 'clap'], ['banjo', 'sway', 'dance'], ['stretch', 'waveShy', 'sway']]
const SEAT_BAN = new Set(['jump', 'dance', 'twist', 'bow', 'hipsNod']), SEAT_FIX = new Set(['kick', 'drum']), CAB_BAN = new Set(['jump', 'dance', 'twist', 'bow', 'banjo', 'waveBoth']), PORCH_BAN = new Set(['jump', 'dance', 'waveHigh', 'waveBoth', 'stretch', 'banjo', 'twist'])

const RIGHT = new Set(['salute', 'lookout', 'scratch', 'pump']) // acts whose first choice is the right hand

export function makeToon(ctx, name, parent, { pos, yaw, scale, place }) {
  const { lib, mats } = ctx, sit = place === 'seat'
  const g = new THREE.Group(); g.position.set(...pos); g.rotation.y = yaw; g.scale.setScalar(scale); parent.add(g)

  // ---- skeleton and skin
  const bones = TREE.map(([n]) => { const b = new THREE.Bone(); b.name = n; return b }), B = Object.fromEntries(bones.map((b) => [b.name, b]))
  for (const [n, p] of TREE) { B[n].position.copy(place3(n)); if (p) { B[n].position.sub(place3(p)); B[p].add(B[n]) } }
  B.hips.updateMatrixWorld(true)
  const skeleton = new THREE.Skeleton(bones)
  g.add(B.hips)
  for (const part of ['body', 'arms']) for (const { cls, geo } of lib[`${name}_${part}`]) {
    if (!geo.hasAttribute('skinIndex')) weights(geo, part === 'arms')
    const m = new THREE.SkinnedMesh(geo, mats[cls]); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; g.add(m); m.bind(skeleton, new THREE.Matrix4())
  }
  const node = (key, par, shadow) => { const n = new THREE.Group(); for (const { cls, geo } of lib[`${name}_${key}`]) { const m = new THREE.Mesh(geo, mats[cls]); m.castShadow = !!shadow; m.receiveShadow = true; n.add(m); if (cls === 'fur') ctx.addFur(geo, n) } par.add(n); return n }
  const chest0 = place3('chest')
  node('scarf', B.chest, true).position.copy(chest0).negate()
  const head = new THREE.Group(); head.position.set(0.02, 0.04, 0).sub(chest0); B.chest.add(head); node('head', head, true)
  const E = EYE[name], sides = [-1, 1].map((z) => { // z -1 is the left side
    const s = -z, ear = node(z < 0 ? 'earL' : 'earR', head); ear.position.set(EARS[name][0], EARS[name][2], EARS[name][1] * z)
    const eye = new THREE.Group(); eye.position.set(E[0], E[2], E[1] * z); eye.rotation.y = s * E[6]; eye.scale.set(E[3], E[5], E[4]); head.add(eye)
    node('eye', eye); const iris = node('iris', eye), lid = node('lid', eye), low = node('lidb', eye); iris.rotation.order = 'YXZ'
    const brow = node('brow', head); brow.rotation.order = 'YZX'; brow.scale.z = s
    return { s, ear, iris, lid, low, brow }
  })
  const lamp = name === 'beaver' ? node('lantern', B.wristR, true) : null
  if (lamp) lamp.position.set(0, -0.015, 0.10)

  // ---- acting
  const now = rest(sit), vel = Object.fromEntries(Object.keys(now).map((k) => [k, now[k].map(() => 0)])), base = rest(sit)
  const RATE = { hip: 11, hr: 9, sp: 8, L: 10, R: 10, n: 7.5, fL: 12, fR: 12, f: 9 }
  const banned = sit ? SEAT_BAN : place === 'cab' ? CAB_BAN : place === 'porch' ? PORCH_BAN : new Set()
  let bag = [], zone = -1, act = null, begun = 0, until = 0.6 + Math.random() * 1.5, v = { a: 0, b: 0, c: 0 }, lastAct = '', forced = null
  let blink = 0, nextBlink = 1 + Math.random() * 3, gx = 0, gy = 0, tx = 0, ty = 0, nextGaze = 0, eL = 0, eV = 0, spin = 0, sv = 0
  const ph = pos[0] * 2.7 + pos[1]
  const deal = (z) => { bag = [...ANY[name], ...HERE[z], ...HERE[z]].filter((n) => !banned.has(n) && (sit || !SEAT_FIX.has(n))); for (let i = bag.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [bag[i], bag[j]] = [bag[j], bag[i]] } }
  // Some have only one hand to wave with: the engine is in the way, or the lantern is in it
  const hand = (n) => (place === 'cab' ? +RIGHT.has(n) : name === 'beaver' ? +!RIGHT.has(n) : Math.random())
  const start = (n, t, len) => { act = n; lastAct = n; begun = t; until = t + len; v = { a: hand(n), b: Math.random(), c: Math.random() } }
  const q1 = new THREE.Quaternion(), q2 = new THREE.Quaternion(), T = new THREE.Vector3(), X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1)
  const L1 = 0.2605, L2 = 0.22

  function arm(k, s, q) {
    B['shoulder' + k].quaternion.setFromAxisAngle(Z, q[1] * D).multiply(q1.setFromAxisAngle(X, s * (q[0] - 90) * D)).multiply(q1.setFromAxisAngle(Z, q[2] * D))
    B['elbow' + k].quaternion.setFromAxisAngle(Y, -s * q[3] * D); B['wrist' + k].quaternion.setFromAxisAngle(X, s * q[4] * D)
  }
  function leg(k, z, foot) {
    const th = B['thigh' + k], kn = B['knee' + k], an = B['ankle' + k]
    if (sit) { th.rotation.set(0, -z * 0.15, foot[0] * D, 'YXZ'); kn.rotation.z = -foot[1] * D; an.rotation.z = (foot[1] - foot[0]) * D * 0.8; return }
    // the foot stays where it stands, thigh and knee work out how to reach it
    T.set(foot[0], -1.30 + foot[1], 0.125 * z).sub(B.hips.position).applyQuaternion(q2.copy(B.hips.quaternion).invert()).sub(th.position)
    const d = clamp(T.length(), 0.12, L1 + L2 - 0.0005), bend = Math.PI - Math.acos(clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1)), lead = Math.acos(clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1))
    th.quaternion.setFromAxisAngle(X, Math.atan2(-T.z, Math.hypot(T.x, T.y))).multiply(q1.setFromAxisAngle(Z, Math.atan2(T.x, -T.y) + lead)); kn.quaternion.setFromAxisAngle(Z, -bend)
    an.quaternion.copy(B.hips.quaternion).multiply(th.quaternion).multiply(kn.quaternion).invert().multiply(q1.setFromAxisAngle(Z, foot[2] * D))
  }

  return {
    g, name, cheer() { forced = sit ? 'waveBoth' : place === 'cab' ? 'waveHigh' : place === 'porch' ? 'salute' : 'jump' },
    play(n, s = {}) { forced = null; act = n; begun = s.at ?? 0; until = 1e9; v = { a: hand(n), b: 0.5, c: 0.5, ...s } },
    acts: Object.keys(ACTS), get act() { return act },
    update(t, dt, s) {
      const z = clamp(Math.round(s.u), 0, 7)
      if (z !== zone) { zone = z; bag = [] }
      if (forced) { start(forced, t, 2.4); forced = null } else if (t > until) {
        if (act) { act = null; until = t + 0.7 + Math.random() * 1.6 } else { // a breath between two acts
          if (!bag.length) deal(z)
          let n = bag.pop(); if (n === lastAct && bag.length) { bag.unshift(n); n = bag.pop() }
          start(n, t, 2.8 + Math.random() * 2.6)
        }
      }
      const p = structuredCloneLite(base), br = S(t * 1.9 + ph)
      // always alive: breathing, weight moving from leg to leg, a wandering look
      p.sp[0] += br * 1.1; p.L[0] += br * 1.6; p.R[0] += br * 1.6; p.hip[2] += S(t * 0.55 + ph) * 0.014; p.sp[2] -= S(t * 0.55 + ph) * 2; p.n[2] += S(t * 0.42 + ph * 2) * 3; p.n[1] += S(t * 0.31 + ph) * 8 + S(t * 0.83 + ph) * 3
      if (act) ACTS[act](p, t - begun, v)
      p.n[1] = p.n[1] * (1 - s.lookW * 0.6) - s.lookW * s.look.x * 34; p.n[0] += s.lookW * s.look.y * 12
      p.sp[2] += clamp(s.speed * 0.12, -3, 3)
      if (place === 'cab') { p.L[1] = Math.max(p.L[1], 10); p.R[1] = Math.max(p.R[1], 10) }
      // each joint follows its goal like a soft spring without overshoot, hands a little later than shoulders
      const h = Math.min(dt, 0.05)
      for (const k in now) { const a = now[k], b = p[k], w = vel[k]; for (let i = 0; i < a.length; i++) { const r = RATE[k] * (k === 'L' || k === 'R' ? (i === 4 ? 1.5 : i === 3 ? 1.25 : 1) : 1) * 1.6, e = Math.exp(-r * h), d = a[i] - b[i], c = (w[i] + r * d) * h; w[i] = (w[i] - r * c) * e; a[i] = b[i] + (d + c) * e } }

      B.hips.position.set(now.hip[0], J.hips[1] + now.hip[1] + s.bump * 0.02, now.hip[2]); B.hips.rotation.set(now.hr[2] * D, now.hr[1] * D, -now.hr[0] * D)
      B.spine.rotation.set(now.sp[2] * D * 0.5, now.sp[1] * D * 0.5, -now.sp[0] * D * 0.5); B.chest.rotation.copy(B.spine.rotation)
      const puffUp = 1 + br * 0.008; B.chest.scale.set(puffUp, 1, puffUp)
      arm('L', 1, now.L); arm('R', -1, now.R); leg('L', -1, now.fL); leg('R', 1, now.fR)
      head.rotation.set(now.n[2] * D, now.n[1] * D * 0.9, now.n[0] * D, 'YZX')

      // ---- face
      nextBlink -= dt; if (nextBlink < 0) { blink = 1; nextBlink = Math.random() < 0.18 ? 0.3 : 1.8 + Math.random() * 4 }
      blink = Math.max(0, blink - dt * 6); const shut = S(Math.min(1, blink) * Math.PI)
      nextGaze -= dt; if (nextGaze < 0) { nextGaze = 0.7 + Math.random() * 2.2; const home = Math.random() < 0.6; tx = home ? 0 : (Math.random() - 0.5) * 0.6; ty = home ? 0 : (Math.random() - 0.5) * 0.3 }
      gx += ((s.lookW > 0.3 ? -s.look.x * 0.35 : tx) - gx) * Math.min(1, dt * 16); gy += ((s.lookW > 0.3 ? s.look.y * 0.25 : ty) - gy) * Math.min(1, dt * 16)
      const open = now.f[0] * (1 - shut) - 0.28 * shut, cheek = Math.min(1.9, now.f[1] + shut * 1.1)
      const twitch = up(S(t * 0.9 + ph * 3) - 0.95) * 7 * S(t * 38), long = name === 'rabbit'
      eV += ((Math.min(0.8, Math.abs(s.speed) * 0.02) * (long ? 1 : 0.3) - now.n[0] * 0.006 * (long ? 1 : 0.3) - eL) * 60 - eV * 9) * h; eL += eV * h
      for (const e of sides) {
        e.iris.rotation.set(0, gx - e.s * E[6] * 0.62, gy); e.lid.rotation.set(-e.s * 0.24, 0, 1.12 * open); e.low.rotation.z = -(1.12 - cheek * 0.55)
        const b = BROW[name]; e.brow.position.set(b[0] - now.f[2] * 0.004, b[2] + now.f[2] * 0.022 - shut * 0.006, -e.s * b[1]); e.brow.rotation.set(-e.s * (0.30 + now.f[3] * 0.25), e.s * 0.42, 0.35)
        e.ear.rotation.set(-e.s * (long ? 0.06 : 0.16) + twitch * 0.1 * e.s + S(t * 1.3 + ph + e.s) * 0.025 * s.wind, 0, eL * (long && e.s < 0 ? 1.2 : 1))
      }
      if (lamp) { // hangs straight down and swings behind the hand
        sv += (-spin * 46 - sv * 2.6 + vel.R[0] * 0.012 + s.accel * 0.01) * h; spin += sv * h
        g.updateWorldMatrix(true, false); B.wristR.updateWorldMatrix(true, false)
        B.wristR.getWorldQuaternion(q1).invert(); g.getWorldQuaternion(q2); lamp.quaternion.copy(q1).multiply(q2).multiply(q1.setFromAxisAngle(X, clamp(spin, -0.8, 0.8)))
      }
    },
  }
}
function structuredCloneLite(o) { const r = {}; for (const k in o) r[k] = o[k].slice(); return r }
