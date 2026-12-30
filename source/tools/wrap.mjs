// Shrinks the packed models for the web: removes triangles nobody can see, reorders
// them for the graphics card, compresses every stream (meshopt, then deflate) and
// stores the result as base64 text, because hosts often refuse unknown binary types.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { deflateRawSync } from 'node:zlib'
import { MeshoptEncoder as E, MeshoptSimplifier as S } from 'meshoptimizer'
await E.ready; await S.ready
const at = (p) => new URL(p, import.meta.url)
mkdirSync(at('../../visual/models-3d/'), { recursive: true })
const sizes = {}
for (const file of ['train', 'crew', 'built', 'nature']) {
  const b = readFileSync(at(`../models/${file}.bin`)), buf = b.buffer.slice(b.byteOffset, b.byteOffset + b.length)
  const hl = new DataView(buf).getUint32(4, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, hl))), o = 8 + hl
  const blobs = []; let off = 0, before = 0, after = 0
  const push = (u8) => { const p = [off, u8.length]; blobs.push(u8); off += u8.length; return p }
  for (const name in head) for (const d of head[name]) {
    const n = d.n, take = (k, bytes) => (d[k] === undefined ? null : new Uint8Array(buf.slice(o + d[k], o + d[k] + n * bytes)))
    let ix = d.w === 2 ? Uint32Array.from(new Uint16Array(buf, o + d.ix, d.i)) : new Uint32Array(buf.slice(o + d.ix, o + d.ix + d.i * 4))
    const streams = { p: [take('p', 8), 8], nn: [take('nn', 4), 4], c: [take('c', 4), 4], m: [take('m', 4), 4], uv: [take('uv', 4), 4] }
    before += ix.length / 3
    // faces and hands keep every triangle
    if (d.cls !== 'card' && d.cls !== 'leaf' && !(file === 'crew' && /head|lid/.test(name)) && ix.length > 900) {
      const P16 = new Uint16Array(streams.p[0].buffer), pos = new Float32Array(n * 3), at_ = new Float32Array(n * 6), N = new Int8Array(streams.nn[0].buffer), C = streams.c[0]
      for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { pos[i * 3 + k] = d.lo[k] + (P16[i * 4 + k] / 65535) * d.sz[k]; at_[i * 6 + k] = N[i * 4 + k] / 127; at_[i * 6 + 3 + k] = C[i * 4 + k] / 255 }
      const size = Math.max(...d.sz), err = (file === 'crew' ? 0.003 : file === 'train' ? 0.006 : d.cls === 'rock' ? 0.03 : 0.012) / size
      ix = S.simplifyWithAttributes(ix, pos, 3, at_, 6, [0.25, 0.25, 0.25, 0.6, 0.6, 0.6], null, Math.floor(ix.length / 3 * 0.3) * 3, err)[0]
    }
    after += ix.length / 3
    const [remap, unique] = E.reorderMesh(ix, true, true)
    d.n = unique; d.i = ix.length; d.w = unique < 65536 ? 2 : 4
    for (const k in streams) {
      const [src, st] = streams[k]; if (!src) continue
      const out = new Uint8Array(unique * st)
      for (let i = 0; i < n; i++) if (remap[i] !== 0xffffffff) out.set(src.subarray(i * st, i * st + st), remap[i] * st)
      d[k] = push(E.encodeVertexBuffer(out, unique, st))
    }
    const src = d.w === 2 ? Uint16Array.from(ix) : ix
    d.ix = push(E.encodeIndexBuffer(new Uint8Array(src.buffer, src.byteOffset, src.byteLength), ix.length, d.w))
  }
  const h = Buffer.from(JSON.stringify(head)), len = Buffer.alloc(4); len.writeUInt32LE(h.length)
  const z = deflateRawSync(Buffer.concat([len, h, ...blobs]), { level: 9 })
  const text = JSON.stringify({ data: z.toString('base64') })
  writeFileSync(at(`../../visual/models-3d/${file}.json`), text); sizes[file] = text.length
  console.log(file, (b.length / 1e6).toFixed(2), '->', (text.length / 1e6).toFixed(2), 'MB', Math.round(before), '->', Math.round(after), 'triangles')
}
writeFileSync(at('../src/three/sizes.json'), JSON.stringify(sizes))
