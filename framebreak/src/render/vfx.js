// Effects, one language per medium: clay lumps and dust, ink splats and strokes, sparks and plate shards, water that bends the picture behind it.
import * as THREE from 'three'
import { shared } from './materials.js'
import { FLOOR_Y, STAGE_R } from './arena.js'
import { clamp, lerp, rng, smooth } from '../core/math.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), R = rng(77), { sin, cos, PI, hypot, max, min } = Math
export const SPR = { splat: 0, brush: 8, smoke: 12, streak: 20, glow: 21, ring: 22, glint: 23, drop: 24, chip: 28, crown: 32, crack: 36, wet: 37, shadow: 38, dust: 39 }
export const HUE = { clay: [.50, .245, .145], dust: [.62, .47, .36], ink: [.010, .009, .013], crimson: [.42, .012, .02], spark: [1.0, .52, .16], hot: [1.0, .80, .46], water: [.55, .84, .95], foam: [.82, .95, 1.0], steam: [.78, .76, .74], paper: [.86, .80, .68] }
const ground = (x, z) => hypot(x, z) < STAGE_R + .25 ? 0 : FLOOR_Y
const _a = V(), _b = V(), _c = V(), _d = V(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4()

/** Camera-facing sprites. Premultiplied alpha lets smoke, ink and light share one draw call. */
class Sprites {
  constructor(atlas, n) {
    this.n = n; this.live = []; this.free = []
    const g = this.g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute([-.5, -.5, 0, .5, -.5, 0, .5, .5, 0, -.5, .5, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3])
    const A = (k, s) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * s), s); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a.array }
    this.ip = A('ip', 4); this.iv = A('iv', 4); this.ic = A('ic', 4); this.ix = A('ix', 4)
    this.mesh = new THREE.Mesh(g, new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendEquation: THREE.AddEquation, toneMapped: false,
      uniforms: { a: { value: atlas }, uPrev: shared.prev, uRes: shared.res, calm: shared.calm, amb: { value: V(.55, .47, .40) }, key: { value: V(1.5, 1.2, .9) } },
      vertexShader: `attribute vec4 ip, iv, ic, ix; varying vec2 vUv, vC; varying vec4 vCol; varying float vMode, vAge; 
        void main(){ vUv=position.xy+.5; vC=vec2(mod(ix.y+.5,8.)-.5, floor((ix.y+.5)/8.)); vCol=ic; vMode=ix.z; vAge=ix.w;
          vec4 m=viewMatrix*vec4(ip.xyz,1.); vec2 q=position.xy*ip.w; float st=iv.w;
          if(st>0.){ vec3 v=mat3(viewMatrix)*iv.xyz; float l=length(v.xy); vec2 d=l>1e-4?v.xy/l:vec2(1.,0.); q=d*position.x*(ip.w+l*st)+vec2(-d.y,d.x)*position.y*ip.w; }
          else { float c=cos(ix.x), s=sin(ix.x); q=mat2(c,s,-s,c)*q; }
          m.xy+=q; gl_Position=projectionMatrix*m; }`,
      fragmentShader: `varying vec2 vUv, vC; varying vec4 vCol; varying float vMode, vAge; uniform sampler2D a, uPrev; uniform vec2 uRes; uniform vec3 amb, key; uniform float calm;
        void main(){ float t=texture2D(a,(vC+vec2(vUv.x,1.-vUv.y))/8.).a; vec2 q=vUv*2.-1.;
          if(vMode<.5){ t*=smoothstep(1.05,.55,dot(q,q)); float e=t*vCol.a; vec3 L=amb+key*(.35+.65*smoothstep(-1.,1.,q.y-q.x*.4)); gl_FragColor=vec4(vCol.rgb*L*e,e); }          // dust, steam
          else if(vMode<1.5) gl_FragColor=vec4(min(vCol.rgb,vec3(.6+9.*calm))*t*vCol.a*mix(.45,1.,calm),0.);                                                                                                         // light
          else if(vMode<2.5){ float e=smoothstep(vAge*.75,vAge*.75+.22,t)*vCol.a; gl_FragColor=vec4(vCol.rgb*e,e); }                                                          // wet ink, eroding
          else { vec2 o=q*t*.05; vec3 bg=texture2D(uPrev,gl_FragCoord.xy/uRes+o).rgb; float e=smoothstep(.05,.35,t)*vCol.a; gl_FragColor=vec4((bg*vec3(.72,.92,1.)*.9+vCol.rgb*(t*t*.9+smoothstep(.75,1.,t)*1.6))*e,e); } // droplets
        }` }))
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 8
  }
  add(o) {
    if (this.live.length >= this.n) { let k = 0, w = 0; for (let i = 0; i < this.live.length; i += 3) { const p = this.live[i], q = p.t / p.life; if (q > w) { w = q; k = i } } this.live.splice(k, 1) }
    this.live.push(Object.assign({ x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, s: .1, s1: null, life: .5, t: 0, spr: 21, rot: R() * 6.28, spin: 0, c: [1, 1, 1], a: 1, mode: 0, g: 0, drag: 0, st: 0, floor: null, stamp: null, delay: 0, grow: 1, fadeIn: 0 }, o))
  }
  update(dt, vfx) {
    const L = this.live; let k = 0
    for (let i = 0; i < L.length; i++) {
      const p = L[i]
      if (p.delay > 0) { p.delay -= dt; L[k++] = p; continue }
      p.t += dt; if (p.t >= p.life) continue
      const d = Math.exp(-p.drag * dt); p.vx *= d; p.vy = p.vy * d - p.g * dt; p.vz *= d
      p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt; p.rot += p.spin * dt
      if (p.floor) { const h = ground(p.x, p.z) + .01; if (p.y < h && p.vy < 0) { if (p.stamp && h > -.5) vfx.arena?.boards.stamp(p.stamp[0], p.x, p.z, p.stamp[1] * (.7 + R() * .6), p.stamp[2] + Math.floor(R() * p.stamp[3]), p.stamp[4] ?? .8); if (p.floor === 'die') continue; p.y = h; p.vy *= -.35; p.vx *= .6; p.vz *= .6 } }
      L[k++] = p
    }
    L.length = k
    let n = 0
    for (const p of L) {
      if (p.delay > 0 || n >= this.n) continue
      const q = p.t / p.life, j = n * 4, s = p.s1 === null ? p.s : lerp(p.s, p.s1, 1 - (1 - q) ** 2), a = p.a * (p.fadeIn ? min(1, q / p.fadeIn) : 1) * (p.mode === 2 ? min(1, (1 - q) * 4) : (1 - q) ** (p.pow || 1))
      this.ip[j] = p.x; this.ip[j + 1] = p.y; this.ip[j + 2] = p.z; this.ip[j + 3] = s
      this.iv[j] = p.vx; this.iv[j + 1] = p.vy; this.iv[j + 2] = p.vz; this.iv[j + 3] = p.st
      this.ic[j] = p.c[0]; this.ic[j + 1] = p.c[1]; this.ic[j + 2] = p.c[2]; this.ic[j + 3] = a
      this.ix[j] = p.rot; this.ix[j + 1] = p.spr; this.ix[j + 2] = p.mode; this.ix[j + 3] = q; n++
    }
    this.g.instanceCount = n; this.mesh.visible = n > 0
    if (n) for (const k of ['ip', 'iv', 'ic', 'ix']) { const a = this.g.attributes[k]; a.clearUpdateRanges(); a.addUpdateRange(0, n * 4); a.needsUpdate = true }
  }
}

