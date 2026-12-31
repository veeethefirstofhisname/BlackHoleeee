// The show: turns simulation events into bodies, effects, light, sound and camera moves. It never writes to the simulation.
import * as THREE from 'three'
import { FighterView, MEDIUM } from '../fighter/view.js'
import { apart } from '../fighter/apart.js'
import { SPR, HUE, WaterScarf, ribbonMaterial } from '../render/vfx.js'
import { shared } from '../render/materials.js'
import { STAGE_R, FLOOR_Y } from '../render/arena.js'
import { Onion } from '../render/onion.js'
import { clamp, lerp, smooth, rng, damp } from '../core/math.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), R = rng(31), { sin, cos, PI, max, min, hypot } = Math
const _a = V(), _b = V(), _c = V(), _d = V(), _q = new THREE.Quaternion(), _m = new THREE.Matrix4(), UP = V(0, 1, 0)
const TRAIL = {
  ronin: [['ink', HUE.crimson, .15, .9]], hunter: [['steel', [1.0, .40, .08], .13, 1.4], ['steel', [1.0, .40, .08], .13, 1.4]],
  outlaw: [['clay', [.46, .10, .06], .085, 1], ['clay', [.46, .10, .06], .085, 1]], tempest: [['water', HUE.foam, .30, .9], ['water', HUE.foam, .30, .9]]
}

const PASS = { ronin: ['dash_slash', 21, 40, 0], hunter: ['counter_hit', 2, 42, 22] }          // cuts that end behind the other one: clip, from, to, how fast (0: at once)

class Contact {                                            // soft occlusion where feet and bodies meet the boards
  constructor(atlas, n = 14) {
    const g = new THREE.PlaneGeometry(1, 1); g.rotateX(-PI / 2); this.k = new THREE.InstancedBufferAttribute(new Float32Array(n), 1); g.setAttribute('k', this.k)
    this.mesh = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { a: { value: atlas } }, vertexShader: 'attribute float k; varying vec2 u; varying float q; void main(){ u=uv; q=k; gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: 'varying vec2 u; varying float q; uniform sampler2D a; void main(){ float t=texture2D(a,(vec2(6.,4.)+vec2(u.x,1.-u.y))/8.).a; gl_FragColor=vec4(0.,0.,0.,t*q); }' }), n)
    this.mesh.frustumCulled = false; this.mesh.renderOrder = 1; this.n = 0; this.max = n
  }
  begin() { this.n = 0 }
  put(x, y, z, sx, sz, rot, k) { if (this.n >= this.max || k < .01) return; this.mesh.setMatrixAt(this.n, _m.compose(_a.set(x, y + .004, z), _q.setFromAxisAngle(UP, rot), _b.set(sx, 1, sz))); this.k.array[this.n++] = k }
  end() { this.mesh.count = this.n; this.mesh.instanceMatrix.needsUpdate = true; this.k.needsUpdate = true }
}

/** Ribbon wound round an axis: vortex throws, Undertow, water ring, ink dragon. */
export class Helix {
  constructor(vfx, kind, tint, rows = 90, rep = 1, flow = 1.4) { this.mesh = null; this.rows = rows; this.pos = new Float32Array(rows * 6); const g = this.g = new THREE.BufferGeometry(), I = []; this.uv = new Float32Array(rows * 4); this.uv2 = new Float32Array(rows * 4); for (let i = 0; i < rows - 1; i++) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setIndex(I); g.setAttribute('position', new THREE.BufferAttribute(this.pos, 3)); g.setAttribute('uv', new THREE.BufferAttribute(this.uv, 2)); g.setAttribute('uv2', new THREE.BufferAttribute(this.uv2, 2)); this.mesh = new THREE.Mesh(g, ribbonMaterial(kind, vfx.ribbon, tint, rep, flow)); this.mesh.frustumCulled = false; this.mesh.renderOrder = 7; this.mesh.visible = false; vfx.group.add(this.mesh) }
  /** path(u, out) gives the centre line, width(u) the half width. Faces the camera. */
  draw(path, width, cam, alpha = 1, age = 0, scale = 1) {
    const N = this.rows - 1, dry = typeof age === 'function' ? age : () => age; this.mesh.visible = alpha > .01; if (!this.mesh.visible) return
    for (let i = 0; i <= N; i++) { const u = i / N; path(u, _a); path(min(1, u + .006), _b); if (u > .99) { path(u - .006, _c); _c.subVectors(_a, _c) } else _c.subVectors(_b, _a); _c.normalize(); _d.copy(cam).sub(_a).normalize().cross(_c).normalize(); const w = width(u), k = i * 6; this.pos[k] = _a.x - _d.x * w; this.pos[k + 1] = _a.y - _d.y * w; this.pos[k + 2] = _a.z - _d.z * w; this.pos[k + 3] = _a.x + _d.x * w; this.pos[k + 4] = _a.y + _d.y * w; this.pos[k + 5] = _a.z + _d.z * w; const q = i * 4; this.uv[q] = this.uv[q + 2] = u * scale; this.uv[q + 1] = 0; this.uv[q + 3] = 1; this.uv2[q] = this.uv2[q + 2] = dry(u); this.uv2[q + 1] = this.uv2[q + 3] = alpha }
    for (const k of ['position', 'uv', 'uv2']) this.g.attributes[k].needsUpdate = true
  }
  hide() { this.mesh.visible = false }
  dispose() { this.mesh.removeFromParent(); this.g.dispose() }
}

/** The world turned to paper: a curved sheet round the pair, hiding the workshop while Dragon Stroke plays. */
class Paper {
  constructor(scene) {
    const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, toneMapped: false, transparent: true, depthWrite: true, uniforms: { k: { value: 0 }, c: { value: V() } }, vertexShader: 'varying vec3 w; void main(){ w=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }', fragmentShader: `varying vec3 w; uniform float k; uniform vec3 c; float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); } float n(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
      void main(){ vec3 d=w-c; float a=atan(d.x,d.z); vec2 u=abs(d.y)<.03?d.xz*1.7:vec2(a*5.,d.y*1.6); float t=n(u)*.5+n(u*2.7)*.3+n(u*9.)*.2; float edge=abs(d.y)<.03?length(d.xz)*.35:abs(a*.3); float cover=smoothstep(0.,.14,k*1.35-t*.9*.35-edge*.12); if(cover<.5) discard; float wash=smoothstep(.62,.9,n(u*.8+7.))*.10; gl_FragColor=vec4(vec3(.98,.93,.82)*(.92-.10*t-wash),1.); }` })
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(3.6, 40, 24), mat); const f = mat.clone(); f.uniforms = mat.uniforms; f.side = THREE.DoubleSide; const g = new THREE.CircleGeometry(3.6, 48); g.rotateX(-PI / 2); this.floor = new THREE.Mesh(g, f); this.floor.position.y = .003; this.g = new THREE.Group(); this.g.add(this.dome, this.floor); this.g.visible = false; this.u = mat.uniforms; this.floor.renderOrder = this.dome.renderOrder = 0; scene.add(this.g)
  }
  set(k, x, z) { this.g.visible = k > .02; this.u.k.value = k; if (x !== undefined) { this.g.position.set(x, 0, z); this.u.c.value.set(x, 0, z) } }
}

