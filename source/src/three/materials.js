import * as THREE from 'three'

// Values every material reads: wind clock, cursor position on the ground, night
export const shared = {
  uTime: { value: 0 }, uWind: { value: 1 }, uPointer: { value: new THREE.Vector3(0, -99, 0) }, uTrain: { value: new THREE.Vector4() },
  uNight: { value: 0 }, uNoise: { value: null }, uRock: { value: null }, uSunV: { value: new THREE.Vector3(0, 1, 0) }, uSunC: { value: new THREE.Color() }, uRim: { value: new THREE.Color('#fff') }, uFurV: { value: new THREE.Vector3() },
}

const WORLD = `
  vec4 wPos = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
    wPos = instanceMatrix * wPos;
  #endif
  wPos = modelMatrix * wPos;`

export function patch(mat, { key, vert = '', vertPars = '', frag = '', fragPars = '', light = '', normal = '', rough = '', emit = '' }) {
  mat.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, shared)
    s.vertexShader = s.vertexShader
      .replace('#include <common>', `#include <common>\nuniform float uTime, uWind; uniform vec3 uPointer, uFurV; uniform vec4 uTrain; varying vec3 vW; varying vec3 vWN;\n${vertPars}`)
      .replace('#include <begin_vertex>', `#include <begin_vertex>\n${vert}\n{ ${WORLD} vW = wPos.xyz; }`)
      .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>\n{ vec3 n0 = objectNormal;\n#ifdef USE_INSTANCING\n n0 = mat3(instanceMatrix) * n0;\n#endif\n vWN = normalize(mat3(modelMatrix) * n0); }`)
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nuniform sampler2D uNoise, uRock; uniform float uTime, uNight; uniform vec3 uSunV, uSunC, uRim; varying vec3 vW; varying vec3 vWN;\n${fragPars}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n${frag}`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>\n${rough}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\n${normal}`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\n${emit}`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${light}`)
  }
  mat.customProgramCacheKey = () => key
  return mat
}

// Bump from a height value without extra texture reads
export const BUMP = `
vec3 bumpBy(vec3 n, float h, float k) {
  vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
  vec3 r1 = cross(sy, n), r2 = cross(n, sx);
  float det = dot(sx, r1);
  vec3 g = sign(det) * (dFdx(h) * r1 + dFdy(h) * r2);
  return normalize(abs(det) * n - k * g);
}`
const RIM = (k, p) => `{ float f = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), ${p}); reflectedLight.indirectDiffuse += uRim * diffuseColor.rgb * f * ${k}; }`

const SWAY = `{ ${WORLD}
  vec3 o = wPos.xyz; float hgt = max(0., transformed.y); float sway = hgt * .078 * uWind;
  float g = sin(uTime * 1.7 + o.x * .45 + o.z * .3) + .5 * sin(uTime * 3.9 + o.x * 1.3 + o.z * 1.1);
  float flutter = sin(uTime * 6. + o.x * 6. + o.y * 5. + o.z * 4.) * .02 * uWind * step(.05, hgt);
  vec2 dp = o.xz - uPointer.xz; vec2 push = normalize(dp + .001) * smoothstep(2.6, 0., length(dp)) * .55 * smoothstep(3., 0., abs(o.y - uPointer.y));
  vec2 dt = o.xz - uTrain.xz; push.x -= smoothstep(7., 1., abs(dt.y)) * smoothstep(-26., -18., dt.x) * smoothstep(5., 0., dt.x) * min(1.2, abs(uTrain.w) * .06) * .7;
  float b = min(hgt, 1.2);
  transformed.x += g * sway + push.x * b + flutter; transformed.z += g * sway * .4 + push.y * b + flutter; transformed.y -= length(push) * min(hgt, 1.) * .3; }`
const LEAFLIGHT = `{ float back = pow(saturate(dot(normalize(-vViewPosition), uSunV) * .5 + .5), 2.5); reflectedLight.directDiffuse += diffuseColor.rgb * uSunC * back * .13; }`

// Stiff things (cacti, dead trees, lamps, poles) lean, spring back and stretch a little
const SPRING = `{ ${WORLD} float ph = wPos.x * .37 + wPos.z * .21; float hs = max(0., transformed.y);
  float bend = (sin(uTime * 1.35 + ph) + .45 * sin(uTime * 3.1 + ph * 2.)) * .016 * uWind * hs * min(hs, 3.) * .6;
  float st = 1. + sin(uTime * 2.2 + ph * 1.7) * .016; transformed.y *= st; transformed.x += bend; transformed.z += bend * .5; }`