/** Tumbling solids: clay lumps, bolts and shards, splinters. */
class Debris {
  constructor(geo, mat, n) { this.mesh = new THREE.InstancedMesh(geo, mat, n); this.mesh.castShadow = true; this.mesh.frustumCulled = false; this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); this.n = n; this.p = []; this.mesh.count = 0; this.col = new THREE.Color() }
  add(x, y, z, vx, vy, vz, s, color, life = 3.5) { if (this.p.length >= this.n) this.p.shift(); this.p.push({ x, y, z, vx, vy, vz, s, sx: .7 + R() * .6, sy: .6 + R() * .6, q: new THREE.Quaternion().setFromEuler(new THREE.Euler(R() * 6, R() * 6, R() * 6)), w: V(R.gauss(), R.gauss(), R.gauss()).multiplyScalar(9), t: 0, life, c: color, hits: 0 }) }
  update(dt, vfx, stampKind) {
    let k = 0
    for (const p of this.p) {
      p.t += dt; if (p.t > p.life) continue
      p.vy -= 16 * dt; p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt
      const h = ground(p.x, p.z) + p.s * .32
      if (p.y < h && p.vy < 0) { p.y = h; if (!p.hits++ && h > -.5 && stampKind) vfx.arena?.boards.stamp(stampKind, p.x, p.z, p.s * 3.2, SPR.wet, .34); p.vy *= p.vy < -1.2 ? -.34 : 0; p.vx *= .62; p.vz *= .62; p.w.multiplyScalar(.5) }
      const l = p.w.length(); if (l > .01) p.q.premultiply(_q.setFromAxisAngle(_a.copy(p.w).divideScalar(l), l * dt))
      const s = p.s * min(1, (p.life - p.t) * 3)
      this.mesh.setMatrixAt(k, _m.compose(_b.set(p.x, p.y, p.z), p.q, _c.set(s * p.sx, s * p.sy, s))); this.mesh.setColorAt(k, this.col.setRGB(...p.c)); this.p[k++] = p
    }
    this.p.length = k; this.mesh.count = k; this.mesh.visible = k > 0
    if (k) { this.mesh.instanceMatrix.needsUpdate = true; this.mesh.instanceColor.needsUpdate = true }
  }
}

