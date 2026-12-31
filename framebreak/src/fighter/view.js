// One on-screen fighter: loads the Blender export, plays clips, then layers gaze, blinks, recoil, cloth, dents and loose parts on top.
import * as THREE from 'three'
import { model } from '../render/model.js'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { ClipPack, Pose, sample, blend } from './clips.js'
import { Chains } from './chains.js'
import { dress, fighterUniforms, inkHull, shared } from '../render/materials.js'
import { clamp, lerp, damp, smooth, rng } from '../core/math.js'

export const MEDIUM = { outlaw: 'clay', ronin: 'ink', hunter: 'steel', tempest: 'water' }
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion()
const _v = V(), _u = V(), _w = V(), _t = V(), _q = Q(), _r = Q(), _s = Q(), _p = Q(), ID = Q(), Z = new THREE.Vector3(0, 0, 1)
const SWAP = n => n.endsWith('_l') ? n.slice(0, -1) + 'r' : n.endsWith('_r') ? n.slice(0, -1) + 'l' : n

export class FighterAsset {
  static async load(name, base = './assets/fighters/') {
    const a = new FighterAsset(); a.name = name
    const [gltf, meta, pack] = await Promise.all([model(base + name + '.glb'), fetch(base + name + '.json').then(r => r.json()), ClipPack.load(base + name)])
    return Object.assign(a, { gltf, meta, pack })
  }
}

/** Plays clips outside a match with the same fields a simulated fighter exposes. */
export class Puppet {
  constructor(pack) { this.pack = pack; Object.assign(this, { x: 0, y: 0, z: 0, yaw: 0, px: 0, py: 0, pz: 0, pyaw: 0, f: 0, pf: 0, anim: 0, panim: 0, stop: 0, blend: 0, mirror: false, state: 'idle', id: pack.fighter, events: [] }); this.play('idle', { blend: 0 }) }
  play(name, { frame = 0, blend, mirror = false, then = null, rate = 1, root = true } = {}) { this.clip = this.pack.get(name); this.clipName = name; this.f = this.pf = frame; this.mirror = mirror; this.anim++; this.blend = blend ?? this.clip.blend; this.then = then; this.rate = rate; this.root = root; return this }
  at(x, z, yaw) { this.x = this.px = x; this.z = this.pz = z; this.yaw = this.pyaw = yaw; this.y = this.py = 0; return this }
  get done() { return !this.clip.loop && this.f >= this.clip.frames }
  tick() {
    this.px = this.x; this.py = this.y; this.pz = this.z; this.pyaw = this.yaw; this.pf = this.f; this.panim = this.anim; this.events.length = 0
    const c = this.clip, b = this.f; let f = b + this.rate, wrapd = false
    if (c.loop) { if (f >= c.frames) { f -= c.frames; wrapd = true } } else if (f > c.frames) f = c.frames
    const R = (t, k) => { const i = Math.min(Math.floor(t), c.n - 1), j = Math.min(i + 1, c.n - 1), u = t - i; return c.root[i * 2 + k] * (1 - u) + c.root[j * 2 + k] * u }
    if (this.root) {
      let df = R(f, 0) - R(b, 0), dl = R(f, 1) - R(b, 1)
      if (wrapd) { df += c.root[c.frames * 2] - c.root[0]; dl += c.root[c.frames * 2 + 1] - c.root[1] }
      if (this.mirror) dl = -dl
      const s = Math.sin(this.yaw), k = Math.cos(this.yaw); this.x += df * s + dl * k; this.z += df * k - dl * s
    }
    this.f = f; if (wrapd) this.pf = b - c.frames
    for (const m in c.marks) if (c.marks[m] > b && c.marks[m] <= f) this.events.push({ t: 'mark', mark: m, clip: this.clipName })
    if (!c.loop && f >= c.frames && this.then) { const t = this.then; this.then = null; typeof t === 'string' ? this.play(t) : t(this) }
  }
  point(name, frame = this.f) { const p = this.pack.point(this.clip, name, frame), s = Math.sin(this.yaw), c = Math.cos(this.yaw), l = this.mirror ? -p[2] : p[2]; return [this.x + p[0] * s + l * c, this.y + p[1], this.z + p[0] * c - l * s] }
}

