import * as THREE from 'three'
import { shared } from './materials.js'
import { rng } from './palette.js'

export function createSky(scene) {
  const u = { top: { value: new THREE.Color() }, low: { value: new THREE.Color() }, sunC: { value: new THREE.Color() }, sunD: { value: new THREE.Vector3(0.3, 0.3, -1).normalize() }, night: { value: 0 }, uTime: shared.uTime }
  const mat = new THREE.ShaderMaterial({
    uniforms: u, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
    fragmentShader: `uniform vec3 top, low, sunC, sunD; uniform float night, uTime; varying vec3 d;
      float h31(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
      void main(){ vec3 n = normalize(d); float h = max(0., n.y);
        vec3 c = mix(low, top, pow(smoothstep(-.02, .55, h), .72));
        float s = max(0., dot(n, sunD)); c += sunC * (pow(s, 6.) * .13 + pow(s, 48.) * .22) * (1. - night * .6);
        c = mix(c, sunC * 1.5 + .25, smoothstep(.9986, .9992, s));
        vec3 g = n * 90.; vec3 id = floor(g); float r = h31(id); float st = smoothstep(.42, .0, length(fract(g) - .5)) * step(.986, r);
        c += st * night * smoothstep(.06, .4, h) * (.6 + .4 * sin(uTime * 2. + r * 400.)) * 1.3;
        gl_FragColor = vec4(c, 1.); }`,
  })
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(300, 32, 20), mat)
  mesh.renderOrder = -20; mesh.frustumCulled = false
  scene.add(mesh)
  return { mesh, u }
}

// Clouds are volumetric renders from Blender Cycles, placed on slow layers
export function createClouds(scene, tex) {
  const rand = rng(33)
  const mats = tex.map((t) => new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, fog: false }))
  const geo = new THREE.PlaneGeometry(9, 5)
  const items = Array.from({ length: 15 }, (_, i) => {
    const depth = i % 3
    const m = new THREE.Mesh(geo, mats[(i * 7) % 4])
    const s = (5.2 - depth * 0.6) * (0.75 + rand() * 0.7)
    m.scale.set(rand() > 0.5 ? s : -s, s, 1); m.renderOrder = -10 + depth * -1
    m.material.side = THREE.DoubleSide
    scene.add(m)
    return { m, depth, x: (i / 15) * 330 + rand() * 14, y: 27 + rand() * 30 + depth * 6, z: -140 - depth * 26, v: 0.5 + rand() * 0.5 }
  })
  const W = 340
  return {
    mats,
    update(t, cx) {
      for (const c of items) {
        const p = 0.10 - c.depth * 0.03 // how much the layer slides against the camera
        const rel = (((c.x + t * c.v * 0.7 - cx * p) % W) + W) % W - W / 2
        c.m.position.set(cx + rel, c.y + Math.sin(t * 0.12 + c.x) * 0.6, c.z)
      }
    },
  }
}

