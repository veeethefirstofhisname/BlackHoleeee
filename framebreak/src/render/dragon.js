// The Ronin's ink dragon: a sculpted head leading a scaled ribbon of a body along one brush stroke in space.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { SPR, HUE } from './vfx.js'
import { shared } from './materials.js'
import { clamp, lerp, smooth } from '../core/math.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), N = 116, K = 12, LEN = 5.4
const INK = `float hs(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); } float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+vec2(1,1)),f.x),f.y); } const vec3 BLK=vec3(.008,.007,.010), PAP=vec3(.86,.80,.68), VER=vec3(.50,.012,.016);`
// metres along the blow, up, toward the camera
const PATH = [[-2.7, -.7, -.9], [-1.8, .7, -1.35], [-.2, 1.9, -1.55], [1.6, 2.25, -1.35], [2.75, 1.5, -.15], [2.35, .55, 1.00], [.70, .42, 1.30], [-.85, 1.35, .95], [-.20, 2.75, -.20], [.95, 3.15, -.25], [1.38, 1.25, 0], [1.42, -.9, 0], [1.5, -7.2, 0]]

export class DragonAsset {
  static async load(url) { const d = new DragonAsset(), g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url); g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) d.mesh = o }); d.root = g.scene; return d }
  make(scene) { return new Dragon(this, scene) }
}
class Dragon {
  constructor(asset, scene) {
    const mat = new THREE.ShaderMaterial({ side: THREE.DoubleSide, toneMapped: false, vertexColors: true, uniforms: { boil: shared.boil }, vertexShader: 'varying vec3 n, v, c, p; void main(){ c=color.rgb; p=position; vec4 m=modelViewMatrix*vec4(position,1.); v=-m.xyz; n=normalMatrix*normal; gl_Position=projectionMatrix*m; }',
      fragmentShader: `varying vec3 n, v, c, p; uniform float boil; ${INK} void main(){ vec3 q=normalize(n)*(gl_FrontFacing?1.:-1.), e=normalize(v); float l=dot(q,normalize(vec3(-.45,.75,.5))); float dry=vn(vec2(p.y*90.+p.x*30.,p.z*7.+boil*.7)); float hi=smoothstep(.70,.95,l+dry*.30-.10); vec3 o=mix(BLK,PAP,hi*.9); o=mix(o,PAP,smoothstep(.5,.6,c.g)*(.55+.45*smoothstep(-.4,.3,l))); o=mix(o,VER,smoothstep(.5,.6,c.b)); gl_FragColor=vec4(o,1.); }` })
    this.g = new THREE.Group(); this.g.visible = false; scene.add(this.g); this.head = asset.root.clone(true); this.head.traverse(o => { if (o.isMesh) { o.material = mat; o.frustumCulled = false } }); this.hold = new THREE.Group(); this.hold.add(this.head); this.head.scale.multiplyScalar(1.12); this.g.add(this.hold)
    const g = this.geo = new THREE.BufferGeometry(), F = 60, vc = N * K + F * 3; this.P = new Float32Array(vc * 3); this.Q = new Float32Array(vc * 3); this.U = new Float32Array(vc * 2); const I = []; for (let i = 0; i < N - 1; i++) for (let k = 0; k < K; k++) { const a = i * K + k, b = i * K + (k + 1) % K; I.push(a, a + K, b, b, a + K, b + K) } for (let i = 0; i < F; i++) I.push(N * K + i * 3, N * K + i * 3 + 1, N * K + i * 3 + 2)
    this.F = F; g.setIndex(I); g.setAttribute('position', new THREE.BufferAttribute(this.P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.Q, 3)); g.setAttribute('uv', new THREE.BufferAttribute(this.U, 2))
    this.body = new THREE.Mesh(g, new THREE.ShaderMaterial({ side: THREE.DoubleSide, toneMapped: false, uniforms: { boil: shared.boil }, vertexShader: 'varying vec3 n; varying vec2 u; void main(){ u=uv; n=normalMatrix*normal; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec3 n; varying vec2 u; uniform float boil; ${INK} void main(){ if(u.y<-.5){ gl_FragColor=vec4(BLK,1.); return; } vec3 q=normalize(n)*(gl_FrontFacing?1.:-1.); float l=dot(q,normalize(vec3(-.45,.75,.5))); vec2 g=vec2(u.x*46.,u.y*14.); g.x+=.5*mod(floor(g.y),2.); vec2 f=fract(g)-.5; float r=length(f*vec2(1.,1.1)+vec2(.18,0.)); float edge=smoothstep(.40,.46,r)*(1.-smoothstep(.50,.58,r)); float belly=smoothstep(.30,.36,abs(u.y-.5)); float bar=smoothstep(.62,.72,fract(u.x*34.))*belly; float lit=smoothstep(-.15,.55,l+.35*vn(vec2(u.x*60.,u.y*40.+boil))-.15); float k=max(edge*(1.-belly)*lit,bar*.9); k=max(k,smoothstep(.80,.98,l+.25*vn(vec2(u.x*190.,u.y*9.)))*.8); gl_FragColor=vec4(mix(BLK,PAP,k),1.); }` })); this.body.frustumCulled = false; this.g.add(this.body); this.last = -1
  }
  hide() { this.g.visible = false; this.curve = null }
  /** fr: frame of the super clip. Enters at 56, strikes at 106. */
  play(fr, a, d, cam, dt, vfx) {
    if (fr < 56 || fr > 132) { this.g.visible = false; if (fr < 56) this.curve = null; return }
    if (!this.curve) { const s = Math.sin(a.yaw), c = Math.cos(a.yaw); let zx = -c, zz = s; if (zx * (cam.x - a.x) + zz * (cam.z - a.z) < 0) { zx = -zx; zz = -zz } this.curve = new THREE.CatmullRomCurve3(PATH.map(([x, y, z]) => V(a.x + s * x + zx * z, y, a.z + c * x + zz * z)), false, 'centripetal'); this.curve.arcLengthDivisions = 400; this.total = this.curve.getLength(); const L = this.curve.getLengths(400), k = Math.round(10 / 12 * 400); this.strike = L[k]; this.hit = false }
    const u = (fr - 56) / 50, head = u < 1 ? this.strike * (u * .80 + .20 * u ** 5) : this.strike + (fr - 106) * .21, at = l => this.curve.getPointAt(clamp(l / this.total, 0, 1)); this.g.visible = true
    const H = at(head), T = at(head + .06).sub(at(head - .02)).normalize(); this.hold.position.copy(H); let up = V(0, 1, 0).addScaledVector(T, -T.y); if (up.lengthSq() < .03) up.set(-(cam.x - H.x), 0, -(cam.z - H.z)); up.normalize(); const X = V().crossVectors(up, T).normalize(); this.hold.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, V().crossVectors(T, X), T)); this.hold.rotateX(.10 * Math.sin(fr * .22))
    let side = X.clone(), prev = null; const p = V(), t = V(), b = V(), wob = shared.time.value * 9
    for (let i = 0; i < N; i++) {
      const s = i / (N - 1), l = head - .10 - s * LEN; p.copy(at(Math.max(0, l))); t.copy(prev ? prev.clone().sub(p) : T); if (t.lengthSq() < 1e-8) t.copy(T); t.normalize(); side.addScaledVector(t, -side.dot(t)).normalize(); b.crossVectors(t, side); const r = l <= 0 ? .001 : .165 * (.80 + .34 * Math.sin(Math.PI * Math.min(1, s * 1.6 + .12))) * (1 - s) ** .55; const sway = .06 * Math.sin(s * 16 - wob) * Math.min(1, s * 5); p.addScaledVector(side, sway)
      for (let k = 0; k < K; k++) { const an = k / K * 6.2832, c = Math.cos(an), q = Math.sin(an), j = (i * K + k) * 3; for (const [m, ax] of ['x', 'y', 'z'].entries()) { const nn = side[ax] * q + b[ax] * -c; this.Q[j + m] = nn; this.P[j + m] = p[ax] + nn * r } this.U[(i * K + k) * 2] = s * LEN / 5.4; this.U[(i * K + k) * 2 + 1] = k / K }
      if (i % 2 === 0 && i / 2 < this.F && i > 0) { const f = N * K + (i / 2) * 3, h = r * 1.15 + .02, w = [prev, p, null], j = f * 3; for (let m = 0; m < 3; m++) { const src = m === 0 ? prev : m === 1 ? p : p.clone().addScaledVector(t, -.13).addScaledVector(b, h); const e = m < 2 ? src.clone().addScaledVector(b, r * .92) : src; this.P[j + m * 3] = e.x; this.P[j + m * 3 + 1] = e.y; this.P[j + m * 3 + 2] = e.z; this.Q[j + m * 3 + 1] = 1; this.U[(f + m) * 2 + 1] = -1 } void w }
      prev = p.clone()
    }
    for (const k of ['position', 'normal', 'uv']) this.geo.attributes[k].needsUpdate = true
    if (dt && vfx) { if (u < 1) vfx.many(2, () => ({ x: H.x + (Math.random() - .5) * .5, y: H.y + (Math.random() - .5) * .5, z: H.z + (Math.random() - .5) * .5, vy: -.4, s: .05 + Math.random() * .12, s1: .02, life: .5, spr: Math.floor(Math.random() * 8), c: HUE.ink, mode: 2, g: 4 })); else if (!this.hit) { this.hit = true; vfx.many(16, i => { const an = i / 16 * 6.283; return { x: d.x + Math.cos(an) * .3, y: .25, z: d.z + Math.sin(an) * .3, vx: Math.cos(an) * 3.4, vy: 2.2 + Math.random() * 2, vz: Math.sin(an) * 3.4, s: .22, s1: .5, life: .7, spr: SPR.splat + (i & 7), c: i % 5 ? HUE.ink : HUE.crimson, mode: 2, g: 9 } }) } }
    void lerp; void smooth
  }
  dispose() { this.g.removeFromParent(); this.geo.dispose() }
}
