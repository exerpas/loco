// Small things that never stop moving: tumbleweeds, butterflies, station flags, chimney smoke
import * as THREE from 'three'
import { SEG, trackZ, trackAngle, groundY, rng } from './palette.js'
import { STATION } from './layout.js'
import { patch } from './materials.js'

const DRY = [[-50, SEG * 1.55], [SEG * 4.95, SEG * 7.6]] // stretches of desert

function weedGeometry() {
  const r = rng(4), pos = [], nrm = [], col = [], ix = [], a = new THREE.Vector3(), b = new THREE.Vector3(), n = new THREE.Vector3(), q = new THREE.Quaternion(), c = new THREE.Color(), up = new THREE.Vector3(0, 1, 0)
  for (let k = 0; k < 26; k++) { // bent twigs wrapped around a ball
    q.setFromEuler(new THREE.Euler(r() * 6.28, r() * 6.28, r() * 6.28)); c.set(['#8a5a2c', '#b07a3c', '#6e4524'][k % 3])
    const R = 0.34 + r() * 0.16, span = 2.2 + r() * 2.6, w = 0.016 + r() * 0.012, base = pos.length / 3
    for (let i = 0; i <= 9; i++) {
      const t = (i / 9) * span; a.set(Math.cos(t) * R, Math.sin(t * 2.3 + k) * 0.10, Math.sin(t) * R).applyQuaternion(q); n.copy(a).normalize(); b.crossVectors(n, up).normalize().multiplyScalar(w * (1.2 - i / 9))
      for (const s of [-1, 1]) { pos.push(a.x + b.x * s, a.y + b.y * s, a.z + b.z * s); nrm.push(n.x, n.y, n.z); col.push(c.r, c.g, c.b) }
      if (i < 9) { const o = base + i * 2; ix.push(o, o + 1, o + 2, o + 1, o + 3, o + 2) }
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(ix)
  return g
}

export function createLife(scene) {
  const r = rng(12), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), P = new THREE.Vector3(), V = new THREE.Vector3(), E = new THREE.Euler()

  const weeds = new THREE.InstancedMesh(weedGeometry(), new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.95 }), 10)
  weeds.castShadow = true; weeds.frustumCulled = false; scene.add(weeds)
  const roll = Array.from({ length: 10 }, (_, i) => ({ o: r() * 90, v: 2.4 + r() * 2.6, d: i % 3 ? -(4.6 + r() * 7) : 3.6 + r() * 2.2, s: 0.65 + r() * 0.6, h: 0.25 + r() * 0.6 }))

  // butterflies: two wings folded along the middle, flapped by the shader
  const wing = new THREE.BufferGeometry()
  wing.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, -0.10, 0.17, 0, -0.17, 0.12, 0, 0.12, 0, 0, 0.08, -0.17, 0, -0.17, -0.12, 0, 0.12], 3)); wing.setIndex([0, 1, 2, 0, 2, 3, 0, 5, 4, 0, 3, 5]); wing.computeVertexNormals()
  const flies = new THREE.InstancedMesh(wing, patch(new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 0.7 }), { key: 'fly', vert: 'float fl = sin(uTime * 17. + instanceMatrix[3][0] * 2.) * .9 + .35; transformed.y += abs(position.x) * fl; transformed.x *= cos(fl * .8);' }), 16)
  flies.frustumCulled = false; scene.add(flies)
  const swarm = Array.from({ length: 16 }, (_, i) => { const f = i > 11; const x = f ? 10 + r() * 40 : 2 * SEG - 4 + r() * 56; flies.setColorAt(i, new THREE.Color(['#ffc129', '#ff7a3c', '#7fd0ff', '#fff3da', '#ff8fb0'][i % 5])); return { x, d: (r() > 0.4 ? 1 : -1) * (3.6 + r() * 3.5), o: r() * 40, s: 0.9 + r() * 0.6 } })

  // a flag on every station roof
  const cloth = new THREE.PlaneGeometry(1.5, 0.8, 14, 4).translate(0.75, 0, 0), cl = new Float32Array(cloth.attributes.position.count * 3)
  for (let i = 0; i < cl.length / 3; i++) { const c = new THREE.Color(cloth.attributes.position.getX(i) < 0.95 ? '#0f9c98' : '#ffc94a'); cl.set([c.r, c.g, c.b], i * 3) }
  cloth.setAttribute('color', new THREE.BufferAttribute(cl, 3))
  const flags = new THREE.InstancedMesh(cloth, patch(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.85 }), { key: 'flag', vert: 'float fw = position.x * .9; transformed.z += sin(uTime * 6.5 - position.x * 5. + instanceMatrix[3][0]) * .16 * fw * (.5 + .5 * uWind); transformed.y += sin(uTime * 4.1 - position.x * 3.) * .07 * fw - fw * .06;' }), STATION.length)
  const pole = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.045, 2.1, 8), new THREE.MeshStandardMaterial({ color: '#e0a02c', metalness: 0.7, roughness: 0.35 }), STATION.length)
  STATION.forEach((x, i) => { const z = trackZ(x) - 4.1, a = trackAngle(x), px = x + 2.7; M.makeTranslation(px, 6.35, z - 0.35); pole.setMatrixAt(i, M); M.compose(P.set(px, 6.95, z - 0.35), Q.setFromEuler(E.set(0, a + Math.PI, 0)), V.set(1, 1, 1)); flags.setMatrixAt(i, M) })
  flags.frustumCulled = pole.frustumCulled = false; pole.castShadow = true; scene.add(flags, pole)

  const vents = [[SEG * 3 + 27.2, 5.0, -11.4], [SEG + 18, 6.4, -12], [SEG * 6 + 28.4, 6.8, -12.4], [SEG * 7 + 23.5, 6.4, -12]]
  let puff = 0
  return {
    update(t, dt, x, wind, puffs) {
      const inDry = DRY.some(([a, b]) => x > a - 20 && x < b)
      weeds.visible = inDry
      if (inDry) roll.forEach((w, i) => {
        const px = x + 26 - ((w.o + t * w.v * (0.75 + wind * 0.3)) % 78), z = trackZ(px) + w.d + Math.sin(t * 0.4 + w.o) * 0.6
        const ok = DRY.some(([a, b]) => px > a && px < b), hop = Math.abs(Math.sin(t * w.v * 0.75 + w.o)) * w.h
        M.compose(P.set(px, groundY(px, z) + 0.42 * w.s + hop, z), Q.setFromEuler(E.set(0.3 * Math.sin(w.o), w.o, (t * w.v) / 0.5)), V.setScalar(ok ? w.s : 0)); weeds.setMatrixAt(i, M)
      })
      weeds.instanceMatrix.needsUpdate = inDry
      const near = x < 60 || Math.abs(x - SEG * 2.4) < 75
      flies.visible = near
      if (near) { swarm.forEach((f, i) => { const a = t * 0.5 + f.o, px = f.x + Math.sin(a) * 1.7 + Math.sin(a * 2.7) * 0.5, z = trackZ(f.x) + f.d + Math.cos(a * 1.3) * 1.2; M.compose(P.set(px, 1.0 + Math.sin(a * 3.1) * 0.35 + Math.sin(t * 5 + f.o) * 0.09, z), Q.setFromEuler(E.set(0.35, -a * 1.1, 0)), V.setScalar(f.s)); flies.setMatrixAt(i, M) }); flies.instanceMatrix.needsUpdate = true }
      puff += dt
      if (puff > 0.55) { puff = 0; for (const [vx, y, d] of vents) if (Math.abs(vx - x + 6) < 45) puffs.emit(P.set(vx, y, trackZ(vx) + d), V.set(0, 0.9, 0), { time: 4.5, size: 0.42, grow: 2.6, lift: 0.16, drag: 0.35, alpha: 0.8, color: '#efe6ee' }) }
    },
  }
}