export function createMaterials(tex) {
  shared.uNoise.value = tex.noise; shared.uRock.value = tex.rock
  const S = (o) => new THREE.MeshStandardMaterial({ vertexColors: true, ...o })
  const solid = (key, vert) => patch(S({ roughness: 1, metalness: 1, map: tex.wood, envMapIntensity: 1.05 }), {
      key, vertPars: 'attribute vec4 aMat; varying vec4 vMat;', vert: `vMat = aMat; ${vert}`, fragPars: `${BUMP} varying vec4 vMat; float hS;`,
      frag: `{ float g = sampledDiffuseColor.r / max(diffuse.r, .001); }
        vec3 base = vColor.rgb; float grain = sampledDiffuseColor.r; float soft = smoothstep(.7, .9, vMat.x) * (1. - vMat.z);
        float fib = texture2D(uNoise, vec2(vW.x + vW.z * .6, vW.y) * 2.3).r;
        diffuseColor.rgb = base * mix(mix(1., .90 + fib * .20, soft), .62 + grain * .72, vMat.z); hS = grain * vMat.z * .03 + fib * soft * .012; diffuseColor.rgb *= 1. - vMat.w;`,
      rough: 'roughnessFactor = clamp(vMat.x, .06, 1.);', normal: 'normal = bumpBy(normal, hS, .8);',
      emit: 'metalnessFactor = vMat.y; totalEmissiveRadiance += vColor.rgb * vMat.w * (1. + uNight * 2.2) * (.80 + .20 * sin(uTime * 2.1 + vW.x * 1.7) + .08 * sin(uTime * 7.3 + vW.x * 5.));',
      light: `{ float f = 1.0 - saturate(dot(normal, normalize(vViewPosition))); reflectedLight.indirectDiffuse += uRim * diffuseColor.rgb * mix(pow(f, 3.) * .35, pow(f, 2.2) * .55, smoothstep(.7, .9, vMat.x)); }`,
  })
  const mats = {
    // One material for everything hard: roughness, metal, wood grain and glow come with each vertex
    solid: solid('solid', ''),
    springy: solid('springy', SPRING),
    rock: patch(S({ roughness: 0.94, envMapIntensity: 0.8 }), {
      key: 'rock', fragPars: 'vec3 rN; float rH;',
      // chips and cracks projected from three sides, at two scales so nothing repeats
      frag: `vec3 bw = pow(abs(vWN), vec3(5.)); bw /= bw.x + bw.y + bw.z; vec3 a = vec3(0.), b = vec3(0.); rN = vec3(0.);
        vec3 t; vec3 q = vW * .16, q2 = vW * .47;
        t = texture2D(uRock, q.zy).xyz; a += t * bw.x; rN += vec3(0., t.y - .5, t.x - .5) * bw.x; t = texture2D(uRock, q2.zy + .3).xyz; b += t * bw.x; rN += vec3(0., t.y - .5, t.x - .5) * bw.x * .7;
        t = texture2D(uRock, q.xy).xyz; a += t * bw.z; rN += vec3(t.x - .5, t.y - .5, 0.) * bw.z; t = texture2D(uRock, q2.xy + .6).xyz; b += t * bw.z; rN += vec3(t.x - .5, t.y - .5, 0.) * bw.z * .7;
        t = texture2D(uRock, q.xz).xyz; a += t * bw.y; rN += vec3(t.x - .5, 0., t.y - .5) * bw.y * .7;
        rH = a.z * .6 + b.z * .4; diffuseColor.rgb *= .56 + rH * .86;`,
      normal: 'normal = normalize(normal - (viewMatrix * vec4(rN, 0.)).xyz * 1.05);', light: RIM('.35', '3.0'),
    }),
    leaf: patch(S({ roughness: 0.72, side: THREE.DoubleSide, envMapIntensity: 0.6 }), { key: 'leaf', vert: SWAY, light: LEAFLIGHT + RIM('.4', '2.0') }),
    card: patch(S({ roughness: 0.78, side: THREE.DoubleSide, envMapIntensity: 0.55, map: tex.foliage, alphaTest: 0.42 }), {
      key: 'card', vert: SWAY, light: LEAFLIGHT,
      normal: 'if (!gl_FrontFacing) normal = -normal;', // crowns are lit as one round shape from both sides
    }),
    glass: patch(S({ roughness: 0.06, metalness: 0.1, transparent: true, opacity: 0.42, envMapIntensity: 1.6 }), { key: 'glass' }),
    fur: patch(S({ roughness: 0.88 }), {
      key: 'fur', fragPars: BUMP + 'float hF;',
      frag: `float f2 = texture2D(uNoise, vec2(vW.x + vW.z, vW.y) * vec2(3.2, 1.1)).r; hF = f2 * .014 * vColor.a; diffuseColor.rgb *= mix(1., .74 + f2 * .3, smoothstep(0., .3, vColor.a)); diffuseColor.a = 1.;`,
      normal: 'normal = bumpBy(normal, hF, .9);', light: RIM('.8', '2.2'),
    }),
    ice: patch(S({ roughness: 0.1, envMapIntensity: 1.35 }), { key: 'ice', light: `${RIM('1.4', '1.8')} reflectedLight.indirectDiffuse += diffuseColor.rgb * .22;` }),
  }
  mats.wing = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.9 })
  // Hair: thin copies of the skin, each keeping only the dots where a strand passes
  mats.shell = (comb, len) => {
    const m = patch(new THREE.MeshLambertMaterial({ vertexColors: true }), {
      key: 'shell', vertPars: 'attribute float shell; uniform vec3 uComb; uniform float uLen; varying float vH; varying vec3 vP; varying float vF;',
      vert: `vH = shell; vP = position; vF = color.a; float L = uLen * color.a * shell; vec3 cb = uComb - normal * dot(uComb, normal);
        transformed += normal * L * (1. - shell * .28) + (cb * shell * .85 + uFurV * shell) * L;`,
      fragPars: 'varying float vH; varying vec3 vP; varying float vF; float h3(vec3 p){ p = fract(p * vec3(.1031, .1130, .0937)); p += dot(p, p.yzx + 33.33); return fract((p.x + p.y) * p.z); }',
      frag: `vec3 g = vP * 150.; vec3 id = floor(g); float r = h3(id); vec3 o = (vec3(h3(id + 7.), h3(id + 13.), h3(id + 29.)) - .5) * .45;
        float d = length(fract(g) - .5 - o); if (vF < .03 || r < vH * .5 || d > .74 * (1. - vH * .66)) discard;
        diffuseColor.rgb *= mix(.90, 1.06, vH) * (.97 + r * .06); diffuseColor.a = 1.;`,
      light: RIM('1.0', '2.0'),
    })
    const prev = m.onBeforeCompile
    m.onBeforeCompile = (s) => { prev(s); s.uniforms.uComb = { value: comb }; s.uniforms.uLen = { value: len } }
    return m
  }
  return mats
}
