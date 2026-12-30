// The workshop at runtime: baked light sheets, a real-time lit stage whose boards take ink, water, clay and scorch marks, and props that react.
import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { clamp, damp, lerp, rng } from '../core/math.js'
import { shared } from './materials.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z)
export const STAGE_R = 5.61, FLOOR_Y = -1.15
const texLoader = new THREE.TextureLoader()
const tex = (url, { srgb = false, repeat = false, aniso = 8, mip = true } = {}) => texLoader.loadAsync(url).then(t => {
  t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping
  if (!mip) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter }
  return t
})

/** Up to three moving light flashes shared by every baked surface. */
export const flashes = { pos: { value: [V(), V(), V()] }, col: { value: [V(), V(), V()] } }

function sheetMaterial(map, scale, gain) {
  return new THREE.ShaderMaterial({
    uniforms: { map: { value: map }, scale: { value: scale }, gain: { value: gain }, fp: flashes.pos, fc: flashes.col }, side: THREE.DoubleSide, toneMapped: false,
    vertexShader: 'varying vec2 vUv; varying vec3 vN, vW; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=mat3(modelMatrix)*normal; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec2 vUv; varying vec3 vN, vW; uniform sampler2D map; uniform float scale; uniform vec3 gain; uniform vec3 fp[3]; uniform vec3 fc[3];
      void main(){ vec3 c=texture2D(map,vUv).rgb; c=c*c*c*scale; float l=dot(c,vec3(.2126,.7152,.0722)); vec3 f=vec3(0.); vec3 N=normalize(vN)*(gl_FrontFacing?1.:-1.);
        for(int i=0;i<3;i++){ vec3 L=fp[i]-vW; float d=dot(L,L); f+=fc[i]*(.25+.75*max(0.,dot(N,L*inversesqrt(d+1e-4))))/(.35+d); }
        gl_FragColor=vec4(c*gain + (c/(l+.05))*smoothstep(0.,.12,l)*f*.16, 1.); }`
  })
}

/** Marks on the boards: r ink, g scorch and cracks, b water, a clay dust. Drawn once, dries slowly. */
class Boards {
  constructor(renderer, atlas) {
    this.r = renderer; this.size = 1024; this.q = []
    const o = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, depthBuffer: false, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true }
    this.rt = new THREE.WebGLRenderTarget(this.size, this.size, o); this.rt.texture.anisotropy = 4
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.scene = new THREE.Scene()
    this.mat = new THREE.ShaderMaterial({
      uniforms: { a: { value: atlas }, cell: { value: new THREE.Vector2() }, ch: { value: new THREE.Vector4() } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
      vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: 'varying vec2 vUv; uniform sampler2D a; uniform vec2 cell; uniform vec4 ch; void main(){ float v=texture2D(a,(cell+vec2(vUv.x,1.-vUv.y))/8.).a; gl_FragColor=ch*v; }'
    })
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.mat); this.scene.add(this.quad)
    this.fadeMat = new THREE.ShaderMaterial({ uniforms: { k: { value: new THREE.Vector4(1, 1, 1, 1) } }, transparent: true, depthTest: false, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.SrcAlphaFactor, vertexShader: 'void main(){ gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: 'uniform vec4 k; void main(){ gl_FragColor=k; }' })
    this.fadeScene = new THREE.Scene(); const f = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.fadeMat); f.frustumCulled = false; this.fadeScene.add(f)
    this.t = 0; this.dirty = true; this.clearAll = true
  }
  stamp(kind, x, z, size, sprite, strength = 1, rot = Math.random() * 6.28, stretch = 1) { if (this.q.length < 48) this.q.push([kind, x, z, size, sprite, strength, rot, stretch]) }
  clear() { this.clearAll = true; this.q.length = 0 }
  flush(dt) {
    this.t += dt
    if (!this.q.length && !this.clearAll && this.t < .5) return
    const r = this.r, old = r.getRenderTarget(), auto = r.autoClear; r.autoClear = false
    r.setRenderTarget(this.rt)
    if (this.clearAll) { const c = r.getClearColor(new THREE.Color()), a = r.getClearAlpha(); r.setClearColor(0, 0); r.clear(); r.setClearColor(c, a); this.clearAll = false }
    if (this.t >= .5) { const n = this.t; this.t = 0; this.fadeMat.uniforms.k.value.set(Math.pow(.976, n), Math.pow(.975, n), Math.pow(.93, n), Math.pow(.975, n)); r.render(this.fadeScene, this.cam) }
    for (const [kind, x, z, s, sp, k, rot, st] of this.q) {
      this.mat.uniforms.cell.value.set(sp % 8, Math.floor(sp / 8)); this.mat.uniforms.ch.value.set(0, 0, 0, 0).setComponent({ ink: 0, scorch: 1, water: 2, clay: 3 }[kind], k)
      this.quad.position.set(x / STAGE_R, -z / STAGE_R, 0); this.quad.scale.set(s / STAGE_R / 2 * st, s / STAGE_R / 2, 1); this.quad.rotation.z = rot; r.render(this.scene, this.cam)
    }
    this.q.length = 0; r.setRenderTarget(old); r.autoClear = auto
  }
}

export class Arena {
  static async load(pipe, atlas, base = './assets/arena/', onProgress = () => { }) {
    const data = await (await fetch(base + 'arena.json')).json(), A = new Arena(), step = (p, n = 1) => p.then(v => { onProgress(n); return v })
    A.data = data; A.meta = data.meta; A.pipe = pipe
    const names = Object.keys(data.sheets), tiles = [...new Set(Object.values(data.tiles).filter(t => t.tex).map(t => t.tex))]
    const [gltf, far, chart, envt, sheets, tt] = await Promise.all([
      step(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(base + 'arena.glb')), step(new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(base + 'arena_far.glb')), step(tex(base + 'chart.webp', { mip: true })), step(tex(base + 'env.webp', { mip: false })),
      Promise.all(names.map(n => step(tex(base + `light_${n}.webp`)))), Promise.all(tiles.map(n => step(Promise.all([tex(base + n + '_c.webp', { srgb: true, repeat: true }), tex(base + n + '_n.webp', { repeat: true }), tex(base + n + '_a.webp', { repeat: true })]))))])
    A.sheets = Object.fromEntries(names.map((n, i) => [n, sheets[i]])); A.tiles = Object.fromEntries(tiles.map((n, i) => [n, tt[i]])); A.chart = chart
    A.build(gltf.scene, atlas, envt); A.distant(far.scene); return A
  }
  build(root, atlas, envt) {
    const { data, pipe } = this, r = pipe.renderer
    this.group = new THREE.Group(); this.nodes = {}; this.gains = {}; this.glows = {}; this.rand = rng(5)
    this.boards = new Boards(r, atlas)
    // environment
    const scale = data.env, eq = new THREE.Mesh(new THREE.SphereGeometry(10, 48, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { t: { value: envt }, s: { value: scale } }, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 d; uniform sampler2D t; uniform float s; void main(){ vec3 n=normalize(d); vec2 u=vec2(atan(n.z,n.x)*.15915494+.5, .5-asin(clamp(n.y,-1.,1.))*.31830989); vec3 c=texture2D(t,u).rgb; gl_FragColor=vec4(c*c*c*s,1.); }' }))
    const es = new THREE.Scene(); es.add(eq); const pm = new THREE.PMREMGenerator(r); this.env = pm.fromScene(es, 0, .1, 40).texture; pm.dispose()
    // geometry
    const list = []; root.updateMatrixWorld(true); root.traverse(o => o.isMesh && list.push(o))
    for (const o of list) {
      const holder = o.name.includes('@') || !o.parent?.name ? o : o, full = (o.name || o.parent.name), [name, node] = this.split(o)
      o.castShadow = false; o.receiveShadow = false
      o.userData.part = name; if (name === 'screen') { this.screen = o; this.group.attach(o); continue }
      if (name.startsWith('glow_')) o.material = this.glow(name.slice(5))
      else if (name === 'shell' || name === 'top') { o.material = this.tiled(o.material.name.trim(), name); o.receiveShadow = true }
      else { this.gains[name] ||= V(1, 1, 1); o.material = (this.mats ||= {})[name] ||= sheetMaterial(this.sheets[name], data.sheets[name], this.gains[name]) }
      if (node) { const g = this.nodes[node] ||= (() => { const n = new THREE.Group(); n.name = node; n.position.copy(this.pivot(node)); n.userData.home = n.position.clone(); this.group.add(n); n.updateMatrixWorld(); return n })(); g.attach(o) } else this.group.attach(o)
    }
    this.lights(); this.swing(1); this.air(atlas)
    this.house = { v: 1, tint: V(1, 1, 1) }; this.mood = {}; this.spring = {}
    for (let i = 1; i <= 5; i++) this.spring['lamp_' + i] = { x: 0, z: 0, vx: 0, vz: 0, w: 2.6 + i * .13, d: .55 }
    this.spring.bag = { x: 0, z: 0, vx: 0, vz: 0, w: 3.1, d: .5 }
    this.t = 0; this.flick = 0; this.turn = 0; this.turnV = .035; this.setMood({ house: 1, spots: 1 }, 0)
  }
  /** Where a moving part turns or hangs from (compression recentres meshes, so this comes from the Blender scene, not the node). */
  pivot(n) { const m = this.meta, l = /^lamp_(\d)$/.exec(n), p = l ? [m.lamps[l[1] - 1][0], m.lamps[l[1] - 1][1], m.lamps[l[1] - 1][3]] : n === 'bag' ? m.bag : n.startsWith('paper') ? m.paper : n === 'water_ring' ? m.water_ring : [0, 0, 0]; return V(p[0], p[2], -p[1]) }
  /** The reduced workshop shares the same light sheets; fights use it, close-ups use the full one. */
  distant(root) { root.updateMatrixWorld(true); this.near = {}; this.far = {}; for (const o of this.group.children) if (o.isMesh && /^(room|st_|scaffold)/.test(o.userData.part || '')) (this.near[o.userData.part] ||= []).push(o); const L = []; root.traverse(o => o.isMesh && L.push(o)); for (const o of L) { const [n] = this.split(o); if (!this.mats[n]) continue; o.material = this.mats[n]; this.group.attach(o); o.visible = false; (this.far[n] ||= []).push(o) } }
  /** Take the workshop out of the picture (lights stay): used while the world is a sheet of paper. */
  veil(on) { if (on === !!this.veiled) return; if (on) { this.veiled = this.group.children.filter(o => o.visible && !o.isLight && !(o.type === 'Object3D' && !o.children.length)); for (const o of this.veiled) o.visible = false } else { for (const o of this.veiled) o.visible = true; this.veiled = null } }
  /** true: everything at full detail; a list: only those groups. */
  detail(full) { this.veil(false); for (const n in this.near || {}) { const hi = full === true || full?.includes?.(n) || !this.far[n]; for (const o of this.near[n]) o.visible = hi; for (const o of this.far[n] || []) o.visible = !hi } }
  split(o) { let n = o; while (n && !/^(shell|top|stage|scaffold|room|lamps|st_|glow_|screen)/.test(n.name)) n = n.parent; const m = /^([a-z_0-9]+?)(?:@([a-z]+(?:_?[a-z0-9])*))?(?:_\d+)?$/.exec(n.name.replace(/\.\d+$/, '')); let [a, b] = n.name.split('@'); return [a.replace(/_\d+$/, ''), b?.replace(/^(turntable|bag|water_ring|paper_[ab]|lamp_\d).*$/, '$1')] }
  glow(n) {
    if (this.glows[n]) return this.glows[n].mat
    const g = this.data.glow[n], u = { c: { value: V(...g.color).multiplyScalar(g.strength) }, k: { value: 1 }, t: { value: 0 }, mode: { value: { marquee: 1, signbulb: 2, crt: 3, sign_b: 4, mini: 5, tank: 6 }[n] || 0 }, chase: { value: 0 } }
    const mat = new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, toneMapped: false, vertexShader: 'varying vec3 w, vN; void main(){ w=(modelMatrix*vec4(position,1.)).xyz; vN=normalize(normalMatrix*normal); gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }',
      fragmentShader: `varying vec3 w, vN; uniform vec3 c; uniform float k, t, mode, chase; float h(float n){ return fract(sin(n*127.1)*43758.5453); }
        void main(){ float b=1.;
          if(mode>.5&&mode<1.5){ float i=floor((atan(w.z,w.x)/6.2831853+.5)*72.); b=mix(1., .25+1.2*step(.5,fract(i/3.-t*3.)), chase); b*=step(.03,h(i+3.)); }
          else if(mode<2.5&&mode>1.5){ float i=floor((w.x+4.85)/9.9*29.+.5); b=mix(.9,.2+1.3*step(.5,fract(i/3.-t*2.4)),chase); b*=step(.05,h(i+(w.y>5.?7.:31.))); }
          else if(mode<3.5&&mode>2.5) b=.55+.45*step(.35,fract(w.y*62.+t*.6))+.6*step(.985,h(floor(t*9.)));
          else if(mode<4.5&&mode>3.5){ float i=floor(w.x*1.3); b=.94+.06*sin(t*31.+i); if(i==4.) b*=.25+.75*step(.08,h(floor(t*11.))); }
          else if(mode<5.5&&mode>4.5) b=.5+.8*h(floor(w.x*9.)+floor(w.y*17.)*3.);
          else if(mode<6.5&&mode>5.5){ float f=pow(abs(vN.z),1.4); b=.35+.9*f+.5*smoothstep(.82,1.,sin(w.y*23.+t*2.1+sin(w.x*31.+t))*.5+.5)*f; }
          gl_FragColor=vec4(c*k*b,1.); }` })
    this.glows[n] = { mat, u, base: 1 }
    return mat
  }
  tiled(name, group) {
    const cache = this.tm ||= {}, key = name + group; if (cache[key]) return cache[key]
    const t = this.data.tiles[name], lm = this.sheets[group], s = this.data.sheets[group], m = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, envMapIntensity: group === 'top' ? .55 : .30 }), gain = this.gains[group] ||= V(1, 1, 1)
    m.name = key
    if (t?.tex) { const [c, n, a] = this.tiles[t.tex]; m.map = c; m.normalMap = n; m.normalScale.set(1, -1).multiplyScalar(group === 'top' ? .8 : 1); m.roughnessMap = m.metalnessMap = a; m.roughness = t.rough; m.metalness = 1; m.color.setRGB(...t.tint) } else { const [c, r, k] = t?.flat || ['#777', .6, 0]; m.color.set(c); m.roughness = r; m.metalness = k }
    lm.channel = 1; m.lightMap = lm; m.lightMapIntensity = Math.PI
    const u = { uRep: { value: 1 / (t?.size || 1) }, uLs: { value: s }, uGain: { value: gain }, uChart: { value: this.chart }, uMarks: { value: this.boards.rt.texture }, uFp: flashes.pos, uFc: flashes.col }, top = group === 'top'
    m.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, u)
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; uniform float uRep;').replace('#include <uv_vertex>', '#include <uv_vertex>\n#ifdef USE_MAP\n vMapUv*=uRep; vNormalMapUv*=uRep; vRoughnessMapUv*=uRep; vMetalnessMapUv*=uRep;\n#endif').replace('#include <project_vertex>', '#include <project_vertex>\n vWp=(modelMatrix*vec4(transformed,1.)).xyz;')
      let f = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWp; uniform float uLs; uniform vec3 uGain; uniform sampler2D uChart, uMarks; uniform vec3 uFp[3], uFc[3]; vec4 marks=vec4(0.);')
      f = f.replace('#include <lights_fragment_maps>', THREE.ShaderChunk.lights_fragment_maps.replace(/vec3 lightMapIrradiance = lightMapTexel\.rgb \* lightMapIntensity;/, `vec3 lightMapIrradiance = lightMapTexel.rgb*lightMapTexel.rgb*lightMapTexel.rgb*uLs*uGain*lightMapIntensity;
        for(int i=0;i<3;i++){ vec3 L=uFp[i]-vWp; float d=dot(L,L); lightMapIrradiance+=uFc[i]*(.2+.8*max(0.,dot(inverseTransformDirection(normal,viewMatrix),L*inversesqrt(d+1e-4))))/(.35+d)*1.6; }`))
      if (top) {
        // cool rims should edge the fighters, not paint the boards blue
        f = f.replace('#include <lights_fragment_begin>', THREE.ShaderChunk.lights_fragment_begin.replace('getSpotLightInfo( spotLight, geometryPosition, directLight );', 'getSpotLightInfo( spotLight, geometryPosition, directLight ); directLight.color*=UNROLLED_LOOP_INDEX>1?.24:1.;'))
        f = f.replace('#include <map_fragment>', `#include <map_fragment>
          vec2 cu=vec2(vWp.x,vWp.z)/11.7+.5; vec3 ch=texture2D(uChart,vec2(cu.x,cu.y)).rgb; marks=texture2D(uMarks,vec2(vWp.x,-vWp.z)/11.22+.5);
          diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*.42,ch.b*.8); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.56,.52,.44),ch.r*.62); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.035,.02),ch.g*.72);
          float wet=smoothstep(.12,.55,marks.b), ink=smoothstep(.18,.52,marks.r), dust=clamp(marks.a,0.,1.);
          diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.40,.215,.135),dust*.62); diffuseColor.rgb*=1.-.86*smoothstep(.1,.7,marks.g); diffuseColor.rgb*=mix(1.,.44,wet); diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.007,.006,.009),ink);`)
          .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor=mix(roughnessFactor,.07,wet); roughnessFactor=mix(roughnessFactor,.30,ink); roughnessFactor=mix(roughnessFactor,.95,dust*.6);')
          .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n normal=normalize(mix(normal,nonPerturbedNormal,max(wet*.88,ink*.5))); { vec2 g=vec2(dFdx(marks.b+marks.r*.6),dFdy(marks.b+marks.r*.6)); vec3 X=dFdx(-vViewPosition), Y=dFdy(-vViewPosition); normal=normalize(normal-(X*g.x/max(dot(X,X),1e-8)+Y*g.y/max(dot(Y,Y),1e-8))*.004); }')
      }
      sh.fragmentShader = f
    }
    m.customProgramCacheKey = () => 'tile' + top + !!t?.tex
    return cache[key] = m
  }
  lights() {
    const g = this.group, spot = (x, y, z, c, i) => { const l = new THREE.SpotLight(c, i, 30, .60, .55, 2); l.position.set(x, y, z); l.target.position.set(0, .5, 0); g.add(l, l.target); return l }
    this.key = spot(-4.6, 5.4, 6.6, '#ffd3a4', 1); this.fill = spot(4.6, 5.4, 6.6, '#ffd6ab', 1); this.rimL = spot(-4.6, 5.2, -7.6, '#9ec7ff', 1); this.rimR = spot(4.6, 5.2, -7.6, '#9ec7ff', 1)
    const s = this.key.shadow; this.key.castShadow = true; s.mapSize.setScalar(this.pipe.q.shadow); s.camera.near = 3; s.camera.far = 16; s.bias = -.00025; s.normalBias = .014; s.radius = 3.2
    const s2 = this.rimR.shadow; this.rimR.castShadow = this.pipe.q.shadow >= 1536; s2.mapSize.setScalar(1024); s2.camera.near = 3; s2.camera.far = 17; s2.bias = -.0003; s2.normalBias = .018; s2.radius = 4
    s.camera.near = .7; s2.camera.near = .7
    this.stageRig = [['key', V(-4.6, 5.4, 6.6), V(0, .5, 0), '#ffdcb4', 700], ['fill', V(4.6, 5.4, 6.6), V(0, .5, 0), '#ffdcb8', 330], ['rimL', V(-4.6, 5.2, -7.6), V(0, .5, 0), '#a9ceff', 330], ['rimR', V(4.6, 5.2, -7.6), V(0, .5, 0), '#a9ceff', 400]].map(([n, p, q, c, k]) => ({ n, p, q, c: new THREE.Color(c), k }))
    this.rigNow = this.stageRig.map(r => ({ n: r.n, p: r.p.clone(), q: r.q.clone(), c: r.c.clone(), k: r.k })); this.rigWant = this.stageRig; this.rigRate = 0; this.level = {}
    this.pt = [0, 1, 2].map(() => { const l = new THREE.PointLight('#fff', 0, 7, 2); g.add(l); return { l, t: 0, T: 1, i: 0, c: new THREE.Color() } })
  }
  /** Swing the four theatre spots to a workstation (or back to the stage). at: { p(f, l, u) }, look: colours and balance. */
  aim(at, look, rate = 0) {
    if (!at) this.rigWant = this.stageRig
    else { const L = { key: [2.5, -2.0, 3.3, '#ffd6ad', 74], fill: [2.7, 2.2, 2.0, '#ffd8b4', 16], rimL: [-1.9, -1.9, 2.9, '#a9ccff', 52], rimR: [-1.8, 1.9, 3.0, '#a9ccff', 58], ...look }; this.rigWant = ['key', 'fill', 'rimL', 'rimR'].map(n => ({ n, p: at.p(L[n][0], L[n][1], L[n][2]), q: at.p(0, 0, 1.15 + (at.lift || 0)), c: new THREE.Color(L[n][3]), k: L[n][4] * 2.1 })) }
    this.rigRate = rate; if (!rate) this.swing(1)
  }
  swing(k) { this.rigNow.forEach((r, i) => { const w = this.rigWant[i], l = this[r.n]; r.p.lerp(w.p, k); r.q.lerp(w.q, k); r.c.lerp(w.c, k); r.k = lerp(r.k, w.k, k); l.position.copy(r.p); l.target.position.copy(r.q); l.color.copy(r.c); this.level[r.n] = r.k }) }
  /** Dust in the light, projector beam, soft cones under the lamps. */
  air(atlas) {
    const n = 420, p = new Float32Array(n * 3), s = new Float32Array(n * 2), R = this.rand
    for (let i = 0; i < n; i++) { const a = R() * 6.28, d = Math.sqrt(R()) * 9; p.set([Math.cos(a) * d, R() * 4.4 - .6, Math.sin(a) * d], i * 3); s.set([R(), R()], i * 2) }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('s', new THREE.BufferAttribute(s, 2))
    this.motes = new THREE.Points(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { t: { value: 0 }, k: { value: .5 }, h: { value: 900 } },
      vertexShader: 'attribute vec2 s; varying float a; uniform float t, h; void main(){ vec3 p=position; p+=vec3(sin(t*.11+s.x*40.),sin(t*.07+s.y*31.)*.7,cos(t*.09+s.x*23.))*.6; p.y=mod(p.y+t*(.012+.02*s.y)+.6,4.6)-.6; vec4 m=viewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; float d=-m.z; a=(.35+.65*s.x)*smoothstep(.4,1.6,d)*(.6+.4*sin(t*.9+s.y*60.)); gl_PointSize=clamp(h*(.0035+.006*s.y*s.y)/d,1.,14.); }',
      fragmentShader: 'varying float a; uniform float k; void main(){ vec2 q=gl_PointCoord*2.-1.; float r=dot(q,q); if(r>1.) discard; gl_FragColor=vec4(vec3(1.,.78,.52)*a*k*(1.-r)*(1.-r),1.); }' })); this.motes.frustumCulled = false; this.group.add(this.motes)
    const [px, py, pz] = this.meta.projector, L = V(px, pz + .12, -py - .5), S = this.meta.screen, c = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([x, y]) => V(x * S.w / 2, S.z + y * S.h / 2, -S.y)), pos = [], uv = []
    for (let i = 0; i < 4; i++) { const a = c[i], b = c[(i + 1) % 4]; pos.push(...L.toArray(), ...a.toArray(), ...b.toArray()); uv.push(0, .5, 1, 0, 1, 1) }
    for (const k of [.2, .4, .6, .8]) { const a = c[0].clone().lerp(c[3], k), b = c[1].clone().lerp(c[2], k); pos.push(...L.toArray(), ...a.toArray(), ...b.toArray()); uv.push(0, .5, 1, 0, 1, 1); const d = c[0].clone().lerp(c[1], k), e = c[3].clone().lerp(c[2], k); pos.push(...L.toArray(), ...d.toArray(), ...e.toArray()); uv.push(0, .5, 1, 0, 1, 1) }
    const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); bg.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
    this.beam = new THREE.Mesh(bg, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { t: { value: 0 }, k: { value: 0 }, c: { value: new THREE.Color(1, .93, .8) } }, vertexShader: 'varying vec2 vUv; varying vec3 w; void main(){ vUv=uv; w=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }',
      fragmentShader: `varying vec2 vUv; varying vec3 w; uniform float t, k; uniform vec3 c; float h(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); } float n(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z); }
        void main(){ float s=n(w*vec3(1.6,2.4,.7)+vec3(t*.05,-t*.09,t*.04))*.7+n(w*4.+t*.12)*.4; float e=smoothstep(0.,.08,vUv.x)*(1./(1.+vUv.x*9.)); float d=smoothstep(.2,1.5,distance(cameraPosition,w)); gl_FragColor=vec4(c*k*s*e*d,1.); }` })); this.beam.frustumCulled = false; this.beam.renderOrder = 5; this.group.add(this.beam)
    // light cones
    this.cones = []
    const cone = (p, dir, r0, r1, len, col, k) => {
      const q = new THREE.CylinderGeometry(r0, r1, len, 40, 1, true); q.translate(0, -len / 2, 0)
      const m = new THREE.Mesh(q, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { k: { value: k }, c: { value: new THREE.Color(col) }, t: this.motes.material.uniforms.t }, vertexShader: 'varying vec2 vUv; varying vec3 vN, vV; void main(){ vUv=uv; vec4 m=modelViewMatrix*vec4(position,1.); vV=-m.xyz; vN=normalMatrix*normal; gl_Position=projectionMatrix*m; }', fragmentShader: 'varying vec2 vUv; varying vec3 vN, vV; uniform float k; uniform vec3 c; void main(){ float f=abs(dot(normalize(vN),normalize(vV))); f=f*f*(3.-2.*f); float a=smoothstep(0.,1.,vUv.y); float d=smoothstep(.4,2.2,length(vV)); gl_FragColor=vec4(c*k*f*a*a*d,1.); }' }))
      m.position.copy(p); m.quaternion.setFromUnitVectors(V(0, -1, 0), dir.normalize()); m.renderOrder = 4; this.group.add(m); const o = { m, k }; this.cones.push(o); return o
    }
    this.lampCones = this.meta.lamps.map(([x, y, z]) => cone(V(x, z + .1, -y), V(0, -1, 0), .16, 1.5, 3.2, '#ffc58a', .045))
    this.spotCones = [[-4.6, 5.4, 6.6, '#ffd3a4'], [4.6, 5.4, 6.6, '#ffd6ab'], [-4.6, 5.2, -7.6, '#8dbbff'], [4.6, 5.2, -7.6, '#8dbbff']].map(([x, y, z, c]) => cone(V(x, y, z), V(-x, .6 - y, -z), .2, 2.4, 6.5, c, .035))
  }
  /** Ease the whole room toward a lighting state. Values are multipliers on the lit look. */
  setMood(m, time = .8) { this.want = { house: 1, tint: [1, 1, 1], spots: 1, cones: 1, key: 1, fill: 1, rim: 1, sign: 1, bulbs: 1, chase: 0, beam: .012, glow: 1, env: 1, st_outlaw: 1, st_ronin: 1, st_hunter: 1, st_tempest: 1, ...m }; for (const k in this.mood || {}) if (!(k in this.want)) this.want[k] = 1; this.moodT = time; if (!time) { this.mood = structuredClone(this.want); this.apply() } }
  apply() {
    const m = this.mood, f = 1 + this.flick, put = (v, k) => v.set(m.tint[0] * k, m.tint[1] * k, m.tint[2] * k)
    for (const g in this.gains) put(this.gains[g], m.house * (m[g] ?? 1) * (g === 'stage' || g === 'scaffold' || g === 'lamps' || g === 'top' ? (.4 + .6 * m.spots * f) * (g === 'scaffold' ? 1.75 : g === 'stage' ? 1.3 : 1) : 1))
    const L = this.level; this.key.intensity = L.key * m.spots * m.key * f; this.fill.intensity = L.fill * m.spots * m.fill * f; this.rimL.intensity = L.rimL * m.spots * m.rim; this.rimR.intensity = L.rimR * m.spots * m.rim
    for (const [n, g] of Object.entries(this.glows)) g.u.k.value = (/sign/.test(n) ? m.sign : /marquee|string|mini/.test(n) ? m.bulbs : /spot|lamp/.test(n) ? Math.max(.04, m.spots) * f : /dusk/.test(n) ? m.house : m.glow) * (m['g_' + n] ?? 1)
    const ch = shared.calm.value < 1 ? 0 : m.chase; this.glows.marquee && (this.glows.marquee.u.chase.value = ch); this.glows.signbulb && (this.glows.signbulb.u.chase.value = ch)
    this.beam.material.uniforms.k.value = m.beam; this.motes.material.uniforms.k.value = .10 + .5 * Math.min(1, m.spots) + m.beam * .8
    const cn = m.cones ?? 1; this.lampCones.forEach(c => c.m.material.uniforms.k.value = c.k * m.spots * f * cn); this.spotCones.forEach(c => c.m.material.uniforms.k.value = c.k * m.spots * f * cn)
  }
  flash(pos, color, intensity, time = .16) { intensity *= shared.calm.value
    const p = this.pt.reduce((a, b) => (a.t / a.T * a.i < b.t / b.T * b.i ? a : b)); p.l.position.set(...pos); p.c.set(color); p.i = intensity; p.t = p.T = time; p.l.color.copy(p.c)
  }
  /** Shock through the building: lamps swing, bulbs dip. */
  jolt(x, z, power) {
    for (let i = 1; i <= 5; i++) { const s = this.spring['lamp_' + i], [lx, ly] = this.meta.lamps[i - 1], dx = lx - x, dz = -ly - z, d = Math.hypot(dx, dz) + .8; s.vx += dx / d * power * 1.4 / Math.sqrt(d); s.vz += dz / d * power * 1.4 / Math.sqrt(d) }
    this.flick = Math.min(this.flick, -.35 * power * shared.calm.value); this.turnV += power * .25
  }
  hitBag(dx, dz, p) { const s = this.spring.bag; s.vx += dx * p; s.vz += dz * p }
  update(dt, t) {
    this.t = t; if (this.rigRate) this.swing(1 - Math.exp(-this.rigRate * dt))
    if (this.moodT > 0) { const k = 1 - Math.exp(-dt * 3.2 / this.moodT); for (const n in this.want) if (n === 'tint') for (let i = 0; i < 3; i++) this.mood.tint[i] = lerp(this.mood.tint[i], this.want.tint[i], k); else this.mood[n] = lerp(this.mood[n] ?? this.want[n], this.want[n], k) }
    this.flick = this.flick * Math.exp(-dt * 9) * (this.flick < -.02 && this.rand() < .3 ? -.4 : 1)
    this.apply()
    for (const n in this.spring) { const s = this.spring[n], g = this.nodes[n]; if (!g) continue; const h = Math.min(dt, .033); s.vx += (-s.w * s.w * s.x - s.d * s.vx) * h; s.vz += (-s.w * s.w * s.z - s.d * s.vz) * h; s.x = clamp(s.x + s.vx * h, -.7, .7); s.z = clamp(s.z + s.vz * h, -.7, .7); g.rotation.set(-s.z, 0, s.x) }
    this.lampCones.forEach((c, i) => { const s = this.spring['lamp_' + (i + 1)]; c.m.rotation.set(-s.z, 0, s.x) })
    this.turnV = damp(this.turnV, .035, .8, dt); this.turn += this.turnV * dt; if (this.nodes.turntable) this.nodes.turntable.rotation.y = this.turn
    if (this.nodes.water_ring && this.ringSpin) this.nodes.water_ring.rotation.z += this.ringSpin * dt
    this.pt.forEach((p, i) => { p.t = Math.max(0, p.t - dt); const k = p.T ? (p.t / p.T) ** 2 : 0; p.l.intensity = p.i * k; flashes.pos.value[i].copy(p.l.position); flashes.col.value[i].set(p.c.r, p.c.g, p.c.b).multiplyScalar(p.i * k * .8) })
    for (const g of Object.values(this.glows)) g.u.t.value = t
    this.motes.material.uniforms.t.value = t; this.motes.material.uniforms.h.value = this.pipe.H; this.beam.material.uniforms.t.value = t
    this.boards.flush(dt)
  }
  quality(q) { this.key.shadow.mapSize.setScalar(q.shadow); this.key.shadow.map?.dispose(); this.key.shadow.map = null; this.rimR.castShadow = q.shadow >= 1536 }
}