export class Show {
  constructor(game) {
    Object.assign(this, { game, scene: game.scene, arena: game.arena, vfx: game.vfx, dir: game.dir, audio: game.audio, pipe: game.pipe })
    this.views = []; this.slow = 0; this.slowK = 1; this.contact = new Contact(game.atlas); this.scene.add(this.contact.mesh); this.t = 0; this.proj = new Map(); this.sup = null; this.tasks = []
    this.look = { mono: 0, monoW: 0 }; this.paper = new Paper(this.scene)
  }
  begin(world, assets) {
    this.end(); this.world = world
    this.views = world.fighters.map((f, i) => { const v = new FighterView(assets[f.id], { outline: this.pipe.q.outline }); v.side = i; this.scene.add(v.group); this.rig(v); return v })
    if (world.fighters[0].id === world.fighters[1].id) this.views[1].u.uTint.value.setRGB(.62, .70, .92)
    this.dir.cut(); this.arena.boards.clear(); this.vfx.clear(); this.sup = null; this.slow = 0
    for (const [i, f] of world.fighters.entries()) this.views[i].update(f, 1, 1 / 60, {})
    return this
  }
  end() { this.arena.veil?.(false); for (const v of this.views) { v.trails?.forEach(t => this.vfx.drop(t)); v.scarf?.strip.mesh.removeFromParent(); v.enso?.dispose(); v.onion?.dispose(); v.leap?.dispose(); v.helix?.forEach(h => h.dispose()); v.tether?.removeFromParent(); v.dragon?.dispose(); v.sock?.removeFromParent(); v.fist?.removeFromParent(); for (const p of v.mod?.plates || []) p.rigid.removeFromParent(); v.dispose() } this.views = []; for (const p of this.proj.values()) p.dispose?.(); this.proj.clear(); this.tasks.length = 0; this.arena.setMood({}, .01); this.look.mono = 0 }
  rig(v) {
    v.trails = (TRAIL[v.name] || []).map(([k, c, l, r]) => this.vfx.trail(k, c, l, r)); v.tip = [V(), V()]; v.last = [V(), V()]
    if (v.name === 'tempest') { v.scarf = new WaterScarf(this.vfx); v.helix = [0, 1, 2].map(() => new Helix(this.vfx, 'water', HUE.foam, 90, 2.2, 1.6)) }
    if (v.name === 'ronin') { v.enso = new Helix(this.vfx, 'ink', HUE.crimson, 70, 1, 0); v.dragon = this.game.dragon?.make(this.scene); v.onion = new Onion(v, this.scene); v.leap = new Helix(this.vfx, 'ink', HUE.crimson, 48, .8, 0) }
    if (v.name === 'hunter') { this.scene.add(v.fist); const n = 24, g = new THREE.TubeGeometry(new THREE.LineCurve3(V(), V(0, 1, 0)), n, .012, 7); v.tether = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: '#1a1a1c', roughness: .45, metalness: .6 })); v.tether.frustumCulled = false; v.tether.visible = false; v.tether.castShadow = true; v.tether.userData.n = n; this.scene.add(v.tether); for (const p of v.mod.plates) this.scene.add(p.rigid); v.socket = this.game.makeSocket?.() ; const s = new THREE.Mesh(new THREE.TorusGeometry(.036, .009, 10, 28), new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 1.9, .5), toneMapped: false })); s.visible = false; this.scene.add(s); v.sock = s }
  }
  // -- pacing ----------------------------------------------------------------------------------------------------------------
  slowmo(scale, time) { if (time > this.slow || scale < this.slowK) { this.slow = time; this.slowK = scale } }
  /** Rate of simulated time for this frame. dt is real time. */
  rate(dt) { if (this.slow > 0) { this.slow -= dt; const out = smooth(0, .12, this.slow); return lerp(1, this.slowK, out) } return 1 }
  after(t, f) { this.tasks.push([t, f]) }
  // -- events ------------------------------------------------------------------------------------------------------------------
  tick(events, quiet = false) {
    const w = this.world
    for (const e of events) { const h = this['ev_' + e.t]; if (h && !quiet) h.call(this, e, w); else if (quiet && ['cast', 'gone', 'plate', 'recall'].includes(e.t)) h.call(this, e, w) }
  }
  v(i) { return this.views[i] }
  medium(i) { return MEDIUM[this.world.fighters[i].id] }
  pan(p) { const c = this.dir.cam; _a.set(p[0], p[1], p[2]).project(c); return clamp(_a.x * .7, -.8, .8) }
  snd(n, p, gain = 1, rate = 1) { this.audio?.play(n, { gain, rate: rate * (1 + (R() - .5) * .07), pan: p ? this.pan(p) : 0 }) }
  /** Short grunts, for the men only: the women fight without a sound, and nobody screams, moans or quips. One mouth each, and a bigger feeling cuts off a smaller one. p is how often. */
  shout(i, kind, p = 1, when = 0) { const f = this.world.fighters[i], n = `vo_${this.v(i).name}_${kind}`; if (R() > p || (this.audio?.ready && !this.audio.has(n))) return; this.audio?.say(i, n, { rank: { light: 1, hurt: 2, heavy: 3, pain: 4 }[kind], pan: this.pan([f.x, f.y + 1.5, f.z]) * .7, rate: 1 + (R() - .5) * .05, when }) }
  direct(line, when = 0, rank = 6) { if (!this.world.rules.training) this.audio?.say('director', 'say_' + line, { when, rank }) }
  ev_hit(e) {
    const p = clamp(e.dmg / 118, .16, 1), a = this.world.fighters[e.a], d = this.world.fighters[e.d], dm = this.medium(e.d), heavy = e.heavy || e.dmg > 74, dir = e.dir
    this.vfx.contact(e.fx || 'clay', e.pos, dir, p, heavy, e.level === 'over' ? -.5 : e.t === 'launch' ? .7 : 0)
    this.vfx.shed(dm, e.pos, dir, p * (heavy ? 1 : .7)); this.v(e.d).struck(e.pos, dir, p, e.part, heavy)
    if (dm === 'water') this.v(e.d).u.uWet.value = .55
    this.sound(e.fx, dm, p, heavy, e.pos)
    if (heavy || e.t === 'launch') this.dir.kick([dir[0], e.t === 'launch' ? -1.1 : .15, dir[2]], .8 + 1.3 * p, 1.1 + 1.6 * p); else this.dir.kick(dir, .22 + .5 * p, .25)
    if (heavy) { this.arena.jolt(e.pos[0], e.pos[2], .25 + .35 * p); this.ground(d, p) }
    this.shout(e.d, heavy || e.t === 'launch' ? 'pain' : 'hurt', heavy || e.t === 'launch' ? .7 : .35, .03)
    if (e.spring > .4) { this.vfx.steam(e.pos, dir, 14, 1.4); this.snd('piston', e.pos, .9) }
    if (e.counter) { this.vfx.add({ x: e.pos[0], y: e.pos[1], z: e.pos[2], s: .4, s1: 1.5, life: .2, spr: SPR.ring, c: [3, .8, .3], a: .9, mode: 1 }); this.snd('counter', e.pos, .8) }
    this.game.hud?.hit(e)
  }
  ev_launch(e) { this.ev_hit(e); const d = this.world.fighters[e.d]; this.vfx.ringDust(d.x, 0, d.z, .6, .7) }
  ground(d, p) { if (d.y < .1) this.vfx.ringDust(d.x, 0, d.z, .35 + .3 * p, .35 + .35 * p) }
  sound(fx, dm, p, heavy, pos) {
    const g = .55 + .45 * p
    this.snd({ clay: heavy ? 'punch_heavy' : 'punch_light', ink: heavy ? 'slash_heavy' : 'slash_light', spark: heavy ? 'blade_heavy' : 'blade_light', water: heavy ? 'splash_heavy' : 'splash_light' }[fx] || 'punch_light', pos, g)
    this.snd({ clay: 'mat_clay', ink: 'mat_ink', steel: 'mat_steel', water: 'mat_water' }[dm], pos, g * .8); if (heavy) this.snd('thump', pos, .5 + .5 * p)
  }
  ev_block(e) { this.vfx.block(e.fx, e.pos, e.dir, clamp(e.heavy ? .9 : .4)); this.v(e.d).rec.v.x += -(e.heavy ? 5 : 2.4); this.snd(e.heavy ? 'block_heavy' : 'block_light', e.pos, .8); if (e.heavy) { this.dir.kick(e.dir, .5, .5); this.ground(this.world.fighters[e.d], .4) } }
  /** An arm going out: the air, the blade or the water, and the crack of the sleeve that films put on every blow. */
  swing(clip, m, pos) { const big = /heavy|special|launcher|sweep|super|counter_hit|_3$/.test(clip); this.snd({ clay: 'whoosh_heavy', ink: 'whoosh_blade', steel: 'whoosh_blade2', water: 'whoosh_water' }[m], pos, big ? 1 : .7, big ? .94 : 1.06); this.snd('snap', pos, big ? 1 : .7, { clay: .9, ink: .98, steel: 1.08, water: 1.02 }[m] * (big ? .94 : 1.04)) }
  ev_guardbreak(e) { this.vfx.parry(e.pos); this.vfx.shed(this.medium(e.d), e.pos, e.dir, 1); this.snd('guardbreak', e.pos, 1); this.dir.kick(e.dir, 1.6, 2); this.arena.jolt(e.pos[0], e.pos[2], .5); this.game.hud?.word(e.a, 'GUARD BROKEN') }
  ev_parry(e) { this.vfx.parry(e.pos); this.snd('parry', e.pos, 1); this.slowmo(.3, .13); this.dir.kick([-e.dir[0], 0, -e.dir[2]], .8, 1.4); this.v(e.d).emote('smile', .25, .5); this.game.hud?.word(e.d, 'PARRY') }
  ev_absorb(e) { const [x, y, z] = e.pos; this.vfx.shed('clay', e.pos, e.dir, .4); this.vfx.add({ x, y, z, s: 1.1, s1: .1, life: .22, spr: SPR.ring, c: [1.8, 1.0, .5], mode: 1 }); this.v(e.d).struck(e.pos, e.dir, 1, 'body', true); this.snd('absorb', e.pos, 1); this.game.hud?.word(e.d, 'ABSORBED') }
  ev_trap(e) { this.vfx.parry(e.pos); if (this.medium(e.d) === 'water') this.vfx.shed('water', e.pos, [-e.dir[0], .5, -e.dir[2]], .8); this.snd('trap', e.pos, 1); this.slowmo(.35, .14); this.game.hud?.word(e.d, 'COUNTER') }
  ev_shield(e) { const d = this.v(e.d); d.ensoHit = 1; this.vfx.shed('ink', e.pos, [-e.dir[0], .2, -e.dir[2]], .5); this.snd('ink_block', e.pos, .9); this.dir.kick(e.dir, .5, .4) }
  ev_shieldbreak(e) { this.vfx.shed('ink', e.pos, [-e.dir[0], .4, -e.dir[2]], 1.2); this.vfx.shed('ink', e.pos, e.dir, 1); this.snd('guardbreak', e.pos, .9); this.dir.kick(e.dir, 1.2, 1.5) }
  ev_armour(e) { this.vfx.steam(e.pos, [-e.dir[0], .5, -e.dir[2]], 8); this.vfx.shed(this.medium(e.d), e.pos, e.dir, .3); this.snd('armour', e.pos, .9) }
  ev_grab(e) { this.snd('grab', e.pos, .9); this.vfx.many(5, i => ({ x: e.pos[0], y: e.pos[1], z: e.pos[2], s: .1, s1: .4, life: .3, spr: SPR.smoke + i, c: HUE.dust, a: .4 })) }
  ev_escape(e) { this.vfx.parry(e.pos); this.snd('parry', e.pos, .8); this.game.hud?.word(null, 'ESCAPED') }
  ev_slam(e) { const p = e.power ?? .7, dm = this.medium(e.who); this.vfx.slam(e.pos[0], e.pos[2], p, e.dive ? dm : 'dust'); if (!e.dive) this.vfx.shed(dm, [e.pos[0], .12, e.pos[2]], [0, .4, 0], p * .5); this.snd('bodyfall', e.pos, .6 + .4 * p); if (p > .5) { this.dir.kick([0, 1, 0], .7 * p, .6); this.arena.jolt(e.pos[0], e.pos[2], .4 * p) } }
  ev_bounce(e) { this.vfx.slam(e.pos[0], e.pos[2], .9, this.medium(e.who)); this.snd('slam', e.pos, 1); this.dir.kick([0, 1.2, 0], 1.3, 1.8); this.arena.jolt(e.pos[0], e.pos[2], .8) }
  ev_land(e) { if (e.state === 'air' || e.state === 'attack') { this.vfx.ringDust(e.pos[0], e.pos[1], e.pos[2], .35, .4); this.snd('land', e.pos, .55) } if (e.state === 'ringout') { this.vfx.ringDust(e.pos[0], FLOOR_Y, e.pos[2], 1, 1.4); this.snd('bodyfall', e.pos, 1); this.snd('crash', e.pos, .9); this.dir.kick([0, 1, 0], 1.6, 1.4); this.arena.jolt(e.pos[0], e.pos[2], 1) } }
  ev_jump(e) { this.vfx.ringDust(e.pos[0], 0, e.pos[2], .3, .3); this.snd('jump', e.pos, .5) }
  ev_dash(e) { const f = this.world.fighters[e.who], m = this.medium(e.who); this.vfx.ringDust(e.pos[0], 0, e.pos[2], .35, .35); this.snd({ clay: 'dash', ink: 'dash_ink', steel: 'dash_steel', water: 'dash_water' }[m], e.pos, .6); if (m === 'water') this.arena.boards.stamp('water', e.pos[0], e.pos[2], .8, SPR.wet, .7) }
  ev_wall(e) { const [x, y, z] = e.pos; this.vfx.shed(this.medium(e.who), e.pos, e.n, .8); this.vfx.many(12, i => ({ x: x + e.n[0] * .1, y: y + R.gauss() * .3, z: z + e.n[2] * .1, vx: e.n[0] * 1.5 + R.gauss(), vy: R(), vz: e.n[2] * 1.5 + R.gauss(), s: .2, s1: .8, life: .6, spr: SPR.smoke + (i & 7), c: HUE.dust, a: .5, drag: 3 })); this.snd('wall', e.pos, 1); this.dir.kick([-e.n[0], 0, -e.n[2]], 2.0, 2.2); this.arena.jolt(x, z, 1) }
  ev_ringout(e) { const v = this.v(e.who); this.dir.ringout(v, e.n); { const f = V(-e.n[0], 0, -e.n[2]), l = V(f.z, 0, -f.x), o = V(e.n[0] * 7.0, 0, e.n[2] * 7.0); this.arena.aim({ lift: 0, p: (a, b, u, out = V()) => out.set(o.x + f.x * a + l.x * b, FLOOR_Y + u, o.z + f.z * a + l.z * b) }, { key: [.6, -2.0, 3.6, '#ffdcb4', 60], fill: [1.4, 2.2, 3.2, '#ffd2a0', 22], rimL: [-2.2, -1.2, 2.8, '#a9ceff', 46], rimR: [-2.0, 1.6, 2.6, '#a9ceff', 40] }, 5) } this.snd('ringout', e.pos, 1); this.slowmo(.45, .5) }
  ev_empty(e) { this.snd('empty', null, .5); this.game.hud?.empty?.(e.who) }
  /** Swing the theatre spots round a fighter: key and fill on the side the camera is about to use (+1 is the fighter's left). */
  spots(v, side, rate, look = {}) { const f = V(sin(v.yaw), 0, cos(v.yaw)), l = V(f.z, 0, -f.x), x = v.x, z = v.z; this.arena.aim({ lift: 0, p: (a, b, u, out = V()) => out.set(x + f.x * a + l.x * b, u, z + f.z * a + l.z * b) }, { key: [1.9, side * 3.1, 3.3, '#ffdcb6', 92], fill: [3.1, side * 1.6, 1.5, '#ffcfa0', 26], rimL: [-1.6, -side * 2.4, 3.0, '#a9ceff', 88], rimR: [3.2, -side * 2.2, 2.8, '#ffb27a', 62], ...Object.fromEntries(Object.entries(look).map(([k, q]) => [k, [q[0], -side * q[1], ...q.slice(2)]])) }, rate) }       // looks are written for side -1
  ev_flash(e) { const v = this.v(e.who); this.spots(v, -this.dir.plan(v.name, v, this.v(1 - e.who)), 14, { ink: {}, clay: { key: [2.1, -3.3, 3.3, '#ffe6cc', 60], fill: [3.1, -1.6, 1.5, '#ffd9b4', 16] }, steel: { key: [1.9, -3.1, 3.3, '#ffd2a0', 92], rimR: [3.2, 2.2, 2.8, '#ff8a3a', 90] }, water: { key: [1.9, -3.1, 3.3, '#e8f4ff', 86], rimL: [-1.6, 2.4, 3.0, '#5fc8ff', 100] } }[v.medium]); this.sup = { who: e.who, id: v.name, stage: 'windup' }; this.dir.windup(v); this.snd('super_start', e.pos, 1); this.snd('super_' + v.name, e.pos, .9); this.arena.setMood({ house: .20, spots: .55, sign: .35, bulbs: .25, chase: 1, rim: 1.5, key: 1.1, tint: { clay: [1.1, .86, .7], ink: [1, .85, .85], steel: [1.1, .82, .6], water: [.7, .95, 1.15] }[v.medium] }, .18); v.emote('grit', .7, .5); this.vfx.add({ x: e.pos[0], y: e.pos[1], z: e.pos[2], s: .2, s1: 2.6, life: .4, spr: SPR.ring, c: { clay: [2, 1, .5], ink: [1.5, .2, .2], steel: [3, 1.3, .3], water: [.6, 1.5, 2] }[v.medium], mode: 1 }) }
  ev_super(e) {
    const A = this.world.fighters[e.a], a = this.v(e.a), d = this.v(e.d); this.sup = { who: e.a, id: a.name, stage: 'on', dur: A.clip.frames }
    this.dir.super(a.name, a, d, () => A.clipName === 'super' ? A.f : 200); this.snd('super_hit', null, 1); this.game.hud?.title(e.name, a.name); this.dir.kick(null, 1, 2.4)
    if (a.name === 'ronin') this.look.mono = 1
  }
  ev_superhit(e) {
    const a = this.v(e.a), d = this.v(e.d), dm = this.medium(e.d), p = clamp(e.dmg / 110, .3, 1.15), big = e.big, f = this.world.fighters[e.a]
    this.vfx.contact(e.fx, e.pos, e.dir, big ? 1.25 : p, big || p > .5, 0); this.vfx.shed(dm, e.pos, e.dir, big ? 1.4 : p * .7); d.struck(e.pos, e.dir, big ? 1 : p, e.n % 2 ? 'body' : 'head', big)
    this.sound(e.fx, dm, big ? 1 : p, big || p > .5, e.pos); this.shout(e.d, big ? 'pain' : 'hurt', big ? 1 : .4, .03)
    if (big) { this.slowmo(.16, .15 + .12); this.dir.kick([e.dir[0], .5, e.dir[2]], 3, 4.5); this.arena.jolt(e.pos[0], e.pos[2], 1.2); this.vfx.slam(e.pos[0], e.pos[2], 1.2, a.medium); this.snd('slam', e.pos, 1) } else this.dir.kick(e.dir, .45 + .5 * p, .5)
    const [x, y, z] = e.pos, dx = e.dir[0], dz = e.dir[2]
    if (a.name === 'ronin') { const A = [[1.1, .35], [-.9, .5], [.25, 1], [1, -.75]][e.n] || [1, 0]; this.vfx.slash('ink', [x, 1.25, z], [dx * A[0], A[1], dz * A[0]], big ? 4.4 : 3.1, big ? .58 : .50, big ? 1.0 : .75, .22, big ? .05 : .07); if (big) this.vfx.slash('ink', [x, 1.2, z], [dx, .8, dz], 3.6, .40, .9, -.2, .06) }
    if (a.name === 'hunter') { for (const s of big ? [1, -1] : [e.n % 2 ? 1 : -1]) this.vfx.slash('steel', [x, 1.25, z], [dx, s * .8, dz], big ? 3.8 : 2.4, big ? .22 : .12, .34, .16, .04); if (big) { this.vfx.shed('steel', e.pos, e.dir, 1.6); this.vfx.light(e.pos, '#ff8c3a', 130, .3) } }
    if (a.name === 'tempest' && big) { this.vfx.shed('water', [x, .3, z], [0, 1, 0], 2.2); this.vfx.many(8, i => ({ x: x + R.gauss() * .3, y: .5, z: z + R.gauss() * .3, s: .5, s1: 2.4, life: .4 + R() * .2, spr: SPR.crown + (i & 3), rot: R.gauss() * .3, c: HUE.foam, mode: 3 })); this.arena.boards.stamp('water', x, z, 4.2, SPR.wet, 1) }
    if (a.name === 'outlaw') { const s = e.n % 2 ? 'l' : 'r'; const h = f.point('hand_' + s); this.vfx.steam(h, [-dx, .3, -dz], big ? 16 : 5, big ? 1.6 : .8); this.snd('piston', e.pos, .7, 1 + e.n * .03) }
    this.game.hud?.hit(e)
  }
  ev_release(e) { if (e.super) { this.after(.42, () => { if (this.dir.name === 'super') this.dir.release(.6); this.sup = null; this.look.mono = 0; this.arena.setMood({}, .5); if (this.world.phase === 'fight') this.arena.aim(null, null, 5) }) } else this.snd('throw', null, .8) }
  ev_plate(e) { const v = this.v(e.who); this.loosen(v, e.stage); this.snd('plate', e.pos, .9); this.vfx.shed('steel', e.pos, [0, .6, 0], .6) }
  /** Armour stages: pick matching pieces, let them fall for good. */
  loosen(v, stage) {
    const order = [['shoulder_l', 'side_r', 'thigh_l'], ['chest_r', 'shin_r', 'hip_l'], ['back_l', 'shoulder_r', 'thigh_r', 'side_l'], ['chest_l', 'back_r', 'hip_r', 'shin_l']][stage - 1] || []
    for (const p of v.mod.plates) if (order.some(o => p.name.endsWith(o)) && !p.lost) { p.lost = true; p.mesh.visible = false; v.plateWorld(p, _m); _m.decompose(p.p, p.q, p.rigid.scale); p.cs = p.c.clone().multiply(p.rigid.scale); p.rigid.visible = true; p.t = 0; const c = _b.copy(p.c).applyMatrix4(_m), x = c.x - v.x, z = c.z - v.z, l = hypot(x, z) + .01; p.v.set(x / l * (1.4 + R()) + R.gauss() * .4, 2 + R() * 1.6, z / l * (1.4 + R()) + R.gauss() * .4); p.w.set(R.gauss() * 6, R.gauss() * 6, R.gauss() * 6); p.cw = c.clone(); p.mode = 'fall' }
  }
  ev_recall(e) { const v = this.v(e.who); this.snd('recall', e.pos, 1); this.vfx.contact('spark', e.pos, [0, 0, 1], .3, false); for (const p of v.mod.plates) if (p.mode === 'ring') { p.mode = null; p.rigid.visible = false; p.mesh.visible = !p.lost } }
  ev_reflect(e) { this.vfx.parry(e.pos); this.snd('trap', e.pos, 1); this.game.hud?.word(e.who, 'TURNED BACK') }
  ev_clash(e) { this.vfx.parry(e.pos); this.vfx.shed('steel', e.pos, [0, .4, 0], .6); this.snd('parry', e.pos, .9); this.dir.kick(null, .8, 1.4) }
  ev_catch(e) { this.snd('arm_dock', e.pos, 1); this.vfx.contact('spark', e.pos, [0, 0, 1], .25, false); const v = this.v(e.who); v.rec.v.y += 5; v.rec.v.x += 3 }
  ev_cast(e) {
    const v = this.v(e.who); this.snd({ crescent: 'ink_cast', stroke: 'ink_stroke', fist: 'rocket', plates: 'detach', lance: 'lance' }[e.kind], e.pos, 1)
    this.proj.get(e.id)?.dispose(); this.proj.set(e.id, this.projectile(e, v))
    if (e.kind === 'fist') { this.vfx.steam(e.pos, [-e.dir[0], .2, -e.dir[2]], 12, 1.3); this.vfx.light(e.pos, '#ff9a4a', 40, .2); this.dir.kick([-e.dir[0], 0, -e.dir[2]], .5, .7) }
    if (e.kind === 'lance') this.vfx.shed('water', e.pos, e.dir, .7)
    if (e.kind === 'crescent') this.vfx.shed('ink', e.pos, e.dir, .5)
    if (e.kind === 'plates') { this.vfx.contact('spark', e.pos, [0, 0, 1], 1, true); this.vfx.ringDust(e.pos[0], 0, e.pos[2], .9, 1) }
  }
  ev_gone(e) { const p = this.proj.get(e.id); if (!p) return; if (!e.hit) { if (e.kind === 'crescent') this.vfx.shed('ink', e.pos, [0, .3, 0], .5); if (e.kind === 'stroke') this.vfx.drips(e.pos, 'ink', 8) } p.dispose(); this.proj.delete(e.id) }
  ev_mark(e) {
    const f = this.world.fighters[e.who], v = this.v(e.who), m = v.medium, at = n => { try { return f.point(n) } catch { return [f.x, f.y + 1, f.z] } }
    switch (e.mark) {
      case 'whoosh': this.swing(e.clip, m, at('chest')); if (m === 'clay' && /heavy|special|launcher|super|counter_hit/.test(e.clip)) this.vfx.steam(at('elbow_r'), [-sin(f.yaw), .3, -cos(f.yaw)], 7); break
      case 'step': { const p = at(R() < .5 ? 'foot_l' : 'foot_r'), run = /dash|walk/.test(e.clip); this.vfx.step(p[0], p[2], m, /dash/.test(e.clip)); this.snd({ clay: 'step_boot', ink: 'step_sandal', steel: 'step_metal', water: 'step_water' }[m], p, run ? .5 : .36); break }
      case 'slam': this.vfx.slam(f.x + sin(f.yaw) * .5, f.z + cos(f.yaw) * .5, .8, m); this.snd('slam', at('pelvis'), .9); this.dir.kick([0, 1, 0], 1, 1); this.arena.jolt(f.x, f.z, .5); break
      case 'charge': this.snd('charge_' + v.name, at('chest'), .7); break
      case 'clang': this.snd('clang', at('chest'), .8); break
      case 'water': case 'cast': if (m === 'water' && !(e.mark === 'water' && 'whoosh' in f.clip.marks) && /light|low|counter/.test(e.clip)) this.swing(e.clip, m, at('chest')); else this.snd(m === 'water' ? 'water_move' : 'cast', at('chest'), .8); if (m === 'water') this.vfx.drips(at('palm_r'), 'water', 3); break
      case 'servo': this.snd('servo', at('chest'), .6); break
      case 'burst': case 'fire': this.snd('piston', at('hand_r'), .8); this.vfx.steam(at('hand_r'), [sin(f.yaw), .2, cos(f.yaw)], 6); break
      case 'vent': this.snd('steam', at('chest'), .7); this.vfx.steam(at('chest'), [0, 1, 0], 10); break
      case 'sheath': this.snd('sheath', at('pelvis'), .8); break
      case 'draw': this.snd('draw', at('hand_r'), .9); break
      case 'knee': case 'roll': this.snd('bodyfall', at('pelvis'), .35); this.vfx.ringDust(f.x, 0, f.z, .4, .4); break
      case 'skip': this.snd('skip', at('chest'), 1); break
      case 'reform': this.snd('water_move', at('chest'), .9); this.vfx.shed('water', at('chest'), [0, .4, 0], .7); this.arena.boards.stamp('water', f.x, f.z, 1.3, SPR.wet, .9); break
      case 'strap': case 'optics': case 'butt': this.snd(e.mark === 'optics' ? 'servo' : 'strap', at('chest'), .5); break
    }
  }
  ev_whiff() { }
  /** The wind-up missed or was guarded: hand camera and light back to the fight. */
  lapse() { const s = this.sup; if (!s || s.stage !== 'windup') return; const f = this.world.fighters[s.who]; if (f.clipName !== 'super_start' && f.clipName !== 'super') { this.sup = null; this.arena.setMood({}, .4); this.arena.aim(null, null, 6) } }
  ev_round(e) { this.arena.aim(null); const tr = this.world.rules.training; this.dir.cut(); if (!tr) this.dir.intro(this.world.round === 1); this.look.mono = 0; this.sup = null; this.arena.setMood({}, .3); for (const v of this.views) { v.fresh = false; v.chains.reset(); v.scarf && (v.scarf.fresh = true); v.trails.forEach(t => t.clear()); for (const p of v.mod?.plates || []) { p.lost = false; p.mode = null; p.rigid.visible = false; p.mesh.visible = true } v.u.uGrime.value *= .5 } if (tr) this.game.hud?.reset(); else { this.game.hud?.round(this.world.round, this.world); this.snd('round', null, .9); this.direct('take' + Math.min(3, this.world.round), .5, 5) } }
  ev_reset() { }
  ev_fight() { this.game.hud?.fight(); this.snd('bell', null, .8); this.direct('action', .1) }
  ev_ko(e) {
    const w = e.winner; this.game.hud?.ko(e); this.look.mono = 0; if (e.why !== 'ko' || !this.sup) this.sup = null; if (e.why === 'ko') { const v = this.v(w === null ? 0 : 1 - w), o = w === null ? null : this.v(w); this.slowmo(.18, .75); this.dir.ko(v, o); this.snd('ko', null, 1); this.arena.setMood({ house: .45, spots: 1.05, chase: 1, bulbs: 1.4 }, .3) } else if (e.why === 'time') this.snd('bell', null, 1)
    if (w !== null && e.why !== 'time') this.shout(1 - w, 'pain', 1, .04); this.direct(e.why === 'ring' ? 'frame' : e.why === 'time' ? 'film' : w === null ? 'both' : e.perfect ? 'onetake' : 'cut', e.why === 'time' ? .3 : 1.25, 7)
  }
  ev_pose(e) { const v = this.v(e.who); this.dir.victory(v, this.v(1 - e.who)); this.spots(v, this.dir.side, 7, { key: [2.6, -2.3, 2.9, '#ffe2c0', 66], fill: [2.7, 2.0, 1.9, '#ffd2a8', 18], rimL: [-2.0, -1.8, 2.8, '#a9ceff', 60], rimR: [-2.0, 1.8, 2.8, '#a9ceff', 60] }); this.snd('win_' + this.v(e.who).name, null, .8); this.arena.setMood({ house: .5, spots: 1.15, chase: 1, bulbs: 1.5, sign: 1.15 }, .6) }
  ev_match(e) { this.game.onMatch?.(e) }
  ev_move(e) { const f = this.world.fighters[e.who], soft = /light|low|counter$|phase/.test(e.id); if (!/super|counter_hit/.test(e.id)) this.shout(e.who, soft ? 'light' : 'heavy', soft ? .15 : .4, soft ? .02 : .10); if (e.id === 'phase') { this.vfx.shed('water', f.point('chest'), [0, .3, 0], .6) } }
  // -- projectiles as objects -------------------------------------------------------------------------------------------------------
  projectile(e, v) {
    const show = this, scene = this.scene, o = { kind: e.kind, dispose() { } }
    if (e.kind === 'crescent') {
      const n = 30, h = new Helix(this.vfx, 'ink', HUE.crimson, n, 1.0, 0); h.mesh.renderOrder = 9
      o.update = (p, x, y, z, dt) => { const s = .75 + .25 * min(1, p.t / 6), yaw = Math.atan2(p.dx, p.dz), a = 1.12; h.draw((u, q) => { const t = (u * 2 - 1) * a; return q.set(x + p.dx * (cos(t) - .72) * .62 * s, y + sin(t) * .66 * s, z + p.dz * (cos(t) - .72) * .62 * s) }, u => .135 * s * sin(PI * clamp(u, .02, .98)) ** .7, show.dir.cam.position, 1, .10 + .06 * sin(p.t), 1); if (R() < .8) show.vfx.drips([x - p.dx * .2, y + R.gauss() * .3, z - p.dz * .2], 'ink', 1); if (p.t % 3 === 0) show.vfx.add({ x: x - p.dx * .25, y: y + R.gauss() * .25, z: z - p.dz * .25, vx: p.dx * 2, vz: p.dz * 2, s: .22, s1: .1, life: .22, spr: Math.floor(R() * 8), c: HUE.ink, mode: 2 }) }
      o.dispose = () => h.dispose()
    } else if (e.kind === 'stroke') {
      const h = new Helix(this.vfx, 'ink', HUE.crimson, 40, 1, 0), g = V(cos(this.dir.g.view), 0, -sin(this.dir.g.view)); h.mesh.renderOrder = 9
      o.update = (p, x, y, z) => { const q = clamp(p.t / 8), out = p.t > 32 ? (p.t - 32) / 9 : 0; h.draw((u, w) => { const t = (u - .5) * q; return w.set(x + g.x * t * 1.35, y - .30 + 1.05 * u * q - .5 * (u - .5) ** 2, z + g.z * t * 1.35) }, u => .17 * (.35 + .65 * sin(PI * clamp(u * .92 + .04, 0, 1))), show.dir.cam.position, 1, .05 + out * .9, 1); if (R() < .5) show.vfx.drips([x + R.gauss() * .3, y, z], 'ink', 1) }
      o.dispose = () => h.dispose()
    } else if (e.kind === 'lance') {
      const a = new Helix(this.vfx, 'water', HUE.foam, 60, 2.4, 5), b = new Helix(this.vfx, 'water', HUE.foam, 60, 1.4, 6), f = V(); let done = false
      o.update = (p, x, y, z) => { const L = max(.05, p.len), k = min(1, (p.life - p.t) / 5), c = show.dir.cam.position, sx = -p.dz, sz = p.dx, T = shared.time.value; a.draw((u, q) => q.set(x + p.dx * L * u, y + .015 * sin(u * 19 - T * 30), z + p.dz * L * u), u => (.045 + .055 * u + .012 * sin(u * 23 - T * 40)) * k, c, k, 0, L); b.draw((u, q) => { const t = u * L * 5.5 - T * 26, r = .07 + .09 * u; return q.set(x + p.dx * L * u + sx * cos(t) * r, y + sin(t) * r, z + p.dz * L * u + sz * cos(t) * r) }, () => .020 * k, c, k * .9, 0, L); f.set(x + p.dx * L, y, z + p.dz * L); if (p.t < 12) show.vfx.many(3, i => ({ x: f.x, y: f.y, z: f.z, vx: -p.dx * 2 * R() + R.gauss() * 1.6, vy: R.gauss() * 1.6 + 1, vz: -p.dz * 2 * R() + R.gauss() * 1.6, s: .02 + R() * .04, life: .7, spr: SPR.drop + (i & 3), c: HUE.foam, mode: 3, g: 11, st: .01, floor: 'die', stamp: i ? null : ['water', .3, SPR.wet, 1, .7] })) }
      o.dispose = () => { a.dispose(); b.dispose() }
    } else if (e.kind === 'fist') {
      const fist = v.fist, rot = new THREE.Quaternion(); fist.visible = true; let spin = 0
      o.update = (p, x, y, z, dt, w) => {
        fist.visible = true; const sp = hypot(p.vx, p.vy, p.vz), back = p.home || p.dropped; _c.set(p.dx, p.home ? 0 : p.vy / max(sp, .1), p.dz).normalize(); rot.setFromUnitVectors(UP, _c); if (!back) spin += dt * 9; else spin = damp(spin, Math.round(spin / (2 * PI)) * 2 * PI, 8, dt); fist.quaternion.copy(rot).multiply(_q.setFromAxisAngle(UP, spin)); if (p.dropped) fist.quaternion.multiply(_q.setFromAxisAngle(_a.set(1, 0, 0), p.t * .3))
        fist.position.set(x, y, z).addScaledVector(_c, -.26)
        if (!p.home && !p.dropped && !p.hit) { const q = fist.position; show.vfx.many(2, i => ({ x: q.x, y: q.y, z: q.z, vx: -p.dx * 4 + R.gauss() * .5, vy: R.gauss() * .5, vz: -p.dz * 4 + R.gauss() * .5, s: .15, s1: .03, life: .14, spr: SPR.glow, c: i ? [5, 1.6, .35] : [2, 2.6, 4], mode: 1 })); show.vfx.many(1, i => ({ x: q.x, y: q.y, z: q.z, vx: -p.dx * 1.5, vz: -p.dz * 1.5, s: .08, s1: .34, life: .45, spr: SPR.smoke + Math.floor(R() * 8), c: HUE.steam, a: .3 })) }
      }
      o.dispose = () => { fist.visible = false }
    } else if (e.kind === 'plates') {
      let k = 0; for (const p of v.mod.plates) if (!p.lost) { v.plateWorld(p, _m); _m.decompose(p.p, p.q, p.rigid.scale); p.cs = p.c.clone().multiply(p.rigid.scale); p.mode = 'ring'; p.a = k++ * 2.399; p.mesh.visible = false; p.rigid.visible = true; p.o = p.p.clone(); p.oq = p.q.clone(); p.cw = p.c.clone().applyMatrix4(_m) }
      o.update = (p, x, y, z) => { const r = p.r, q = p.t / p.life; for (const s of v.mod.plates) if (s.mode === 'ring') { const a = s.a + q * 4.5, h = y - .5 + 1.1 * ((s.a * 1.7) % 1), out = clamp((r - .35) / 1.6); _b.set(x + cos(a) * r, lerp(s.cw.y, h, out), z + sin(a) * r); _c.lerpVectors(s.cw.clone().add(_a.set(v.x - x, 0, v.z - z)), _b, smooth(0, .25, out)); s.q.copy(s.oq).multiply(_q.setFromEuler(new THREE.Euler(q * 14 * out, q * 11 * out, 0))); s.rigid.quaternion.copy(s.q); s.rigid.position.copy(_c).sub(_a.copy(s.cs).applyQuaternion(s.q)) } }
    }
    o.update ||= () => { }
    return o
  }
  // -- every rendered frame ------------------------------------------------------------------------------------------------------------
  /** Which drawing a body is on, or null while it moves freely. Clips of the Ronin can carry `drawn`: the frames on which a new drawing replaces the last. Between them
      nothing moves, as in hand-drawn animation; after the last of them the body is free again. The animator sets them as markers in Blender. (The idea is from Arc System
      Works' talk on Guilty Gear Xrd, GDC 2015: no interpolation, "every frame is a key frame".) With hit volumes on show nothing is held, so picture and numbers agree. */
  get strict() { const T = this.game.training; return !!T?.on && T.set.boxes }
  drawing(f) {
    const s = this.sup, by = s?.stage === 'on' && s.id === 'ronin' ? this.world.fighters[s.who] : f, D = by.clip.drawn
    if (!D || by.f < D[0] || by.f >= D[D.length - 1] || this.strict) return null
    let n = 0; while (D[n + 1] <= by.f) n++; return `${by.clipName}${by.anim}:${n}`
  }
  /** Cuts that go through somebody go past them in the picture, on the camera's side. The simulation knows nothing of it. */
  pass(v, f, foe, dt, cam) {
    const P = PASS[f.id], on = P && f.clipName === P[0] && f.f >= P[1] && f.f < P[2] && !this.strict, s = sin(f.yaw), c = cos(f.yaw); if (!on) v.passing = false
    else if (!v.passing) { v.passing = true; v.passK = (hypot(foe.x - f.x, foe.z - f.z) < 1.7 ? .52 : 0) * Math.sign((cam.x - f.x) * c - (cam.z - f.z) * s || 1) }
    if (on) { _a.set(c * v.passK, 0, -s * v.passK); if (P[3]) v.aside.lerp(_a, 1 - Math.exp(-P[3] * dt)); else v.aside.copy(_a) } else v.aside.multiplyScalar(Math.exp(-7 * dt))
  }
  frame(alpha, dt, simDt) {
    this.t += dt; const w = this.world, [A, B] = w.fighters, cam = this.dir.cam.position
    for (let i = this.tasks.length - 1; i >= 0; i--) if ((this.tasks[i][0] -= dt) <= 0) this.tasks.splice(i, 1)[0][1]()
    this.contact.begin()
    this.views.forEach((v, i) => {
      const f = w.fighters[i], o = this.views[1 - i], key = this.drawing(f), L = o.bones.head ? o.world('head', v.lookP ||= V()) : null; if (w.phase === 'ko' && f.state === 'win') L.copy(cam)
      v.turned = key !== v.key; v.key = key; v.held = key !== null && !v.turned; this.pass(v, f, w.fighters[1 - i], simDt, cam)
      const gone = !!f.clip.gone && f.f >= f.clip.gone[0] && f.f < f.clip.gone[1]; if (gone && !v.gone) { v.onion?.take(); for (const t of v.trails) { t.clear(); t.strip.done(0) } } v.gone = gone
      v.update(f, key !== null ? 1 : alpha, simDt, { lookAt: L, gap: hypot(A.x - B.x, A.y - B.y, A.z - B.z), floor: f.state === 'ringout' ? FLOOR_Y : 0 })
    })
    if (!this.strict) { const [a, b] = this.views; apart(a, b, B, A.yaw, simDt); apart(b, a, A, B.yaw, simDt) } else for (const v of this.views) v.off.set(0, 0, 0)
    this.views.forEach((v, i) => { if (v.key !== null && v.turned) v.redraw(); for (const t of v.trails) t.hold = v.held || v.gone; this.attach(v, w.fighters[i], simDt, cam); this.shadow(v) })
    this.contact.end()
    for (const p of w.projectiles) { const o = this.proj.get(p.id); if (!o) continue; const px = p.px ?? p.x, py = p.py ?? p.y, pz = p.pz ?? p.z; o.update(p, lerp(px, p.x, alpha), lerp(py, p.y, alpha), lerp(pz, p.z, alpha), simDt, w) }
    this.lapse(); if (this.sup?.stage === 'on') this.dressSuper(simDt); else for (const v of this.views) v.dragon?.hide()
    if (this.sup?.id === 'ronin' && this.sup.stage === 'on') { const m = (A.x + B.x) / 2, n = (A.z + B.z) / 2; this.pc ||= [m, n]; this.pc[0] = damp(this.pc[0], m, 6, dt); this.pc[1] = damp(this.pc[1], n, 6, dt); this.paper.set(this.look.monoW, ...this.pc) } else { this.pc = null; this.paper.set(this.look.monoW) }
    this.look.monoW = damp(this.look.monoW, this.look.mono, this.look.mono ? 30 : 7, dt); this.arena.veil?.(this.look.mono === 1 && this.look.monoW > .97)
    const solo = this.dir.shot && this.dir.name === 'windup' ? this.sup?.who : null; this.views.forEach((v, i) => { const on = solo == null || solo === i; v.group.visible = on && !v.gone; if (v.scarf) v.scarf.strip.mesh.visible = on })          // the portrait belongs to one fighter
  }
  shadow(v) {
    const L = v.blobs ||= []; if (v.gone) return; if (v.held) { for (const b of L) this.contact.put(...b); return } L.length = 0
    const y0 = v.y < -.5 ? FLOOR_Y : 0, put = (...b) => { L.push(b); this.contact.put(...b) }; if (hypot(v.x, v.z) > STAGE_R && !y0) return
    for (const b of ['ball_l', 'ball_r']) { v.world(b, _c); const h = _c.y - y0; put(_c.x, y0, _c.z, .36, .36, 0, .62 * clamp(1 - h / .38)) }
    v.world('pelvis', _c); const h = _c.y - y0; put(_c.x, y0, _c.z, 1.5, 1.5, 0, .44 * clamp(1.5 - h * .72)); if (h < .55) { v.world('chest', _c); put(_c.x, y0, _c.z, 1.1, 1.1, 0, .5) }
  }
  /** Frame-skip: the coil stays behind as an onion skin, three frames show nobody, then a dry brush stroke and thin lines from joint to joint tie it to the drawing of the cut. */
  leap(v, f, dt, cam) {
    const J = ['head', 'clavicle_l', 'lowerarm_l', 'calf_l', 'foot_r', 'pelvis'], at = () => J.map(b => v.world(b)); v.onion.update(dt); v.leapT = (v.leapT ?? 9) + dt
    const G = f.clip.gone; if (G) {
      if (f.f < G[0] && !v.held) v.leapA = at(); if (v.gone) { v.leapT = 9; v.leapB = null; return v.leap.hide() }
      if (v.leapA && f.f >= G[1] && f.f < 26 && !v.held) {
        const B = at(); if (!v.leapB) { v.leapT = 0; J.forEach((b, i) => { if (i > 4) return; const a = v.leapA[i], e = B[i], n = () => (R() - .5) * .07; this.vfx.stroke('ink', [a, V(lerp(a.x, e.x, .35), lerp(a.y, e.y, .2) + n(), lerp(a.z, e.z, .35)), V(lerp(a.x, e.x, .7), lerp(a.y, e.y, .8) + n(), lerp(a.z, e.z, .7)), e], .022 + R() * .035, .03, .26 + R() * .12) }) }
        v.leapB = B
      }
    }
    if (v.leapT > .55 || !v.leapB) return v.leap.hide()
    const a = v.leapA[5], b = v.leapB[5], L = a.distanceTo(b), k = smooth(.12, .55, v.leapT); v.leap.draw((u, o) => { o.lerpVectors(a, b, u); o.y += .16 - .13 * sin(PI * u) }, u => .012 + .125 * smooth(0, .55, u) * (1 - .75 * smooth(.80, 1, u)), cam, 1, u => clamp(.26 + .44 * (1 - u) ** 1.4 + k * .8), max(1, L * .8))
  }
  attach(v, f, dt, cam) {
    const hits = f.move?.hits, atk = (f.state === 'attack' && (!hits?.length || f.f <= hits[hits.length - 1].at[1] + 5)) || f.clipName === 'victory' || f.clipName === 'entrance' || f.clipName === 'select', inv = dt > 1e-5 ? 1 / dt : 0, fast = (i, p, k) => { const s = v.last[i].distanceTo(p) * inv; v.last[i].copy(p); return s > k && s < 90 }
    if (v.name === 'ronin') {
      const b = v.bones.weapon_r, [lo, hi] = v.meta.meta.blade; _a.set(0, lo, 0).applyMatrix4(b.matrixWorld); _b.set(0, hi + .02, 0).applyMatrix4(b.matrixWorld); const on = fast(0, _b, 5.5) && atk; v.trails[0].push(_a.lerp(_b, .52), _b, on); if (on && R() < .35) this.vfx.drips(_b.toArray(), 'ink', 1)
      const up = f.shieldUp; v.ensoK = damp(v.ensoK || 0, up ? 1 : 0, up ? 16 : 9, dt); v.ensoHit = max(0, (v.ensoHit || 0) - dt * 4)
      if (v.ensoK > .02) {                                      // a circle across his guard would be a line from the side, so it turns up to 55 degrees to face the picture
        let q = Math.atan2(cam.x - v.x, cam.z - v.z) - v.yaw; q = Math.atan2(sin(q), cos(q)); if (!v.ensoS) { v.ensoS = Math.sign(q) || 1; v.ensoA = null } if (q * v.ensoS < 0) q += v.ensoS * PI
        const want = v.ensoS * min(.96, Math.abs(q)); v.ensoA = v.ensoA === null ? want : damp(v.ensoA, want, 5, dt)
        const s = sin(v.yaw), c = cos(v.yaw), hx = sin(v.yaw + v.ensoA + PI / 2), hz = cos(v.yaw + v.ensoA + PI / 2), x = v.x + s * .78, z = v.z + c * .78, k = v.ensoK, r = .72 + .10 * (v.ensoHit || 0)
        v.enso.draw((u, o) => { const a = 1.9 - u * k * 5.95, h = cos(a) * r, w = .06 * sin(a * 2); return o.set(x + hx * h + s * w, v.y + 1.12 + sin(a) * r, z + hz * h + c * w) }, u => .115 * smooth(-.02, .05, u) * (1 - .82 * smooth(.45, 1, u)) * (1 + .5 * (v.ensoHit || 0)), cam, 1, u => clamp(.08 + .52 * u ** 2.5 + (up ? 0 : (1 - k) * .9)), 1.2)
      } else { v.enso.hide(); v.ensoS = 0 }
      if (v.onion) this.leap(v, f, dt, cam)
    } else if (v.name === 'hunter') {
      ['l', 'r'].forEach((s, i) => { const b = v.bones['blade_tip_' + s], o = v.cur.s[v.pack.slides.indexOf('blade_' + s)] || 0; b.getWorldPosition(_a); _b.set(0, .20, 0).applyMatrix4(b.matrixWorld); v.trails[i].push(_a, _b, fast(i, _b, 6) && atk && o > .06 && !(s === 'l' && v.mod.off)) })
      const g = this.sup?.who === v.side ? 2.6 : 1; v.u.uGlow.value = damp(v.u.uGlow.value, g * (1.0 + .15 * sin(this.t * 7)), 8, dt)
      this.plates(v, dt); this.tetherTo(v, f)
    } else if (v.name === 'outlaw') {
      ['l', 'r'].forEach((s, i) => { const b = v.bones['ram_' + s] || v.bones['hand_' + s]; b.getWorldPosition(_c); const on = fast(i, _c, 6.5) && atk; _a.copy(_c); _b.copy(_c); _d.copy(cam).sub(_c).normalize(); _a.y -= .085; _b.y += .085; v.trails[i].push(_a, _b, on) })
    } else {
      const S = f.clipName, kick = /launcher|sweep|air_heavy|low|air_special/.test(S); ['l', 'r'].forEach((s, i) => { const foot = kick && ((s === 'r') === /launcher|sweep/.test(S)); v.world(foot ? 'ball_' + s : 'middle_1_' + s, _a); const on = fast(i, _a, foot ? 5 : 4.2) && atk; v.world(foot ? 'calf_' + s : 'hand_' + s, _b); _b.sub(_a).normalize().multiplyScalar(-.15).add(_a); v.trails[i].push(_b, _a, on); if (on && R() < .4) this.vfx.drips(_a.toArray(), 'water', 1) })
      const L = v.world('middle_1_l', _a).clone(), H = v.world('middle_1_r', _b).clone(), s = sin(v.yaw), c = cos(v.yaw); v.world('chest', _c); v.scarf.update(dt, this.t, L, H, V(_c.x - s * .52, _c.y + .22, _c.z - c * .52), v.yaw, (.25 + .75 * f.res / 100) * (1 - v.u.uPhase.value), cam, v.held)
      const vort = (f.clipName === 'vortex' && f.f > 6 && f.f < 44) || (f.clipName === 'sweep' && f.f > 8 && f.f < 26); v.vk = damp(v.vk || 0, vort ? 1 : 0, 12, dt)
      if (this.sup?.who === v.side && this.sup.stage === 'on') { /* drawn with the super */ } else if (v.vk > .03) { const low = f.clipName === 'sweep'; v.helix.forEach((h, i) => h.draw((u, o) => { const a = u * 5.5 + this.t * 13 + i * 2.09, r = (low ? .55 + .45 * u : .55 + .45 * u) * (.5 + .5 * v.vk); return o.set(v.x + cos(a) * r, (low ? .10 + .16 * u : .25 + 1.35 * u) + .05 * sin(a * 2), v.z + sin(a) * r) }, u => .055 * sin(PI * clamp(u, .02, .98)) * v.vk, cam, v.vk, 0, 3)) } else v.helix.forEach(h => h.hide())
      if (dt && R() < .05) this.vfx.drips(H.toArray(), 'water', 1)
    }
  }
  plates(v, dt) {
    for (const p of v.mod.plates) {
      if (p.mode !== 'fall') continue
      p.t += dt; p.v.y -= 13 * dt; p.cw.addScaledVector(p.v, dt); const y0 = (hypot(p.cw.x, p.cw.z) < STAGE_R + .2 ? 0 : FLOOR_Y) + .035
      if (p.cw.y < y0) { p.cw.y = y0; if (p.v.y < -.8) this.snd('plate_drop', p.cw.toArray(), .35); p.v.y *= p.v.y < -1 ? -.3 : 0; p.v.x *= .6; p.v.z *= .6; p.w.multiplyScalar(.45) }
      const l = p.w.length(); if (l > .02) p.q.premultiply(_q.setFromAxisAngle(_a.copy(p.w).divideScalar(l), l * dt)); p.rigid.quaternion.copy(p.q); p.rigid.position.copy(p.cw).sub(_a.copy(p.cs).applyQuaternion(p.q))
      if (p.t > 9) { p.mode = 'gone'; p.rigid.visible = false }
    }
  }
  tetherTo(v, f) {
    const on = !!f.arm && v.fist.visible; v.tether.visible = v.sock.visible = !!f.arm; if (!f.arm) return
    const b = v.bones.lowerarm_l; b.getWorldPosition(_a); v.sock.position.copy(_a); b.getWorldQuaternion(v.sock.quaternion); v.sock.quaternion.multiply(_q.setFromAxisAngle(_c.set(1, 0, 0), PI / 2)); if (!on) return
    const e = _b.copy(v.fist.position), n = v.tether.userData.n, d = _a.distanceTo(e), sag = clamp(1.2 - d * .28, .02, .5), pos = v.tether.geometry.attributes.position, nor = v.tether.geometry.attributes.normal, a = _a.clone(), dir = e.clone().sub(a), side = V(-dir.z, 0, dir.x).normalize()
    for (let i = 0; i <= n; i++) { const u = i / n, x = a.x + dir.x * u + side.x * .05 * sin(u * 16 - this.t * 30) * sin(PI * u), y = a.y + dir.y * u - sag * sin(PI * u) + .03 * sin(u * 21 + this.t * 26) * sin(PI * u), z = a.z + dir.z * u + side.z * .05 * sin(u * 16 - this.t * 30) * sin(PI * u); for (let k = 0; k <= 7; k++) { const t = k / 7 * 2 * PI, j = i * 8 + k, nx = side.x * cos(t), ny = sin(t), nz = side.z * cos(t); pos.setXYZ(j, x + nx * .011, y + ny * .011, z + nz * .011); nor.setXYZ(j, nx, ny, nz) } }
    pos.needsUpdate = nor.needsUpdate = true
  }
  /** Continuous dressing while a super plays. */
  dressSuper(dt) {
    const s = this.sup, a = this.v(s.who), d = this.v(1 - s.who), A = this.world.fighters[s.who], fr = A.f, cam = this.dir.cam.position; if (A.clipName !== 'super') { a.helix?.forEach(h => h.hide()); a.dragon?.hide(); return }
    if (s.id === 'tempest') {
      const up = smooth(10, 34, fr) * (1 - smooth(92, 98, fr)); a.helix.forEach((h, i) => h.draw((u, o) => { const an = u * 9 + this.t * (9 + i) + i * 2.09, r = (.42 + .30 * sin(u * PI) + .10 * i) * (.7 + .3 * up); return o.set(d.x + cos(an) * r, .04 + u * (d.y + 2.05) * up, d.z + sin(an) * r) }, u => (.05 + .055 * sin(PI * u)) * up, cam, up, 0, 5))
      if (up > .2 && dt) this.vfx.many(3, i => { const an = R() * 6.28; return { x: d.x + cos(an) * .7, y: R() * (d.y + 1.6), z: d.z + sin(an) * .7, vx: -sin(an) * 3.4, vy: 1.4, vz: cos(an) * 3.4, s: .02 + R() * .05, life: .5, spr: SPR.drop + (i & 3), c: HUE.foam, mode: 3, g: 3, st: .01 } }); this.arena.ringSpin = 6 * up
    } else if (s.id === 'ronin') { const q = fr - fr % 3; if (q !== s.q || q < 56) { s.q = q; a.dragon?.play(q, a, d, cam, dt * 3, this.vfx) } } else if (s.id === 'hunter' && dt) {
      for (const k of ['l', 'r']) { a.world('blade_tip_' + k, _c); this.vfx.many(1, i => ({ x: _c.x, y: _c.y, z: _c.z, vx: R.gauss(), vy: R() * 1.5, vz: R.gauss(), s: .010, life: .35, spr: SPR.streak, c: [7, 3, .8], mode: 1, g: 5, st: .03 })) } a.world('chest', _c); if (fr % 14 < 1) this.vfx.steam([_c.x - sin(a.yaw) * .3, _c.y, _c.z - cos(a.yaw) * .3], [-sin(a.yaw), .5, -cos(a.yaw)], 2, .7)
    } else if (s.id === 'outlaw' && dt && R() < .5) { a.world('chest', _c); this.vfx.many(1, i => ({ x: d.x + R.gauss() * .8, y: .05, z: d.z + R.gauss() * .8, vy: 1 + R(), s: .15, s1: .7, life: .7, spr: SPR.smoke + Math.floor(R() * 8), c: HUE.clay, a: .28 })) }
  }
}
