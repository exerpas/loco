import * as THREE from 'three'
import { GORGES } from './palette.js'
import { BUMP, patch } from './materials.js'

export const geometry = (g) => {
  const b = new THREE.BufferGeometry(), A = THREE.BufferAttribute
  b.setAttribute('position', new A(g.pos, 3))
  b.setAttribute('normal', g.nrm instanceof Int8Array ? new A(g.nrm, 4, true) : new A(g.nrm, 3))
  b.setAttribute('color', g.col instanceof Uint16Array ? new A(g.col, 4, true) : new A(g.col, 3))
  if (g.uv) b.setAttribute('uv', new A(g.uv, 2))
  if (g.mat) b.setAttribute('aMat', new A(g.mat, 4, true))
  if (g.kind) b.setAttribute('aKind', new A(g.kind, 4))
  if (g.side) b.setAttribute('aSide', new A(g.side, 1))
  b.setIndex(new A(g.ix, 1))
  return b
}

export function createTerrain(scene) {
  const mat = patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, envMapIntensity: 0.7 }), {
    key: 'ground',
    vertPars: 'attribute vec4 aKind; varying vec4 vKind; attribute float aSide; varying float vSide;',
    vert: 'vKind = aKind; vSide = aSide;',
    fragPars: `${BUMP} varying vec4 vKind; varying float vSide; float hG; float roughG;`,
    // aKind: x sand, y grass, z snow, w stone. aSide: distance from the track.
    frag: `
      vec2 q = vW.xz; mat2 R = mat2(.8, -.6, .6, .8);
      float big = texture2D(uNoise, q * .013).r, mid = texture2D(uNoise, R * q * .057).r, fine = texture2D(uNoise, q * .31).r, tiny = texture2D(uNoise, R * q * 1.7).r;
      float steep = 1. - smoothstep(.55, .85, vWN.y);
      vec3 col = diffuseColor.rgb;
      col *= .80 + big * .26 + mid * .20;
      col = mix(col, col * vec3(1.10, 1.02, .90), smoothstep(.5, .75, mid));
      vec3 gr = texture2D(uRock, q * .21).xyz; hG = mid * .10 + fine * .035 + gr.z * .045 * (1. - vKind.z); col *= .90 + gr.z * .20 * (1. - vKind.z);
      // wind ripples on sand
      float w = q.x * 1.5 + q.y * 3.4 + mid * 9. + big * 14.;
      float rip = (sin(w) * .5 + .5) * vKind.x * smoothstep(.42, .62, big) * (1. - steep);
      col *= 1. + (rip - .5) * .07 * vKind.x; hG += rip * .05;
      // mown looking blades and clover patches on grass
      col = mix(col, col * mix(vec3(.72, .84, .62), vec3(1.22, 1.16, .92), fine), vKind.y * .75); hG += tiny * .035 * vKind.y;
      // snow keeps soft blue hollows
      col = mix(col, mix(vec3(.62, .77, .98), vec3(1.), smoothstep(.28, .62, mid * .6 + fine * .4)) * col, vKind.z * .8);
      // cracked flagstones: along the track, and in worn patches
      vec4 v = texture2D(uNoise, q * .115 + vec2(.13, .4)); vec4 v2 = texture2D(uNoise, R * q * .075);
      float edge = 2.55 + (mid - .5) * 2.4 + (fine - .5) * .9;
      float bed = smoothstep(edge + .25, edge - .25, vSide);
      float worn = smoothstep(.60, .70, texture2D(uNoise, q * .021 + .37).r + (mid - .5) * .25) * (1. - vKind.z) * (1. - vKind.y * .75);
      worn = max(worn, vKind.w * .85);
      float slab = max(bed, worn * .8) * (1. - steep);
      vec4 st = bed > worn * .8 ? v : v2;
      float gap = smoothstep(.04, .17, st.g);
      vec3 stone = mix(col, mix(col, vec3(dot(col, vec3(.4))) * vec3(1.05, 1., 1.02), .35), bed) * (.80 + st.b * .42);
      stone *= mix(.52, 1., gap); stone += smoothstep(.17, .24, st.g) * (1. - smoothstep(.24, .40, st.g)) * .10 * col;
      col = mix(col, stone, slab * .92); hG += gap * .07 * slab;
      // rock strata where the ground falls away
      float wa = texture2D(uNoise, vec2((vW.x + vW.z) * .07, vW.y * .10)).r, wb = texture2D(uNoise, vec2((vW.x - vW.z) * .24, vW.y * .31)).r;
      float layer = sin(vW.y * 2.3 + wa * 6.) * .5 + .5;
      col = mix(col, vColor.rgb * (.58 + layer * .22 + wa * .34 + wb * .22), steep); vec3 rk = texture2D(uRock, vec2((vW.x + vW.z) * .13, vW.y * .16)).xyz; col *= mix(1., .62 + rk.z * .76, steep); hG = mix(hG, layer * .10 + rk.z * .30, steep);
      // packed, darker soil under the sleepers
      col *= mix(1., .80 + fine * .2, smoothstep(1.7, .9, vSide) * (1. - steep));
      // cloud shadows glide over the land, sand streams along the ground, grass runs in waves
      float cs = smoothstep(.52, .66, texture2D(uNoise, q * .0085 + vec2(uTime * .0042, uTime * .0016)).r); col *= 1. - cs * .30 * (1. - uNight);
      float str = texture2D(uNoise, vec2(q.x * .05 + uTime * .10, q.y * .42)).r; col += col * smoothstep(.60, .78, str) * .22 * vKind.x * (1. - steep);
      col *= 1. + sin(q.x * .55 + q.y * .3 - uTime * 1.6 + mid * 5.) * .06 * vKind.y;
      col += smoothstep(.62, .8, texture2D(uNoise, vec2(q.x * .07 + uTime * .07, q.y * .3)).r) * .10 * vKind.z;
      roughG = mix(.96, .55, vKind.z * smoothstep(.45, .2, mid));
      diffuseColor.rgb = col;`,
    normal: 'normal = bumpBy(normal, hG, 1.5);',
    light: '{ float f = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.); reflectedLight.indirectDiffuse += uRim * diffuseColor.rgb * f * .3; }',
  })
  const railMat = patch(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.34, metalness: 0.75, envMapIntensity: 1.2, side: THREE.DoubleSide }), { key: 'rail' })
  // Standing water in the swamp, sheet ice further on, a stream in each gorge
  const water = (kind) => patch(new THREE.MeshStandardMaterial({ color: kind === 'ice' ? '#8fd0f5' : kind === 'stream' ? '#2fc0c0' : '#1f5a5c', roughness: kind === 'ice' ? 0.16 : 0.07, metalness: 0.05, envMapIntensity: kind === 'ice' ? 0.9 : 1.15 }), {
    key: `water-${kind}`,
    fragPars: `${BUMP} float hW; // ${kind}`,
    frag: kind === 'ice'
      ? `vec2 q = vW.xz; float e = texture2D(uNoise, q * .05).g, m = texture2D(uNoise, q * .035).r, e2 = texture2D(uNoise, q.yx * .021 + .3).g;
         float crack = max(1. - smoothstep(.0, .035, e), (1. - smoothstep(0., .022, e2)));
         diffuseColor.rgb = mix(vec3(.10, .38, .72), vec3(.42, .78, .95), m) + crack * .5; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.95), smoothstep(.62, .78, m) * .8); hW = crack * .01;`
      : `vec2 q = vW.xz; float a = texture2D(uNoise, q * .09 + uTime * vec2(.011, .006)).r, b = texture2D(uNoise, q * .16 - uTime * vec2(.008, .013)).r;
         diffuseColor.rgb *= .7 + a * .6; hW = (a + b) * ${kind === 'stream' ? '.16' : '.06'}; ${kind === 'stream' ? 'diffuseColor.rgb += smoothstep(.62, .75, a + b * .35) * .5;' : ''}`,
    normal: 'normal = bumpBy(normal, hW, 1.);',
  })
  const plane = (x, w, y, m, d = 104, z = -24) => { const p = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), m); p.position.set(x, y, z); p.receiveShadow = true; scene.add(p) }
  plane(156, 55, -0.27, water('swamp'))
  plane(217.5, 68, -0.24, water('ice'))
  for (const g of GORGES) plane(g.x, 22, -8.6, water('stream'))
  return {
    add(g, isRail) { const m = new THREE.Mesh(geometry(g), isRail ? railMat : mat); m.receiveShadow = true; m.castShadow = !!isRail; scene.add(m); return m },
  }
}
