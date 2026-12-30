// Everything heavy happens here, away from the page: unpacking the models,
// shaping the terrain and planning the scenery. Results come back as raw arrays.
import { inflateSync } from 'three/examples/jsm/libs/fflate.module.js'
import { MeshoptDecoder as decoder } from './vendor/meshopt.js'
import { X0, X1, createLayout } from './layout.js'
import { BIOMES, groundY, zoneAt, trackZ, trackAngle, smoothstep, pond, gorge } from './palette.js'

const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
const hex = (h) => [1, 3, 5].map((i) => lin(parseInt(h.slice(i, i + 2), 16) / 255))

function unpack(b64) {
  const raw = atob(b64), z = new Uint8Array(raw.length)
  for (let i = 0; i < raw.length; i++) z[i] = raw.charCodeAt(i)
  const all = inflateSync(z), hl = new DataView(all.buffer, all.byteOffset).getUint32(0, true)
  const head = JSON.parse(new TextDecoder().decode(all.subarray(4, 4 + hl))), body = all.subarray(4 + hl)
  const out = {}, moved = []
  for (const name in head) out[name] = head[name].map((d) => {
    const n = d.n
    const stream = (k, size) => { const [o, l] = d[k], t = new Uint8Array(n * size); decoder.decodeVertexBuffer(t, n, size, body.slice(o, o + l)); return t }
    const p = new Uint16Array(stream('p', 8).buffer), c = stream('c', 4)
    const pos = new Float32Array(n * 3), col = new Uint16Array(n * 4)
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { pos[i * 3 + k] = d.lo[k] + (p[i * 4 + k] / 65535) * d.sz[k]; const v = c[i * 4 + k] / 255; col[i * 4 + k] = v * v * 65535 }
    for (let i = 0; i < n; i++) col[i * 4 + 3] = c[i * 4 + 3] * 257
    const ib = new Uint8Array(d.i * d.w); decoder.decodeIndexBuffer(ib, d.i, d.w, body.slice(d.ix[0], d.ix[0] + d.ix[1]))
    const r = { cls: d.cls, pos, col, nrm: new Int8Array(stream('nn', 4).buffer), ix: d.w === 2 ? new Uint16Array(ib.buffer) : new Uint32Array(ib.buffer) }
    if (d.m) r.mat = stream('m', 4)
    if (d.uv) { const q = new Int16Array(stream('uv', 4).buffer); r.uv = new Float32Array(n * 2); for (let i = 0; i < n * 2; i++) r.uv[i] = q[i] / 2048 }
    for (const k of ['pos', 'col', 'nrm', 'ix', 'mat', 'uv']) if (r[k]) moved.push(r[k].buffer)
    return r
  })
  return [out, moved]
}

const ROWS = [-76, -68, -61, -55, -49, -44, -39.5, -35.5, -32, -29, -26.4, -24, -22, -20, -18.3, -16.8, -15.4, -14.1, -12.9, -11.8, -10.8, -9.8, -8.9, -8, -7.2, -6.4, -5.7, -5, -4.4, -3.8, -3.2, -2.7, -2.2, -1.7, -1, 0, 1, 1.7, 2.2, 2.7, 3.2, 3.8, 4.4, 5, 5.7, 6.4, 7.2, 8, 8.9, 9.8, 10.8, 11.8, 12.9, 14.1, 15.4, 17, 19, 21.5, 24.5, 28]
const KIND = [[1, 0, 0, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1], [1, 0, 0, 0], [0.8, 0, 0, 0], [0.4, 0, 0, 0.35]]
function terrain(cx, step, CHUNK) {
  const pal = BIOMES.map((b) => [hex(b.ground), hex(b.ground2), hex(b.rock)]), ice = hex('#4a9ad8'), mud = hex('#3a4a34')
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t)
  const nx = Math.round(CHUNK / step), nz = ROWS.length, n = (nx + 1) * nz
  const pos = new Float32Array(n * 3), nrm = new Float32Array(n * 3), col = new Float32Array(n * 3), kind = new Float32Array(n * 4), side = new Float32Array(n), ix = new Uint16Array(nx * (nz - 1) * 6)
  let v = 0
  for (let i = 0; i <= nx; i++) {
    const x = cx + i * step, tz = trackZ(x)
    for (const dz of ROWS) {
      const z = tz + dz, y = groundY(x, z), e = 0.4, dx = groundY(x + e, z) - groundY(x - e, z), dy = groundY(x, z + e) - groundY(x, z - e)
      const [k, f] = zoneAt(x, z), A = pal[k], B = pal[k + 1], g = gorge(x, z), p = pond(x, z)
      const m = smoothstep(0.3, 0.7, Math.sin(x * 0.21 + Math.sin(z * 0.3) * 2) * 0.25 + Math.sin(z * 0.17 + x * 0.05) * 0.25 + 0.5) * 0.6
      let c = mix(mix(A[0], A[1], m), mix(B[0], B[1], m), f)
      c = mix(c, mix(A[2], B[2], f), Math.max(smoothstep(0.75, 1.5, Math.hypot(dx, dy) / (2 * e)), smoothstep(0.5, 0.95, g) * (y < -3 ? 1 : 0)))
      c = mix(c, k === 3 ? ice : mud, smoothstep(0.35, 0.95, p) * 0.75)
      const l = Math.hypot(dx, 2 * e, dy)
      pos.set([x, y, z], v * 3); nrm.set([-dx / l, (2 * e) / l, -dy / l], v * 3); col.set(c, v * 3)
      kind.set(KIND[k].map((a, j) => (a + (KIND[k + 1][j] - a) * f) * (1 - p)), v * 4); side[v] = Math.abs(dz) + g * 9
      v++
    }
  }
  let q = 0
  for (let i = 0; i < nx; i++) for (let j = 0; j < nz - 1; j++) { const a = i * nz + j; ix.set([a, a + 1, a + nz, a + 1, a + nz + 1, a + nz], q); q += 6 }
  return { pos, nrm, col, kind, side, ix }
}