// Lit billboard puffs for smoke, steam and dust. Normals and coverage come from
// a small atlas, so each puff shades like a rounded, solid cloud.
export function createPuffs(scene, atlas, max) {
  const geo = new THREE.InstancedBufferGeometry()
  const q = new THREE.PlaneGeometry(1, 1)
  geo.index = q.index; geo.setAttribute('position', q.attributes.position); geo.setAttribute('uv', q.attributes.uv)
  const A = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4).setUsage(THREE.DynamicDrawUsage) // xyz, size
  const B = new THREE.InstancedBufferAttribute(new Float32Array(max * 4), 4).setUsage(THREE.DynamicDrawUsage) // rotation, frame, alpha, heat
  const C = new THREE.InstancedBufferAttribute(new Float32Array(max * 3), 3).setUsage(THREE.DynamicDrawUsage) // tint
  geo.setAttribute('a', A); geo.setAttribute('b', B); geo.setAttribute('tint', C)
  const u = { map: { value: atlas }, sunV: shared.uSunV, sunC: { value: new THREE.Color() }, skyC: { value: new THREE.Color() }, bounce: { value: new THREE.Color() }, fogC: { value: new THREE.Color() } }
  const mat = new THREE.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false,
    vertexShader: `attribute vec4 a, b; attribute vec3 tint; varying vec2 vUv; varying vec4 vB; varying vec3 vT; varying float vZ; varying vec2 vR;
      void main(){ vUv = uv; vB = b; vT = tint; float c = cos(b.x), s = sin(b.x); vR = vec2(c, s);
        vec4 m = viewMatrix * vec4(a.xyz, 1.); m.xy += mat2(c, s, -s, c) * position.xy * a.w; m.z += a.w * .15; vZ = -m.z; gl_Position = projectionMatrix * m; }`,
    fragmentShader: `uniform sampler2D map; uniform vec3 sunV, sunC, skyC, bounce, fogC; varying vec2 vUv; varying vec4 vB; varying vec3 vT; varying float vZ; varying vec2 vR;
      void main(){ float fr = floor(vB.y + .5); vec2 f = vec2(mod(fr, 2.), floor(fr * .5 + .01)); vec2 uv = (clamp(vUv, .01, .99) + f) * vec2(.25, .5);
        float cov = texture2D(map, uv + vec2(.5, 0.)).r; vec3 n = texture2D(map, uv).xyz * 2. - 1.; n.y = -n.y; n.xy = mat2(vR.x, vR.y, -vR.y, vR.x) * n.xy; n = normalize(n);
        float al = smoothstep(1. - vB.z, 1. - vB.z * .45, cov) * min(1., vB.z * 1.6); if (!(al >= .01)) discard;
        float d = dot(n, sunV); float l = smoothstep(-.75, 1., d); l = l * l * (3. - 2. * l) * .5 + l * .5;
        vec3 c = vT * (mix(bounce, skyC, n.y * .5 + .5) * .72 + sunC * l * .34);
        c += pow(1. - max(0., n.z), 3.) * skyC * .10 * vT; c = mix(c, vec3(1.9, .62, .12), vB.w * (.55 - n.y * .4));
        c = mix(c, fogC, smoothstep(50., 200., vZ)); gl_FragColor = vec4(c, al); }`,
  })
  const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.renderOrder = 5
  scene.add(mesh)
  const pool = Array.from({ length: max }, () => ({ life: 0, p: new THREE.Vector3(), v: new THREE.Vector3(), c: new THREE.Color(), dist: 0 }))
  let next = 0
  const emit = (p, v, o) => {
    const k = pool[next = (next + 1) % max]
    k.life = 1; k.p.copy(p); k.v.copy(v)
    k.rate = 1 / (o.time ?? 2); k.s0 = o.size ?? 0.5; k.grow = o.grow ?? 2; k.alpha = o.alpha ?? 1; k.lift = o.lift ?? 0.6; k.drag = o.drag ?? 0.8; k.heat = o.heat ?? 0
    k.c.set(o.color ?? '#ffffff'); k.rot = Math.random() * 6.28; k.spin = (Math.random() - 0.5) * 0.9; k.frame = Math.floor(Math.random() * 4); k.seed = Math.random() * 9
  }
  return {
    u, emit,
    clear() { for (const k of pool) k.life = 0 },
    update(dt, t, cam, wind) {
      const live = []
      for (const k of pool) {
        if (k.life <= 0) continue
        k.life -= dt * k.rate
        if (k.life <= 0) continue
        const age = 1 - k.life
        if (k.life < 0.015) continue
        k.v.multiplyScalar(Math.max(0, 1 - k.drag * dt)); k.v.y += k.lift * dt
        k.p.addScaledVector(k.v, dt)
        k.p.x -= wind * dt * (0.5 + age); k.p.x += Math.sin(t * 2.3 + k.seed + k.p.y) * dt * 0.25; k.p.z += Math.cos(t * 1.9 + k.seed * 2) * dt * 0.2
        k.rot += k.spin * dt; k.dist = k.p.distanceToSquared(cam)
        live.push(k)
      }
      live.sort((a, b) => b.dist - a.dist)
      live.forEach((k, i) => {
        const age = 1 - k.life, ease = 1 - (1 - age) ** 2.2
        A.setXYZW(i, k.p.x, k.p.y, k.p.z, k.s0 * (1 + k.grow * ease))
        B.setXYZW(i, k.rot, k.frame, k.alpha * Math.min(1, age * 14) * Math.min(1, k.life * 2.2), k.heat * Math.max(0, 1 - age * 9))
        C.setXYZ(i, k.c.r, k.c.g, k.c.b)
      })
      geo.instanceCount = live.length
      A.needsUpdate = B.needsUpdate = C.needsUpdate = true
    },
  }
}

// Dust, fireflies, snow or gold flecks drifting through the air
export function createMotes(scene, n) {
  const seed = new Float32Array(n * 4), pos = new Float32Array(n * 3)
  for (let i = 0; i < n * 4; i++) seed[i] = Math.random()
  const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('seed', new THREE.BufferAttribute(seed, 4))
  const u = { uTime: shared.uTime, cx: { value: 0 }, snow: { value: 0 }, night: shared.uNight, color: { value: new THREE.Color() }, px: { value: 1 } }
  const mat = new THREE.ShaderMaterial({
    uniforms: u, transparent: true, depthWrite: false,
    vertexShader: `attribute vec4 seed; uniform float uTime, cx, snow, night, px; varying float a;
      void main(){ float W = 64.; float x = cx - W * .5 + mod(seed.x * W - uTime * (.6 + seed.w * 1.3) * (1. + snow) + sin(uTime * .6 + seed.w * 30.) * .8 - cx, W);
        float fall = mod(seed.y * 18. - uTime * (.9 + seed.w * 1.6), 18.); float fly = seed.y * seed.y * 9. + .3 + sin(uTime * .8 + seed.x * 20.) * .5;
        vec3 p = vec3(x, mix(fly, fall, snow), -24. + seed.z * 38.); vec4 m = viewMatrix * vec4(p, 1.);
        a = mix(.30, .95, max(snow, night)) * mix(1., .35 + .65 * abs(sin(uTime * (1. + seed.w * 2.) + seed.x * 40.)), 1. - snow) * smoothstep(1.5, 4., -m.z);
        gl_PointSize = px * mix(.06, .16, max(snow * (.5 + seed.w * .8), night * .5)) * (0.6 + seed.w) / -m.z; gl_Position = projectionMatrix * m; }`,
    fragmentShader: 'uniform vec3 color; uniform float night; varying float a; void main(){ float d = length(gl_PointCoord - .5) * 2.; float k = smoothstep(1., .25, d); gl_FragColor = vec4(color * (1. + night * 1.6), k * a); }',
  })
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; pts.renderOrder = 6
  scene.add(pts)
  return { u }
}
