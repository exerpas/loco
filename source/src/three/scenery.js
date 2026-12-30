import * as THREE from 'three'
import { SEG, trackZ, trackAngle, groundY, rng } from './palette.js'
import { STATION } from './layout.js'

export function createScenery(scene, ctx) {
  const { lib, mats } = ctx
  const near = [] // every group with the distance past which it is skipped
  const meshes = []
  const rotors = [[15.5, -12.2], [5 * SEG + 20, -11.7]].map(([x, d]) => {
    const g = new THREE.Group(), z = trackZ(x) + d
    for (const { cls, geo } of lib.windRotor) { const m = new THREE.Mesh(geo, mats[cls]); m.castShadow = true; g.add(m) }
    g.position.set(x, groundY(x, z - 0.8) + 7.75, z); scene.add(g)
    return g
  })
  return {
    // Takes one planned group from the worker: a model and where its copies stand
    place({ name, m, cast, receive, near: small }) {
      for (const { cls, geo } of lib[name] || []) {
        const im = new THREE.InstancedMesh(geo, cls === 'solid' && /cactus|deadtree|lamp|agave/.test(name) ? mats.springy : mats[cls], 0)
        im.instanceMatrix = new THREE.InstancedBufferAttribute(m, 16); im.count = m.length / 16
        im.castShadow = cast && cls !== 'glass'; im.receiveShadow = receive
        im.computeBoundingSphere(); im.matrixAutoUpdate = false; im.name = name
        scene.add(im); meshes.push(im)
        near.push([im, im.boundingSphere.center.x, small ? 62 : /^(cliff|spire|range)/.test(name) ? 215 : 125])
      }
    },
    wire(pts) {
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pts, 3))
      scene.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: '#3a2c44', transparent: true, opacity: 0.55 })))
    },
    update(t, x) {
      rotors.forEach((r, i) => { r.rotation.z = -t * (0.8 + i * 0.25) })
      for (const [im, cx, reach] of near) im.visible = Math.abs(cx - x + 4) < reach
    },
  }
}

export function createStations(scene, names) {
  names.forEach((name, i) => {
    const cv = document.createElement('canvas')
    cv.width = 1024; cv.height = 268
    const c = cv.getContext('2d')
    const draw = () => {
      const g = c.createLinearGradient(0, 0, 0, 268); g.addColorStop(0, '#ffcf52'); g.addColorStop(1, '#f0a01f')
      c.fillStyle = g; c.fillRect(0, 0, 1024, 268)
      const r = rng(i + 5)
      for (let k = 0; k < 900; k++) { c.fillStyle = `rgba(${r() > 0.5 ? '120,50,10' : '255,240,190'},${r() * 0.08})`; c.fillRect(r() * 1024, r() * 268, 20 + r() * 120, 1 + r() * 2) }
      c.strokeStyle = '#8f1f27'; c.lineWidth = 13; c.beginPath(); c.roundRect(20, 20, 984, 228, 26); c.stroke()
      c.lineWidth = 4; c.beginPath(); c.roundRect(38, 38, 948, 192, 16); c.stroke()
      c.textAlign = 'center'; c.textBaseline = 'middle'
      let size = 136
      do { c.font = `700 ${size}px Gorditas, Georgia, serif`; size -= 4 } while (c.measureText(name).width > 860)
      c.fillStyle = 'rgba(255,240,200,.7)'; c.fillText(name, 512, 145); c.fillStyle = '#42142e'; c.fillText(name, 512, 140)
    }
    draw()
    const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8
    document.fonts?.load('700 100px Gorditas').then(() => { draw(); tex.needsUpdate = true }).catch(() => {})
    const m = new THREE.Mesh(new THREE.PlaneGeometry(6.0, 1.57), new THREE.MeshStandardMaterial({ map: tex, roughness: 0.62, envMapIntensity: 0.6 }))
    const x = STATION[i], a = trackAngle(x)
    m.position.set(x - Math.sin(a) * 0.18, 3.73, trackZ(x) - 4.1 - 0.3 + 0.125 * Math.cos(a)); m.rotation.y = a; m.receiveShadow = true
    scene.add(m)
  })
}