const PROFILE = [[-0.12, 0], [-0.12, 0.03], [-0.035, 0.055], [-0.03, 0.115], [-0.065, 0.13], [-0.065, 0.165], [-0.045, 0.18], [0.045, 0.18], [0.065, 0.165], [0.065, 0.13], [0.03, 0.115], [0.035, 0.055], [0.12, 0.03], [0.12, 0]]
function rail(c0, len) {
  const n = PROFILE.length, rows = len + 1, pos = new Float32Array(rows * n * 6), col = new Float32Array(rows * n * 6), nrm = new Float32Array(rows * n * 6), ix = []
  const a0 = hex('#5d5a92'), a1 = hex('#d6d9f2')
  let v = 0
  for (const s of [-0.86, 0.86]) { const base = v; for (let i = 0; i <= len; i++) {
    const x = c0 + i, a = trackAngle(x), z = trackZ(x), nx = Math.sin(a), nz = Math.cos(a)
    PROFILE.forEach(([w, h], j) => {
      const p = PROFILE[Math.max(0, j - 1)], q = PROFILE[Math.min(n - 1, j + 1)], tw = q[0] - p[0], th = q[1] - p[1], l = Math.hypot(tw, th) || 1, nw = -th / l, nh = tw / l
      pos.set([x + nx * (s + w), 0.2 + h, z + nz * (s + w)], v * 3); nrm.set([nx * nw, nh, nz * nw], v * 3); col.set(h > 0.16 ? a1 : a0, v * 3); v++
    })
    if (i < len) for (let j = 0; j < n - 1; j++) { const b = base + i * n + j; ix.push(b, b + 1, b + n, b + 1, b + n + 1, b + n) }
  } }
  return { pos, nrm, col, ix: new Uint16Array(ix) }
}

self.onmessage = async ({ data: { urls, low } }) => {
  try {
    let got = 0
    const read = async (n) => {
      const res = await fetch(urls[n])
      if (!res.ok) throw new Error(`${n}: ${res.status}`)
      const rd = res.body.getReader(), parts = []
      for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; self.postMessage({ type: 'bytes', got }) }
      const [lib, moved] = unpack(JSON.parse(await new Blob(parts).text()).data)
      self.postMessage({ type: 'models', lib }, moved)
    }
    const models = Promise.all(Object.keys(urls).map(read))
    const layout = createLayout(low)
    self.postMessage({ type: 'layout', ...layout }, [...layout.items.map((i) => i.m.buffer), layout.wire.buffer])
    const CHUNK = 44, step = low ? 2 : 1.1
    for (let x = X0; x < X1; x += CHUNK) { const g = terrain(x, CHUNK / Math.round(CHUNK / step), CHUNK); self.postMessage({ type: 'ground', g }, Object.values(g).map((a) => a.buffer)) }
    for (let x = X0 + 4; x < X1 - 4; x += 46) { const g = rail(x, 46); self.postMessage({ type: 'rail', g }, Object.values(g).map((a) => a.buffer)) }
    await models
    self.postMessage({ type: 'done' })
  } catch (e) { self.postMessage({ type: 'error', message: String(e) }) }
}