const RIB_V = 'attribute vec2 uv2; varying vec2 vUv; varying vec2 vA; varying vec3 vW; void main(){ vUv=uv; vA=uv2; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }'
const RIB_F = {                                            // the brush scan is pointed at both ends, so a stroke longer than one scan runs back and forth through its middle
  ink: `float x=vUv.x*rep; if(x>.9) x=.05+.85*abs(fract((x-.9)/1.7)*2.-1.); float t=texture2D(rib,vec2(x,vUv.y)).r; float e=smoothstep(0.,.10,vUv.y)*smoothstep(1.,.86,vUv.y); float th=.30*(1.-vUv.y)+vA.x*.80; float k=smoothstep(th,th+.20,t*e+.12*vUv.y*e)*vA.y; vec3 c=mix(vec3(.008,.007,.010),tint,smoothstep(.72,.98,vUv.y)*(1.-vA.x)*.9); gl_FragColor=vec4(c*k,k);`,
  steel: `float e=pow(vUv.y,5.)*1.2+.10*texture2D(rib,vec2(vUv.x*rep,vUv.y)).g*vUv.y; float k=e*(1.-vA.x)*(1.-vA.x)*vA.y; gl_FragColor=vec4(mix(tint,vec3(1.,.9,.7),pow(vUv.y,9.))*k*2.4,k*.05);`,
  clay: `float t=texture2D(rib,vec2(vUv.x*rep*.5,vUv.y)).r; float e=smoothstep(0.,.3,vUv.y)*smoothstep(1.,.7,vUv.y); float k=e*smoothstep(vA.x*.9,vA.x*.9+.35,t*.7+.3)*vA.y*.62; gl_FragColor=vec4(tint*(.6+.5*t)*k,k);`,
  water: `vec2 u=vec2(vUv.x*rep-time*flow,vUv.y); float t=texture2D(rib,u).g; float t2=texture2D(rib,u*vec2(1.7,1.)+vec2(time*.31,.0)).g; float e=smoothstep(0.,.16,vUv.y)*smoothstep(1.,.84,vUv.y); float body=sqrt(max(0.,1.-pow(vUv.y*2.-1.,2.)));
      vec2 g=vec2(dFdx(t+t2),dFdy(t+t2)); vec2 o=vec2((vUv.y-.5)*.05)+clamp(g,-.4,.4)*.10; vec3 bg=texture2D(uPrev,gl_FragCoord.xy/uRes+o).rgb; float edge=smoothstep(.55,.98,abs(vUv.y*2.-1.));
      float sp=pow(clamp(t*.6+t2*.6,0.,1.),6.)*1.6; vec3 c=bg*mix(vec3(.62,.88,.96),vec3(.30,.66,.80),body)+tint*(.05+.30*edge+sp*.95)+vec3(.02,.07,.09)*body; float k=e*vA.y*smoothstep(1.,.75,vA.x+(.35-t*.35)*vA.x); gl_FragColor=vec4(c*k,k*.96);`
}
export function ribbonMaterial(kind, tex, tint = [1, 1, 1], rep = 1, flow = 1.2) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: { rib: { value: tex }, tint: { value: V(...tint) }, rep: { value: rep }, flow: { value: flow }, time: shared.time, uPrev: shared.prev, uRes: shared.res }, vertexShader: RIB_V,
    fragmentShader: `varying vec2 vUv, vA; varying vec3 vW; uniform sampler2D rib, uPrev; uniform vec3 tint; uniform float rep, flow, time; uniform vec2 uRes; void main(){ ${RIB_F[kind]} }` })
}
/** Triangle strip whose rows are rewritten every frame. */
class Strip {
  constructor(rows, mat) {
    this.rows = rows; const g = this.g = new THREE.BufferGeometry(), I = []
    for (const [k, s] of [['position', 3], ['uv', 2], ['uv2', 2]]) { const a = new THREE.BufferAttribute(new Float32Array(rows * 2 * s), s); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); this[k] = a.array }
    for (let i = 0; i < rows - 1; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2)
    g.setIndex(I); this.mesh = new THREE.Mesh(g, mat); this.mesh.frustumCulled = false; this.mesh.renderOrder = 7; this.mesh.visible = false
  }
  row(i, a, b, u, age, alpha) { const p = this.position, q = i * 6, w = i * 4; p[q] = a.x; p[q + 1] = a.y; p[q + 2] = a.z; p[q + 3] = b.x; p[q + 4] = b.y; p[q + 5] = b.z; this.uv[w] = u; this.uv[w + 1] = 0; this.uv[w + 2] = u; this.uv[w + 3] = 1; this.uv2[w] = this.uv2[w + 2] = age; this.uv2[w + 1] = this.uv2[w + 3] = alpha }
  done(n) { this.mesh.visible = n > 1; this.g.setDrawRange(0, max(0, n - 1) * 6); if (n > 1) for (const k of ['position', 'uv', 'uv2']) this.g.attributes[k].needsUpdate = true }
}
const cr = (a, b, c, d, t, o) => { const t2 = t * t, t3 = t2 * t; for (const k of ['x', 'y', 'z']) o[k] = .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t2 + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t3); return o }

