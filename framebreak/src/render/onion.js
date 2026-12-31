// The drawing before this one, left on the page in red pencil, the way an animator sees it through the next sheet.
import * as THREE from 'three'
import { shared } from './materials.js'
import { clamp, smooth } from '../core/math.js'

function pencil(k) {
  const m = new THREE.MeshBasicMaterial({ transparent: true, toneMapped: false })
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uK: k, uBoil: shared.boil, uRes: shared.res })
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n varying vec3 vN, vP;').replace('#include <project_vertex>', '#include <project_vertex>\n vN=transformedNormal; vP=mvPosition.xyz;')
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      varying vec3 vN, vP; uniform float uK, uBoil; uniform vec2 uRes;
      float ph(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      float pn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(ph(i),ph(i+vec2(1,0)),f.x),mix(ph(i+vec2(0,1)),ph(i+vec2(1,1)),f.x),f.y); }`)
      .replace('#include <opaque_fragment>', `
        vec3 n=normalize(vN); vec2 q=gl_FragCoord.xy/uRes.y*720.; float edge=1.-abs(dot(n,normalize(vP))), grain=pn(q*.55+floor(uBoil*.5)*7.);
        float line=smoothstep(.60,.80,edge+.22*(grain-.5)), tone=smoothstep(.05,-.55,n.y)*smoothstep(.45,.85,.5+.5*sin((q.x+q.y)*.62+grain*1.6));
        float a=clamp(line+.38*tone+.07,0.,1.)*smoothstep(1.05-uK,1.35-uK,.25+.8*grain+.25*line)*smoothstep(0.,.05,uK); outgoingLight=vec3(1.05,.055,.045); diffuseColor.a=a;
        #include <opaque_fragment>`)
  }
  m.customProgramCacheKey = () => 'onion2'
  return m
}

export class Onion {
  constructor(view, scene, life = .42) {
    this.k = { value: 0 }; this.life = life; this.t = 9; this.cold = 3; this.mat = pencil(this.k); this.g = new THREE.Group(); scene.add(this.g)
    this.parts = Object.values(view.meshes).filter(o => /_(skin|outfit|gear|hair)$/.test(o.name)).map(o => {
      const s = new THREE.Skeleton(o.skeleton.bones, o.skeleton.boneInverses), m = new THREE.SkinnedMesh(o.geometry, this.mat); s.computeBoneTexture(); s.update = () => { }          // it never follows the bones
      m.bind(s, o.bindMatrix); m.morphTargetInfluences = o.morphTargetInfluences; m.morphTargetDictionary = o.morphTargetDictionary; m.frustumCulled = false; m.renderOrder = 5; this.g.add(m); return { s, src: o.skeleton }
    })
  }
  /** Keep the drawing that is on screen now. */
  take() { for (const p of this.parts) { p.s.boneMatrices.set(p.src.boneMatrices); p.s.boneTexture.needsUpdate = true } this.t = 0 }
  update(dt) { this.t += dt; this.k.value = 1 - smooth(.35, 1, clamp(this.t / this.life)); this.g.visible = this.t < this.life || this.cold-- > 0 }          // the first frames draw it empty, so the shader is ready before it is needed
  dispose() { this.g.removeFromParent(); for (const p of this.parts) p.s.dispose(); this.mat.dispose() }
}
