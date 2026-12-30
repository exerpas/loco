import * as THREE from 'three'
import { BlendFunction, BloomEffect, DepthOfFieldEffect, Effect, EffectComposer, EffectPass, RenderPass, SMAAEffect, SMAAPreset, ToneMappingEffect, ToneMappingMode, VignetteEffect } from 'postprocessing'
import { N8AOPostPass } from 'n8ao'

// Film grade: gentle contrast, warm lights, tinted shadows, a little more life in the colour
class Grade extends Effect {
  constructor() {
    super('Grade', `uniform vec3 shade; uniform float amount;
      void mainImage(const in vec4 i, const in vec2 uv, out vec4 o) {
        vec3 c = i.rgb; float l = dot(c, vec3(.2126, .7152, .0722));
        c = mix(vec3(l), c, .97);
        c = mix(c, c * c * (3. - 2. * c), .10);
        c = mix(c, c * .90 + shade * .16, (1. - smoothstep(0., .45, l)) * amount);
        c *= mix(vec3(1.), vec3(1.035, 1.005, .955), smoothstep(.45, 1., l));
        o = vec4(clamp(c, 0., 1.), i.a); }`, { blendFunction: BlendFunction.NORMAL, uniforms: new Map([['shade', new THREE.Uniform(new THREE.Color('#5a3a80'))], ['amount', new THREE.Uniform(0.55)]]) })
  }
}

// Effects are switched, never rebuilt, so changing quality does not stall a frame
export function createPost(renderer, scene, camera) {
  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType, multisampling: 0 })
  composer.addPass(new RenderPass(scene, camera))
  const ao = new N8AOPostPass(scene, camera, 100, 100)
  Object.assign(ao.configuration, { aoRadius: 1.5, distanceFalloff: 0.7, intensity: 1.7, color: new THREE.Color('#2a1238'), halfRes: true, depthAwareUpsampling: true, gammaCorrection: false })
  ao.setQualityMode('Performance')
  ao.autoDetectTransparency = false // smoke and clouds sit on top, no extra passes for them
  ao.configuration.transparencyAware = false
  composer.addPass(ao)
  const dof = new DepthOfFieldEffect(camera, { focusDistance: 0, focalLength: 0.05, bokehScale: 0, height: 480 })
  dof.target = new THREE.Vector3()
  const dofPass = new EffectPass(camera, dof)
  composer.addPass(dofPass)
  const bloom = new BloomEffect({ mipmapBlur: true, luminanceThreshold: 1.0, luminanceSmoothing: 0.25, intensity: 0.42, radius: 0.65, levels: 5 })
  const grade = new Grade()
  composer.addPass(new EffectPass(camera, bloom, new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL })))
  const last = new EffectPass(camera, grade, new VignetteEffect({ darkness: 0.34, offset: 0.32 }), new SMAAEffect({ preset: SMAAPreset.LOW }))
  composer.addPass(last)
  const on = { ao: false, dof: false }
  return {
    composer, grade: grade.uniforms,
    set(o) { Object.assign(on, o); ao.enabled = on.ao },
    setFocus(target, amount) { dofPass.enabled = on.dof && amount > 0.04; dof.target.copy(target); dof.bokehScale = amount * 3.2 },
  }
}