/** Wide trousers always hide the upper shins. A little slimmer up there, the calf no longer pushes through the cloth when a knee folds. */
function slim(g, skel) {
  const P = g.attributes.position, SI = g.attributes.skinIndex, SW = g.attributes.skinWeight, back = new THREE.Matrix4()
  for (const n of ['calf_l', 'calf_r']) {
    const j = skel.bones.findIndex(b => b.name === n), len = skel.bones.find(b => b.name === n.replace('calf', 'foot')).position.length(), inv = skel.boneInverses[j]; back.copy(inv).invert()
    for (let i = 0; i < P.count; i++) {
      let w = 0; for (let k = 0; k < 4; k++) if (SI.getComponent(i, k) === j) w += SW.getComponent(i, k); if (w < .5) continue
      _v.fromBufferAttribute(P, i).applyMatrix4(inv); const u = _v.y / len, f = 1 - .32 * smooth(.02, .15, u) * (1 - smooth(.36, .54, u)); if (f < .999) { _v.x *= f; _v.z *= f; _v.applyMatrix4(back); P.setXYZ(i, _v.x, _v.y, _v.z) }          // u: 0 at the knee, 1 at the ankle
    }
  }
  P.needsUpdate = true
}

const GUARD = new Set(['idle', 'walk_f', 'walk_b', 'side_l', 'side_r', 'crouch'])
const TAIL = new Set(['light_1', 'light_2', 'light_3', 'low', 'heavy', 'launcher', 'sweep', 'special', 'counter_hit', 'parry', 'land', 'dodge', 'wakeup', 'hit_high', 'hit_mid', 'hit_low', 'stagger'])
export class FighterView {
  constructor(asset, { outline = true } = {}) {
    this.asset = asset; this.name = asset.name; this.pack = asset.pack; this.meta = asset.meta; this.medium = MEDIUM[asset.name]
    this.group = new THREE.Group(); this.group.name = asset.name
    this.model = clone(asset.gltf.scene); this.group.add(this.model)
    this.bones = {}; this.meshes = {}; this.u = fighterUniforms()
    this.model.traverse(o => { if (o.isBone) this.bones[o.name] = o; if (o.isMesh) { o.frustumCulled = false; o.castShadow = o.receiveShadow = true; this.meshes[o.name] = o } })
    this.rest = Object.fromEntries(Object.entries(this.bones).map(([k, b]) => [k, { p: b.position.clone(), q: b.quaternion.clone() }]))
    this.list = this.pack.bones.map(b => this.bones[b]); this.swap = this.pack.bones.map(b => this.pack.bones.indexOf(SWAP(b)))
    this.slides = this.pack.slides.map(b => this.bones[b]); this.sswap = this.pack.slides.map(b => this.pack.slides.indexOf(SWAP(b)))
    this.pose = new Pose(this.pack); this.from = new Pose(this.pack); this.cur = new Pose(this.pack); this.tmp = new Pose(this.pack)
    this.fi = Object.fromEntries(this.pack.face.map((n, i) => [n, i]))
    this.morphs = []
    for (const o of Object.values(this.meshes)) if (o.morphTargetInfluences) this.morphs.push([o, this.pack.face.map(f => o.morphTargetDictionary?.[f] ?? -1)])
    // Ink is drawn, not filmed: while `held`, the picture stays on the last drawing although the body underneath moves on
    this.held = false; this.aside = V(); this.off = V(); this.skels = Object.values(this.meshes).map(o => o.skeleton).filter(Boolean); for (const s of this.skels) { const up = s.update; s.update = () => { if (!this.held) up.call(s) } }
    this.materials(outline)
    this.chains = new Chains(this)
    this.rand = rng(asset.name.length * 7919 + 13)
    this.seen = -1; this.bt = 0; this.bl = 0; this.x = 0; this.y = 0; this.z = 0; this.yaw = 0
    this.look = { on: 1, w: 0, target: V(), q: Q(), eye: Q(), sac: V(), sacT: 0 }
    this.blinkT = 1.5; this.blinkA = 0; this.face = {}; this.faceT = {}
    this.rec = { p: V(), v: V() }                       // recoil spring: pitch, twist, roll
    this.hits = [0, 1].map(() => ({ t: 9, bone: null, local: V(), dir: V(), power: 0, r: .2 })); this.hk = 0
    this.flash = 0; this.time = 0; this.boilT = 0
    if (asset.name === 'hunter') this.modular()
    this.apply(this.pose); this.model.updateMatrixWorld(true)
  }
  materials(outline) {
    const kind = n => /_eye$/.test(n) ? 'eye' : /_skin$/.test(n) ? 'skin' : /_hair|lash/.test(n) ? 'hair' : /_gear|armor/.test(n) ? 'gear' : 'cloth'
    // dressing order: in deep stances layers of cloth pass through each other, so each is drawn a little nearer than what it is worn over
    // (1 = 5.5 cm; _depth, in centimetres, comes with the model: linings behind their cloth, sleeves over wraps; the body itself lies a little deeper than what covers it)
    const shin = this.meta.chains.some(c => c.kind === 'leg')          // wide trousers hang over the shins and whatever is wrapped round them, a coat over the trousers, the fallen sleeve over the coat
    const rank = c => c.kind === 'skirt' ? { fold: 1.5, skirt_back: .6 }[c.ring] ?? (shin ? .68 : 1) : c.kind === 'leg' ? .12 : /^ribbon/.test(c.name) ? .85 : /^gourd/.test(c.name) ? 1.25 : /^cord/.test(c.name) ? .6 : 0
    this.hulls = []; const nearer = {}
    for (const c of this.meta.chains) for (const b of c.bones) nearer[b] = rank(c)
    for (const [n, o] of Object.entries(this.meshes)) {
      const g = o.geometry
      if (!g.attributes._over) {                                                       // per-vertex hints, computed once per asset
        const SI = g.attributes.skinIndex, SW = g.attributes.skinWeight, N = SI.count, over = new Float32Array(N), ink = new Float32Array(N).fill(1), nm = o.skeleton.bones.map(b => b.name), skin = kind(n) === 'skin', sk = nm.map(b => shin && /^calf/.test(b) ? (skin ? -.75 : -.55) : !skin ? nearer[b] ?? 0 : /^(pelvis|spine|chest)/.test(b) ? -.36 : /^(clavicle|upperarm)/.test(b) ? -.16 : 0), depth = g.attributes._depth, wp = nm.map(b => b === 'weapon_r' ? 1 : 0)
        for (let i = 0; i < N; i++) { let a = 0, w = 0; for (let k = 0; k < 4; k++) { const j = SI.getComponent(i, k), q = SW.getComponent(i, k); a += sk[j] * q; w += wp[j] * q } over[i] = a + (depth ? depth.getX(i) / 5.5 : 0); ink[i] = w > .5 ? .22 : 1 }
        g.setAttribute('_over', new THREE.BufferAttribute(over, 1)); g.setAttribute('_ink', new THREE.BufferAttribute(ink, 1))
        if (shin) slim(g, o.skeleton)
      }
      o.material = dress(o.material, kind(n), this.medium, this.u)
      if (/lash|hair_face/.test(n)) o.castShadow = false
      if (outline && this.medium === 'ink' && /_(skin|outfit|gear|hair)$/.test(n)) {
        const h = new THREE.SkinnedMesh(o.geometry, inkHull(this.u, /skin/.test(n) ? .0038 : .0056)); h.bind(o.skeleton, o.bindMatrix); h.frustumCulled = false; h.castShadow = false; h.name = n + '_ink'; h.morphTargetInfluences = o.morphTargetInfluences; h.morphTargetDictionary = o.morphTargetDictionary
        o.parent.add(h); this.hulls.push(h)
      }
    }
  }
  // -- pose ------------------------------------------------------------------------------------------------
  mirrored(src, out) {
    for (let i = 0; i < this.pack.nb; i++) { const a = i * 4, b = this.swap[i] * 4; out.q[a] = src.q[b]; out.q[a + 1] = -src.q[b + 1]; out.q[a + 2] = -src.q[b + 2]; out.q[a + 3] = src.q[b + 3] }
    out.p[0] = -src.p[0]; out.p[1] = src.p[1]; out.p[2] = src.p[2]
    for (let i = 0; i < this.pack.ns; i++) out.s[i] = src.s[this.sswap[i]]
    out.f.set(src.f); return out
  }
  apply(pose = this.cur) {
    const q = pose.q
    for (let i = 0; i < this.list.length; i++) { const b = this.list[i]; if (b) b.quaternion.set(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]) }
    this.bones.root.position.set(0, 0, 0); this.bones.pelvis.position.set(pose.p[0], pose.p[1], pose.p[2])
    for (let i = 0; i < this.slides.length; i++) { const b = this.slides[i]; if (!b) continue; const r = this.rest[b.name]; b.position.copy(r.p).add(_v.set(0, pose.s[i], 0).applyQuaternion(r.q)) }
  }
  /** f: simulated Fighter or Puppet; a: fraction of the way from the previous tick to this one. */
  update(f, a, dt, opts = {}) {
    this.time += dt
    const same = f.panim === f.anim
    let fr = f.f
    if (same) { let p = f.pf ?? f.f; if (f.clip.loop && p > f.f) p -= f.clip.frames; fr = p + (f.f - p) * a } else fr = Math.max(0, f.f - 1 + a)
    // hit-stop: the striker keeps creeping through the blow, the struck body stops dead and rattles
    const hurt = f.stop > 0 && (f.state === 'hit' || f.state === 'launch' || f.state === 'stagger' || f.state === 'block' || f.state === 'grabbed')
    if (f.stop > 0 && !hurt) { this.creep = Math.min(.55, (this.creep || 0) + dt * 5); fr = Math.min(f.clip.frames, fr + this.creep) } else this.creep = 0
    if (hurt) { if (!this.rattle) this.rattle = { t: 0, a: Math.min(.034, .008 + f.stop * .0036) * (f.state === 'block' ? .55 : 1) }; this.rattle.t += dt } else this.rattle = null
    if (this.pack.clips.near) this.fold(f, dt, opts.gap)
    if (this.seen !== f.anim) { this.from.copy(this.cur); this.seen = f.anim; this.bt = 0; this.bl = this.fresh ? f.blend : 0; this.fresh = true }
    sample(this.pack, f.clip, fr, this.pose)
    if (this.near > .004) this.folded(this.pose)
    let P = this.pose
    if (f.mirror) P = this.mirrored(this.pose, this.tmp)
    this.bt += dt * 60 * (f.stop > 0 ? .25 : 1)
    const w = this.bl > 0 ? smooth(0, 1, Math.min(1, (this.bt + .5) / this.bl)) : 1
    if (w < 1) blend(this.from, P, w, this.cur); else this.cur.copy(P)
    let d = f.yaw - f.pyaw; d = Math.atan2(Math.sin(d), Math.cos(d))
    this.x = lerp(f.px, f.x, a); this.y = lerp(f.py, f.y, a); this.z = lerp(f.pz, f.z, a); this.yaw = f.pyaw + d * a
    const rt = this.rattle ? this.rattle.a * Math.exp(-this.rattle.t * 11) * (Math.floor(this.rattle.t * 30) % 2 ? -1 : 1) : 0
    this.group.position.set(this.x + Math.sin(this.yaw) * rt, this.y, this.z + Math.cos(this.yaw) * rt).add(this.aside).add(this.off); this.group.rotation.set(0, this.yaw, 0)
    this.apply(this.cur)
    this.recoil(dt, f.stop > 0)
    this.group.updateMatrixWorld(true)
    this.gaze(f, dt, opts)
    this.expression(f, dt)
    this.group.updateMatrixWorld(true)
    this.chains.step(dt * (f.stop > 0 ? .3 : 1), opts.floor ?? 0)
    if (this.mod) this.modularUpdate(f, dt)
    this.surface(f, dt)
    return this
  }
  // -- layered motion ----------------------------------------------------------------------------------------
  /** A blade held out in front would run through whoever steps inside it, so with distance the guard folds in: clip `near` goes from stance to close guard. */
  fold(f, dt, gap) {
    const c = f.clip, k = GUARD.has(c.name) ? 1 : TAIL.has(c.name) ? smooth(.5, .92, f.f / c.frames) : 0          // moves that end in the stance recover straight into the close guard
    this.near = k ? damp(this.near || 0, gap === undefined ? 0 : k * (1 - smooth(1.12, 1.72, gap)), 12, dt) : 0
  }
  folded(P) {
    const c = this.pack.clips.near; if (!this.near0) { this.near0 = new Pose(this.pack); this.near1 = new Pose(this.pack); sample(this.pack, c, 0, this.near0) }
    sample(this.pack, c, this.near * c.frames, this.near1); const a = this.near0.q, b = this.near1.q, q = P.q
    for (let i = 0; i < q.length; i += 4) { if (Math.abs(a[i] * b[i] + a[i + 1] * b[i + 1] + a[i + 2] * b[i + 2] + a[i + 3] * b[i + 3]) > .999999) continue; _q.set(q[i], q[i + 1], q[i + 2], q[i + 3]).multiply(_r.set(-a[i], -a[i + 1], -a[i + 2], a[i + 3])).multiply(_s.set(b[i], b[i + 1], b[i + 2], b[i + 3])); q[i] = _q.x; q[i + 1] = _q.y; q[i + 2] = _q.z; q[i + 3] = _q.w }
  }
  recoil(dt, frozen) {
    const { p, v } = this.rec, h = Math.min(dt, .033) * (frozen ? .35 : 1)
    for (const k of ['x', 'y', 'z']) { v[k] += (-210 * p[k] - 17 * v[k]) * h; p[k] += v[k] * h }
    if (p.lengthSq() < 1e-7) return
    for (const [b, k] of [['spine_2', .34], ['chest', .40], ['neck', .30], ['head', .62]]) this.bones[b].quaternion.multiply(_q.setFromEuler(_e.set(p.x * k, p.y * k, p.z * k)))
  }
  gaze(f, dt, { lookAt, lookW }) {
    const L = this.look, head = this.bones.head, neck = this.bones.neck
    const free = { idle: 1, block: .8, attack: .30, air: .7, land: .8, dash: .8, dodge: .5, prejump: .8, win: .25, intro: 1, recover: .6, wakeup: .5, down: 0, ko: 0, hit: .12, launch: 0, ringout: 0, grabbed: 0, stagger: .1 }[f.state] ?? .5
    const want = lookAt ? (lookW ?? free) : 0
    L.w = damp(L.w, want, 9, dt)
    if (lookAt) L.target.copy(lookAt)
    head.getWorldPosition(_v); head.getWorldQuaternion(_q)
    _u.copy(Z).applyQuaternion(_q)                                                    // where the clip already looks
    _w.copy(L.target).sub(_v).normalize()
    const bodyYaw = this.yaw, fy = Math.atan2(_w.x, _w.z); let rel = Math.atan2(Math.sin(fy - bodyYaw), Math.cos(fy - bodyYaw))
    const lim = 1.15, over = Math.abs(rel) > lim
    if (over) { rel = clamp(rel, -lim, lim); const c = Math.hypot(_w.x, _w.z); _w.x = Math.sin(bodyYaw + rel) * c; _w.z = Math.cos(bodyYaw + rel) * c }
    const ang = _u.angleTo(_w), k = L.w * Math.min(1, .72 / Math.max(ang, .001))
    _r.setFromUnitVectors(_u, _w); _s.copy(ID).slerp(_r, clamp(k * .82, 0, 1))
    L.q.slerp(_s, 1 - Math.exp(-14 * dt))
    turnWorld(neck, _s.copy(ID).slerp(L.q, .42)); neck.updateMatrixWorld(true)
    turnWorld(head, _s.copy(ID).slerp(L.q, .62)); head.updateMatrixWorld(true)
    // the eyes finish the job, with small jumps
    if ((L.sacT -= dt) < 0) { L.sacT = .35 + this.rand() * 1.6; L.sac.set(this.rand.gauss() * .035, this.rand.gauss() * .022, 0) }
    head.getWorldQuaternion(_q); _u.copy(Z).applyQuaternion(_q)
    _w.copy(L.target).sub(head.getWorldPosition(_v)).normalize(); _w.x += L.sac.x; _w.y += L.sac.y
    if (!lookAt) _w.copy(_u)
    _r.setFromUnitVectors(_u, _w.normalize()); const ea = 2 * Math.acos(clamp(Math.abs(_r.w), 0, 1)); _s.copy(ID).slerp(_r, Math.min(1, .42 / Math.max(ea, .001)) * clamp(L.w * 1.4, 0, 1))
    L.eye.slerp(_s, 1 - Math.exp(-40 * dt))
    for (const e of ['eye_l', 'eye_r']) if (this.bones[e]) turnWorld(this.bones[e], L.eye)
  }
  /** Hold a facial shape for a while on top of the clip. */
  emote(shape, amount, time) { this.faceT[shape] = { a: amount, t: time, T: time } }
  expression(f, dt) {
    const F = this.cur.f, fi = this.fi, put = (k, v) => { if (fi[k] !== undefined) F[fi[k]] = Math.max(F[fi[k]], v) }
    if ((this.blinkT -= dt) < 0) { this.blinkT = 1.6 + this.rand() * 3.4; this.blinkA = 0.0001 }
    if (this.blinkA > 0) { this.blinkA += dt / .15; const b = this.blinkA < .35 ? this.blinkA / .35 : Math.max(0, 1 - (this.blinkA - .35) / .65); put('blink_l', b); put('blink_r', b); if (this.blinkA >= 1) this.blinkA = 0 }
    for (const k in this.faceT) { const e = this.faceT[k]; e.t -= dt; if (e.t <= 0) { delete this.faceT[k]; continue } put(k, e.a * Math.min(1, e.t / (e.T * .4))) }
    if (f.koed && (f.state === 'ko' || f.state === 'down')) { put('blink_l', .92); put('blink_r', .92); put('jaw', .16) }
    const tired = f.hp !== undefined && f.state === 'idle' ? smooth(420, 80, f.hp) : 0
    if (tired > 0) { put('jaw', tired * (.13 + .09 * Math.sin(this.time * 6.2))); put('brow_worry', tired * .35) }
    if (!this.held) for (const [m, idx] of this.morphs) for (let i = 0; i < idx.length; i++) if (idx[i] >= 0) m.morphTargetInfluences[idx[i]] = clamp(F[i], 0, 1)
  }
  /** A blow landed: dent, bend, wince. dir is the world direction of travel. */
  struck(pos, dir, power, part, heavy) {
    const D = { clay: .085, water: .055, ink: .022, steel: .012 }[this.medium], h = this.hits[this.hk = 1 - this.hk]
    h.bone = this.bones[part === 'head' ? 'head' : part === 'legs' ? 'thigh_l' : 'chest']; h.local.set(...pos); h.bone.worldToLocal(h.local); h.dir.set(...dir).normalize(); h.t = 0; h.power = D * (.45 + .75 * power); h.r = part === 'head' ? .13 : .19
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw), fwd = dir[0] * s + dir[2] * c, side = dir[0] * c - dir[2] * s, k = (part === 'head' ? 1.2 : 1) * (6 + 13 * power)
    this.rec.v.x += fwd * k; this.rec.v.z += -side * k; this.rec.v.y += (this.rand() - .5) * k * .7
    if (part === 'legs') this.rec.v.x -= fwd * k * 1.5
    this.chains.kick(dir[0] * .035 * power, .01, dir[2] * .035 * power)
    this.emote('grit', .5 + power * .4, .30); this.emote('squint', .9, .24); if (heavy) this.emote('jaw', .45, .35)
    this.flash = Math.max(this.flash, .35 + .5 * power)
  }
  surface(f, dt) {
    const u = this.u, slow = this.medium === 'clay' ? .34 : .2
    this.hits.forEach((h, i) => {
      h.t += dt / (f.stop > 0 ? 3 : 1)
      const t = h.t / slow, k = t >= 1.6 ? 0 : t < .06 ? t / .06 : Math.exp(-3.4 * (t - .06)) * Math.cos((t - .06) * (this.medium === 'clay' ? 6.5 : 13))
      if (this.held) return
      if (h.bone && k !== 0) { _v.copy(h.local); h.bone.localToWorld(_v); u.uHit.value[i].set(_v.x, _v.y, _v.z, h.power * k); u.uHitDir.value[i].set(h.dir.x, h.dir.y, h.dir.z, h.r) } else u.uHit.value[i].w = 0
    })
    this.flash = Math.max(0, this.flash - dt * 7.5)
    u.uFlash.value.w = this.flash * .35 * shared.calm.value
    if (f.hp !== undefined) u.uGrime.value = damp(u.uGrime.value, clamp(1.05 - f.hp / 900, 0, 1), 3, dt)
    const phasing = f.clipName === 'phase' && f.f > 2 && f.f < 30, fr = f.f
    u.uPhase.value = damp(u.uPhase.value, phasing ? smooth(2, 7, fr) * (1 - smooth(23, 30, fr)) : 0, 26, dt)
    u.uWet.value = Math.max(0, u.uWet.value - dt * .12)
  }
  /** Move the finished pose as one piece. */
  shift(d) { if (d.lengthSq() < 1e-12) return; this.group.position.add(d); for (const k in this.bones) { const e = this.bones[k].matrixWorld.elements; e[12] += d.x; e[13] += d.y; e[14] += d.z } this.chains.shift(d) }
  /** Put the body as it stands now on the page. */
  redraw() { this.held = false; for (const s of this.skels) s.update(); this.world('chest', this.drawnAt ||= V()) }
  world(name, out = V()) { return this.bones[name].getWorldPosition(out) }
  // -- the Hunter comes apart -----------------------------------------------------------------------------------------
  modular() {
    const arm = new Set(['lowerarm_l', 'lowerarm_twist_l', 'hand_l', 'blade_l', 'blade_tip_l', ...['thumb', 'index', 'middle', 'ring', 'pinky'].flatMap(f => [1, 2, 3].map(i => `${f}_${i}_l`))])
    this.mod = { arm: [], plates: [], off: false, stage: 0 }
    // pose a clenched fist once, then freeze the forearm as a rigid piece in forearm space
    sample(this.pack, this.pack.get('special'), 12, this.pose); this.apply(this.pose); this.group.updateMatrixWorld(true)
    const inv = new THREE.Matrix4().copy(this.bones.lowerarm_l.matrixWorld).invert(), fist = this.fist = new THREE.Group()
    for (const n of ['hunter_gear', 'hunter_outfit', 'hunter_skin']) {
      const m = this.meshes[n]; if (!m) continue
      const g = m.geometry, I = g.index, SI = g.attributes.skinIndex, SW = g.attributes.skinWeight, on = new Uint8Array(SI.count), names = m.skeleton.bones.map(b => arm.has(b.name))
      for (let i = 0; i < SI.count; i++) { let s = 0; for (let k = 0; k < 4; k++) if (names[SI.getComponent(i, k)]) s += SW.getComponent(i, k); on[i] = s > .55 ? 1 : 0 }
      const keep = [], cut = []
      for (let i = 0; i < I.count; i += 3) { const a = I.getX(i), b = I.getX(i + 1), c = I.getX(i + 2); (on[a] + on[b] + on[c] >= 2 ? cut : keep).push(a, b, c) }
      if (!cut.length) continue
      const less = g.clone(); less.setIndex(keep); less.morphAttributes = g.morphAttributes; less.morphTargetsRelative = g.morphTargetsRelative
      const map = new Map(), src = []
      const idx = cut.map(i => { if (!map.has(i)) { map.set(i, src.length); src.push(i) } return map.get(i) })
      const part = new THREE.BufferGeometry(), pos = new Float32Array(src.length * 3), nor = new Float32Array(src.length * 3), nm = new THREE.Matrix3()
      m.skeleton.update()
      src.forEach((i, k) => { m.getVertexPosition(i, _v); _v.applyMatrix4(m.matrixWorld).applyMatrix4(inv); _v.toArray(pos, k * 3); skinNormal(m, i, _u); _u.applyMatrix3(nm.getNormalMatrix(_mm.multiplyMatrices(inv, m.matrixWorld))).normalize().toArray(nor, k * 3) })
      part.setAttribute('position', new THREE.BufferAttribute(pos, 3)); part.setAttribute('normal', new THREE.BufferAttribute(nor, 3))
      for (const k of ['uv', 'uv1', '_detail', '_over', '_ink', 'color']) { const A = g.attributes[k]; if (!A) continue; const arr = new Float32Array(src.length * A.itemSize); src.forEach((i, j) => { for (let c = 0; c < A.itemSize; c++) arr[j * A.itemSize + c] = A.getComponent(i, c) }); part.setAttribute(k, new THREE.BufferAttribute(arr, A.itemSize)) }
      part.setIndex(idx)
      const M = new THREE.Mesh(part, m.material); M.castShadow = M.receiveShadow = true; M.frustumCulled = false; fist.add(M)
      this.mod.arm.push({ mesh: m, full: g, less })
    }
    fist.visible = false
    for (const [n, m] of Object.entries(this.meshes)) if (n.startsWith('hunter_armor')) {
      const rigid = new THREE.Mesh(m.geometry, m.material); rigid.visible = false; rigid.castShadow = true; rigid.frustumCulled = false
      const bi = m.geometry.attributes.skinIndex.getX(0); m.geometry.computeBoundingBox()
      const c = m.geometry.boundingBox.getCenter(new THREE.Vector3())
      this.mod.plates.push({ name: n, mesh: m, rigid, bone: m.skeleton.bones[bi], inv: m.skeleton.boneInverses[bi], bind: m.bindMatrix, c, lost: false, p: V(), v: V(), q: Q(), w: V(), t: 0 })
    }
    this.apply(new Pose(this.pack))
  }
  /** Rigid world matrix of a plate as currently worn. */
  plateWorld(p, out = new THREE.Matrix4()) { return out.multiplyMatrices(p.bone.matrixWorld, p.inv).multiply(p.bind) }
  armOff(off) { if (this.mod.off === off) return; this.mod.off = off; for (const a of this.mod.arm) a.mesh.geometry = off ? a.less : a.full }
  modularUpdate(f) { if (f.arm !== undefined) this.armOff(!!f.arm) }
  dispose() { this.group.removeFromParent() }
}
const _e = new THREE.Euler(), _mm = new THREE.Matrix4(), _m2 = new THREE.Matrix4()
function turnWorld(bone, R) { bone.parent.getWorldQuaternion(_p); bone.quaternion.premultiply(_q2.copy(_p).invert().multiply(R).multiply(_p)) }
const _q2 = Q()
function skinNormal(m, i, out) {
  const g = m.geometry, SI = g.attributes.skinIndex, SW = g.attributes.skinWeight, n = g.attributes.normal
  _t.set(n.getX(i), n.getY(i), n.getZ(i)).transformDirection(m.bindMatrix); out.set(0, 0, 0)
  for (let k = 0; k < 4; k++) { const w = SW.getComponent(i, k); if (!w) continue; const b = SI.getComponent(i, k); _m2.fromArray(m.skeleton.boneMatrices, b * 16); out.addScaledVector(_t.clone().transformDirection(_m2), w) }
  return out.transformDirection(m.bindMatrixInverse)
}