/** Swept surface left by a blade or a fist. */
export class Trail {
  constructor(vfx, kind, tint, life = .2, rep = 1) { this.life = life; this.kind = kind; this.s = []; this.strip = new Strip(150, ribbonMaterial(kind, vfx.ribbon, tint, rep)); vfx.group.add(this.strip.mesh); this.u = 0; this.gap = true }
  push(a, b, on) {
    if (!on) { this.gap = true; return }
    const l = this.s[this.s.length - 1]
    if (l && !this.gap) { const d = l.b.distanceTo(b); if (d < .004) { l.t = 0; return } if (d > 1.9) this.gap = true; else this.u += d }
    this.s.push({ a: a.clone(), b: b.clone(), t: 0, u: this.u, cut: this.gap }); this.gap = false; if (this.s.length > 40) this.s.shift()
  }
  clear() { this.s.length = 0; this.gap = true }
  update(dt) {
    const S = this.s; for (const p of S) p.t += dt; while (S.length && S[0].t > this.life) S.shift()
    if (this.hold) return                                                        // the blade it follows is a held drawing
    let n = 0
    for (let i = 1; i < S.length; i++) {
      if (S[i].cut) { if (n && n < 148) { this.strip.row(n++, S[i - 1].b, S[i - 1].b, 0, 1, 0); this.strip.row(n++, S[i].b, S[i].b, 0, 1, 0) } continue }
      const p0 = S[max(0, i - (S[i - 1].cut ? 1 : 2))], p1 = S[i - 1], p2 = S[i], p3 = S[i + 1] && !S[i + 1].cut ? S[i + 1] : p2, K = 4
      for (let k = i > 1 && !S[i - 1].cut ? 1 : 0; k <= K && n < 148; k++) { const t = k / K, age = lerp(p1.t, p2.t, t) / this.life; this.strip.row(n++, cr(p0.a, p1.a, p2.a, p3.a, t, _a), cr(p0.b, p1.b, p2.b, p3.b, t, _b), lerp(p1.u, p2.u, t), age, smooth(0, .12, 1 - age)) }
    }
    this.strip.done(n)
  }
}

/** A single authored brush stroke that paints itself, then dries away. */
class Stroke {
  constructor(vfx, kind, tint) { this.strip = new Strip(40, ribbonMaterial(kind, vfx.ribbon, tint, .55)); this.strip.mesh.renderOrder = 9; vfx.group.add(this.strip.mesh); this.on = false }
  start(pts, width, draw, life, face) { this.pts = pts; this.w = width; this.draw = draw; this.life = life; this.t = 0; this.on = true; this.face = face }
  update(dt, cam) {
    if (!this.on) return
    this.t += dt; if (this.t > this.life) { this.on = false; this.strip.done(0); return }
    const head = min(1, this.t / this.draw), age = clamp((this.t - this.draw) / (this.life - this.draw)), N = 39, [a, b, c, d] = this.pts; let n = 0
    for (let i = 0; i <= N; i++) {
      const u = i / N * head, v = 1 - u, P = (o, u) => { const v = 1 - u; return o.set(0, 0, 0).addScaledVector(a, v * v * v).addScaledVector(b, 3 * v * v * u).addScaledVector(c, 3 * v * u * u).addScaledVector(d, u * u * u) }
      P(_a, u); P(_b, min(1, u + .01)); _c.copy(_b).sub(P(_b, max(0, u - .01))).normalize(); _d.copy(cam).sub(_a).normalize().cross(_c).normalize()
      const w = this.w * (.25 + .75 * smooth(0, .22, u)) * (1 - .8 * smooth(.62, 1, u)) * .5; _b.copy(_a).addScaledVector(_d, w); _a.addScaledVector(_d, -w); this.strip.row(n++, _a, _b, u * 1.6, age, 1)
    }
    this.strip.done(n)
  }
}

/** A loose rope of water pinned to both palms: it drifts behind the shoulders and is dragged into every strike. */
export class WaterScarf {
  constructor(vfx, n = 30) { this.n = n; this.p = Array.from({ length: n }, () => V()); this.o = Array.from({ length: n }, () => V()); this.strip = new Strip(n * 3, ribbonMaterial('water', vfx.ribbon, HUE.foam, .9, .9)); vfx.group.add(this.strip.mesh); this.fresh = true; this.amt = 1; this.len = 2.1 }
  update(dt, t, L, Rr, back, yaw, amt, cam, hold) {
    this.amt = lerp(this.amt, amt, 1 - Math.exp(-6 * dt)); const { p, o, n } = this, h = min(dt, .03)
    const goal = (i, out) => { const u = i / (n - 1), a = PI * u; out.lerpVectors(L, Rr, u); const k = sin(a); out.x += (back.x - out.x) * k * .92 + sin(t * 1.7 + u * 9) * .10 * k; out.z += (back.z - out.z) * k * .92 + cos(t * 1.4 + u * 8) * .10 * k; out.y = lerp(out.y, back.y + sin(t * 1.15 + u * 7) * .16 + .10 * sin(t * 2.1 + u * 15), k * .85); return out }
    if (this.fresh || p[0].distanceTo(L) > 1.6) { for (let i = 0; i < n; i++) { goal(i, p[i]); o[i].copy(p[i]) } this.fresh = false }
    for (let i = 1; i < n - 1; i++) { _a.copy(p[i]); const d = Math.pow(.90, h * 60); p[i].x += (p[i].x - o[i].x) * d; p[i].y += (p[i].y - o[i].y) * d - 1.1 * h * h; p[i].z += (p[i].z - o[i].z) * d; o[i].copy(_a); goal(i, _b); p[i].lerp(_b, 1 - Math.pow(.945, h * 60)) }
    p[0].copy(L); p[n - 1].copy(Rr); const seg = this.len / (n - 1)
    for (let k = 0; k < 4; k++) for (let i = 1; i < n; i++) { _a.copy(p[i]).sub(p[i - 1]); const l = _a.length() || 1e-6, e = l > seg * 1.35 ? (l - seg * 1.35) / l * .5 : 0; if (e) { if (i > 1) p[i - 1].addScaledVector(_a, e); if (i < n - 1) p[i].addScaledVector(_a, -e) } }
    if (hold) return
    let r = 0
    for (let i = 0; i < n - 1; i++) for (let k = 0; k < 3 && r < n * 3 - 1; k++) {
      const u = (i + k / 3) / (n - 1), P = j => p[clamp(j, 0, n - 1)]; cr(P(i - 1), P(i), P(i + 1), P(i + 2), k / 3, _a); cr(P(i - 1), P(i), P(i + 1), P(i + 2), min(1, k / 3 + .1), _b)
      _c.copy(_b).sub(_a).normalize(); _d.copy(cam).sub(_a).normalize().cross(_c).normalize(); const w = (.018 + .050 * sin(PI * u) * (1 + .35 * sin(u * 21 - t * 5))) * (.35 + .65 * this.amt); _b.copy(_a).addScaledVector(_d, w); _a.addScaledVector(_d, -w); this.strip.row(r++, _a, _b, u * 2.2, .0, this.amt > .04 ? .95 : 0)
    }
    this.strip.done(this.amt > .03 ? r : 0)
  }
  hide() { this.strip.done(0); this.fresh = true }
}

export class VFX {
  constructor(scene, atlas, ribbon, quality = 1) {
    this.group = new THREE.Group(); scene.add(this.group); this.atlas = atlas; this.ribbon = ribbon; this.k = quality; this.cam = V(); this.t = 0
    ribbon.wrapS = THREE.RepeatWrapping; ribbon.wrapT = THREE.ClampToEdgeWrapping
    this.spr = new Sprites(atlas, 1500); this.group.add(this.spr.mesh)
    const lump = new THREE.IcosahedronGeometry(.5, 2), P = lump.attributes.position; for (let i = 0; i < P.count; i++) { _a.fromBufferAttribute(P, i); const n = 1 + .22 * sin(_a.x * 9 + 1) * cos(_a.y * 8) + .14 * sin(_a.z * 17 + _a.x * 11); _a.multiplyScalar(n); P.setXYZ(i, _a.x, _a.y * .8, _a.z) } lump.computeVertexNormals()
    this.clay = new Debris(lump, new THREE.MeshStandardMaterial({ roughness: .62, metalness: 0 }), 110)
    const shard = new THREE.BoxGeometry(1, .16, .62, 2, 1, 2), Q = shard.attributes.position; for (let i = 0; i < Q.count; i++) Q.setY(i, Q.getY(i) + .22 * Q.getX(i) ** 2 + .12 * sin(Q.getZ(i) * 5)); shard.computeVertexNormals()
    this.metal = new Debris(shard, new THREE.MeshStandardMaterial({ roughness: .38, metalness: .75 }), 90)
    this.group.add(this.clay.mesh, this.metal.mesh)
    this.strokes = { ink: Array.from({ length: 8 }, () => new Stroke(this, 'ink', HUE.crimson)), steel: Array.from({ length: 6 }, () => new Stroke(this, 'steel', [1, .42, .1])), water: Array.from({ length: 5 }, () => new Stroke(this, 'water', HUE.foam)) }; this.si = {}
    this.trails = new Set(); this.proj = new Map()
    this.shadowMat = new THREE.MeshBasicMaterial({ map: null, transparent: true, depthWrite: false })
  }
  // -- primitives ----------------------------------------------------------------------------------------------
  add(o) { this.spr.add(o) }
  many(n, f) { n = Math.max(1, Math.round(n * this.k)); for (let i = 0; i < n; i++) this.spr.add(f(i, i / n)) }
  stroke(kind, pts, width, draw = .07, life = .5) { const L = this.strokes[kind], i = this.si[kind] = ((this.si[kind] ?? -1) + 1) % L.length; L[i].start(pts, width, draw, life) }
  /** Brush stroke across `pos`, along dir in the picture plane. */
  slash(kind, pos, dir, len, width, life = .45, bend = .25, draw = .06) {
    const p = V(...pos), d = V(...dir).normalize(), n = _d.copy(this.cam).sub(p).normalize().cross(d).normalize().clone(), a = p.clone().addScaledVector(d, -len * .5), e = p.clone().addScaledVector(d, len * .5)
    this.stroke(kind, [a, a.clone().addScaledVector(d, len * .3).addScaledVector(n, len * bend), e.clone().addScaledVector(d, -len * .3).addScaledVector(n, len * bend), e], width, draw, life)
  }
  light(pos, c, i, t) { this.arena?.flash(pos, c, i, t) }
  ringDust(x, y, z, r, k = 1, c = HUE.dust) { this.many(16 * k, i => { const a = R() * 6.28, v = r * (2.2 + R() * 2); return { x: x + cos(a) * .15, y: y + .05, z: z + sin(a) * .15, vx: cos(a) * v, vy: .25 + R() * .7, vz: sin(a) * v, s: .16, s1: .75 * r + R() * .4, life: .55 + R() * .5, spr: SPR.smoke + (i & 7), c, a: .42, drag: 4.5, spin: R.gauss() * .8 } }) }
  // -- materials hit by something ----------------------------------------------------------------------------------
  /** What the struck body gives off. */
  shed(medium, pos, dir, p) {
    const [x, y, z] = pos, [dx, dy, dz] = dir
    if (medium === 'clay') {
      const n = Math.round((3 + 12 * p) * this.k); for (let i = 0; i < n; i++) this.clay.add(x, y, z, dx * (1 + R() * 4 * p) + R.gauss() * 1.3, 1.2 + R() * 3.6 * p + R(), dz * (1 + R() * 4 * p) + R.gauss() * 1.3, .018 + R() * R() * .075 * (0.6 + p), i % 4 ? HUE.clay : [.30, .10, .07], 2.6 + R() * 2)
      this.many(5 + 9 * p, i => ({ x, y, z, vx: dx * 2.4 * R() + R.gauss() * .8, vy: .3 + R(), vz: dz * 2.4 * R() + R.gauss() * .8, s: .10, s1: .34 + .5 * p * R(), life: .38 + R() * .4, spr: SPR.smoke + (i & 7), c: HUE.clay, a: .5, drag: 4 }))
    } else if (medium === 'ink') {
      this.many(1 + 2 * p, () => ({ x: x + R.gauss() * .04, y: y + R.gauss() * .05, z, vx: dx * .9, vy: .1, vz: dz * .9, s: .16, s1: .50 + .7 * p, life: .30 + .16 * R(), spr: Math.floor(R() * 8), c: HUE.ink, mode: 2, drag: 6 }))
      this.many(9 + 26 * p, i => ({ x, y, z, vx: dx * (1.4 + R() * 5 * p) + R.gauss() * 1.4, vy: .8 + R() * 3.4 * p, vz: dz * (1.4 + R() * 5 * p) + R.gauss() * 1.4, s: .018 + R() * R() * .06, life: 1.1, spr: SPR.glow, c: i % 6 ? HUE.ink : HUE.crimson, mode: 2, g: 14, st: .012, floor: 'die', stamp: ['ink', .20, 0, 8, .95] }))
    } else if (medium === 'steel') {
      this.many(12 + 34 * p, i => { const v = 2 + R() * 8 * (0.5 + p); const a = R() * 6.28, e = R() * 1.1; return { x, y, z, vx: dx * v * .7 + cos(a) * v * .5 * e, vy: R() * v * .55 + .4, vz: dz * v * .7 + sin(a) * v * .5 * e, s: .010 + R() * .010, life: .22 + R() * .5, spr: SPR.streak, c: i % 3 ? HUE.spark.map(q => q * 7) : HUE.hot.map(q => q * 9), mode: 1, g: 11, drag: 1.2, st: .022, floor: 'bounce', pow: .6 } })
      const n = Math.round((1 + 6 * p) * this.k); for (let i = 0; i < n; i++) this.metal.add(x, y, z, dx * (1 + R() * 4 * p) + R.gauss() * 1.6, 1.5 + R() * 3.4, dz * (1 + R() * 4 * p) + R.gauss() * 1.6, .018 + R() * .040, i % 3 ? [.62, .58, .50] : [.62, .15, .04], 2.4 + R() * 1.5)
      this.add({ x, y, z, s: .3, s1: .9, life: .4, spr: SPR.smoke + 2, c: [.25, .24, .24], a: .4, vy: .5 })
    } else {
      this.many(1 + 1.6 * p, () => ({ x, y, z, vx: dx * .8, vz: dz * .8, s: .18, s1: .55 + .7 * p, life: .22 + R() * .12, spr: SPR.crown + Math.floor(R() * 4), rot: Math.atan2(dy + .5, dx) + R.gauss() * .6 - PI / 2, c: HUE.foam, mode: 3 }))
      this.many(12 + 30 * p, i => ({ x, y, z, vx: dx * (1 + R() * 5 * p) + R.gauss() * 1.5, vy: 1 + R() * 3.8 * p, vz: dz * (1 + R() * 5 * p) + R.gauss() * 1.5, s: .02 + R() * R() * .07, life: 1.2, spr: SPR.drop + (i & 3), c: HUE.foam, mode: 3, g: 13, st: .010, floor: 'die', stamp: i % 3 ? null : ['water', .24, SPR.wet, 1, .7] }))
    }
  }
  /** What the striking tool leaves at the exact point of contact. */
  contact(fx, pos, dir, p, heavy, up = 0) {
    const [x, y, z] = pos, d = [dir[0], up, dir[2]]
    if (fx === 'clay') {
      this.add({ x, y, z, s: .12, s1: .55 + .75 * p, life: .13 + .05 * p, spr: SPR.ring, c: [1.4, 1.1, .8], a: .75, mode: 1 }); this.many(3 + 5 * p, i => ({ x, y, z, vx: R.gauss() * 1.6, vy: R.gauss() * 1.4, vz: R.gauss() * 1.6, s: .10, s1: .45, life: .28, spr: SPR.smoke + (i & 7), c: HUE.dust, a: .5, drag: 5 })); this.light(pos, '#ffb27a', 10 + 26 * p, .12)
    } else if (fx === 'ink') {
      const a = R() * .8 - .4; this.slash('ink', pos, [d[0] * cos(a), sin(a) + (heavy ? -.9 : .15) * (R() < .5 ? 1 : -1), d[2] * cos(a)], .75 + 1.1 * p, .10 + .20 * p, .32 + .22 * p, .18); this.shed('ink', pos, dir, p * .55); this.light(pos, '#ff5a4a', 5 + 9 * p, .10)
    } else if (fx === 'spark') {
      this.shed('steel', pos, dir, p * .5); const a = R() * 1.6 - .8; this.slash('steel', pos, [d[0] * cos(a), sin(a), d[2] * cos(a)], .8 + 1.0 * p, .035 + .05 * p, .20, .10); this.add({ x, y, z, s: .22 + .5 * p, life: .08, spr: SPR.glow, c: [6, 3.4, 1.4], mode: 1 }); this.light(pos, '#ff9d4a', 16 + 34 * p, .12)
    } else {
      this.shed('water', pos, dir, p * .8); this.add({ x, y, z, s: .1, s1: .7 + .9 * p, life: .16, spr: SPR.ring, c: [.6, 1.0, 1.15], a: .8, mode: 1 }); this.light(pos, '#79d4ff', 9 + 20 * p, .14)
    }
    if (heavy) this.add({ x, y, z, s: .55 + .8 * p, s1: .2, life: .085, spr: SPR.glint, rot: R() * .8, c: fx === 'ink' ? [2.2, .7, .6] : fx === 'water' ? [1.6, 2.6, 3] : [3.2, 2.3, 1.3], a: .9, mode: 1 })
  }
  block(fx, pos, dir, p) { const [x, y, z] = pos; this.add({ x, y, z, s: .10, s1: .42 + .4 * p, life: .12, spr: SPR.ring, c: [1.0, .95, .85], a: .6, mode: 1 }); this.many(6, () => ({ x, y, z, vx: -dir[0] * 2 + R.gauss() * 1.6, vy: R() * 2, vz: -dir[2] * 2 + R.gauss() * 1.6, s: .010, life: .25, spr: SPR.streak, c: fx === 'water' ? [1, 1.8, 2.2] : [3, 2.2, 1.4], mode: 1, g: 6, st: .02 })); this.many(3, i => ({ x, y, z, s: .1, s1: .35, life: .25, spr: SPR.smoke + i, c: HUE.dust, a: .35, vy: .4 })) }
  parry(pos) { const [x, y, z] = pos; this.add({ x, y, z, s: .15, s1: 1.5, life: .28, spr: SPR.ring, c: [2.2, 2.0, 1.6], a: 1, mode: 1 }); this.add({ x, y, z, s: 1.4, s1: .5, life: .16, spr: SPR.glint, rot: .4, c: [4, 3.6, 2.8], mode: 1 }); this.many(26, () => { const a = R() * 6.28, v = 3 + R() * 5; return { x, y, z, vx: cos(a) * v, vy: sin(a) * v, vz: R.gauss() * 1.5, s: .012, life: .34, spr: SPR.streak, c: [5, 4, 2.6], mode: 1, drag: 3, st: .03 } }); this.light(pos, '#fff0d0', 46, .2) }
  slam(x, z, p, medium) {
    this.ringDust(x, 0, z, .8 + p, 1 + p); this.arena?.boards.stamp('scorch', x, z, 1.0 + p * .9, SPR.crack, .55 + .4 * p); this.arena?.boards.stamp('clay', x, z, 1.4 + p, SPR.dust, .4)
    if (medium === 'water') { this.many(4, i => ({ x: x + R.gauss() * .1, y: .25, z: z + R.gauss() * .1, s: .3, s1: 1.2 + p, life: .30, spr: SPR.crown + i, rot: R.gauss() * .15, c: HUE.foam, mode: 3 })); this.shed('water', [x, .1, z], [0, 1, 0], p); this.arena?.boards.stamp('water', x, z, 1.9 + p, SPR.wet, .95) }
    if (medium === 'ink') { this.arena?.boards.stamp('ink', x, z, 1.3 + p, Math.floor(R() * 8), 1); this.shed('ink', [x, .1, z], [0, 1, 0], p) }
    if (medium === 'clay') { const n = 10 + 16 * p; for (let i = 0; i < n; i++) { const a = R() * 6.28, v = 1.4 + R() * 3; this.clay.add(x + cos(a) * .2, .1, z + sin(a) * .2, cos(a) * v, 2 + R() * 3.5 * p, sin(a) * v, .02 + R() * R() * .08, HUE.clay) } }
    if (medium === 'steel') this.shed('steel', [x, .08, z], [0, .6, 0], p)
  }
  step(x, z, medium, run) { this.many(run ? 4 : 2, i => ({ x: x + R.gauss() * .05, y: .03, z: z + R.gauss() * .05, vx: R.gauss() * .4, vy: .15 + R() * .25, vz: R.gauss() * .4, s: .08, s1: .30 + (run ? .2 : 0), life: .4, spr: SPR.smoke + (i & 7), c: HUE.dust, a: run ? .32 : .18, drag: 3 })); if (medium === 'water' && R() < .5) this.arena?.boards.stamp('water', x, z, .34, SPR.wet, .45) }
  steam(pos, dir, n = 8, p = 1) { this.many(n, i => ({ x: pos[0], y: pos[1], z: pos[2], vx: dir[0] * (1.2 + R() * 2.2) * p + R.gauss() * .3, vy: dir[1] * 2 + .3 + R() * .5, vz: dir[2] * (1.2 + R() * 2.2) * p + R.gauss() * .3, s: .05, s1: .40 + R() * .3, life: .45 + R() * .4, spr: SPR.smoke + (i & 7), c: HUE.steam, a: .42, drag: 3.2, spin: R.gauss() })) }
  drips(pos, medium, n = 1) { this.many(n, () => ({ x: pos[0] + R.gauss() * .02, y: pos[1], z: pos[2] + R.gauss() * .02, vy: -.1, vx: R.gauss() * .15, vz: R.gauss() * .15, s: medium === 'ink' ? .016 : .022, life: 1.4, spr: medium === 'ink' ? SPR.glow : SPR.drop, c: medium === 'ink' ? HUE.ink : HUE.foam, mode: medium === 'ink' ? 2 : 3, g: 9.5, st: .01, floor: 'die', stamp: medium === 'ink' ? ['ink', .13, 0, 8, .9] : ['water', .20, SPR.wet, 1, .6] })) }
  // -- frame -----------------------------------------------------------------------------------------------------------
  update(dt, camPos) {
    this.t += dt; this.cam.copy(camPos); this.spr.update(dt, this); this.clay.update(dt, this, 'clay'); this.metal.update(dt, this, null)
    for (const t of this.trails) t.update(dt)
    for (const k in this.strokes) for (const s of this.strokes[k]) s.update(dt, camPos)
  }
  trail(kind, tint, life, rep) { const t = new Trail(this, kind, tint, life, rep); this.trails.add(t); return t }
  drop(t) { this.trails.delete(t); t.strip.mesh.removeFromParent(); t.strip.g.dispose() }
  clear() { this.spr.live.length = 0; this.clay.p.length = 0; this.metal.p.length = 0; for (const t of this.trails) t.clear(); for (const k in this.strokes) for (const s of this.strokes[k]) { s.on = false; s.strip.done(0) } }
}
