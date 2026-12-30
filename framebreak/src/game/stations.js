// The four workstations round the stage: living fighters waiting at them, the opening film, and the camera rail used to choose one.
import * as THREE from 'three'
import { FighterView, Puppet, MEDIUM } from '../fighter/view.js'
import { SPR, HUE, WaterScarf } from '../render/vfx.js'
import { Helix } from './show.js'
import { FLOOR_Y } from '../render/arena.js'
import { clamp, lerp, smooth, ease, rng } from '../core/math.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), R = rng(411), { sin, cos, PI, atan2 } = Math, _a = V(), _b = V(), _c = V()
/** Left to right round the front of the stage: the order of the rail. */
export const RAIL = ['outlaw', 'tempest', 'hunter', 'ronin']
export const CARD = {
  outlaw: { name: 'THE OUTLAW', line: 'Pneumatic heavyweight. Absorbs a hit, stores it, gives it back.', made: 'Sculpted clay, cracked leather, two spring rams', stat: [5, 2, 2, 4] },
  tempest: { name: 'THE TEMPEST', line: 'Water follows the hand. Phases through trouble and throws from range.', made: 'Indigo silk, brass, forty litres of water', stat: [2, 4, 4, 2] },
  hunter: { name: 'THE HUNTER', line: 'Modular assassin. Fires an arm, sheds armour, comes back lighter.', made: 'Worn enamel, brushed steel, twin blades', stat: [3, 5, 3, 3] },
  ronin: { name: 'THE RONIN', line: 'Ink and patience. Long reach, and every cut leaves a mark.', made: 'Hemp, lacquer, sumi ink, one old sword', stat: [4, 3, 5, 3] }
}
export const STATS = ['POWER', 'SPEED', 'REACH', 'NERVE']

export class Stations {
  constructor(game) {
    this.game = game; const { arena, scene, vfx, assets } = game, m = arena.meta; this.at = {}; this.cast = {}; this.m = m
    for (const k of RAIL) { const [x, y] = m.stations[k].pos, z = -y, l = Math.hypot(x, z), f = V(-x / l, 0, -z / l), s = V(f.z, 0, -f.x), o = V(x, FLOOR_Y, z), lift = m.station_lift[k]; this.at[k] = { o, f, s, yaw: atan2(f.x, f.z), lift, p: (a, b, u, out = V()) => out.set(o.x + f.x * a + s.x * b, FLOOR_Y + u, o.z + f.z * a + s.z * b) } }
    for (const k of RAIL) { const v = new FighterView(assets[k], { outline: game.pipe.q.outline }), p = new Puppet(assets[k].pack), a = this.at[k]; p.at(a.o.x, a.o.z, a.yaw); p.y = p.py = FLOOR_Y + a.lift; scene.add(v.group); v.group.visible = false; this.cast[k] = { v, p, on: false, a, look: null, fresh: true } }
    this.cast.tempest.v.scarf = new WaterScarf(vfx); this.ringWater = [0, 1].map(() => new Helix(vfx, 'water', HUE.foam, 110, 6, 2.2)); this.ringK = 0
    const trail = (k, ...a) => { this.cast[k].trail = vfx.trail(...a) }; trail('ronin', 'ink', HUE.crimson, .26, .9); trail('outlaw', 'clay', [.46, .10, .06], .09, 1)
    this.acc = 0; this.cutPaper = null; this.t = 0; this.pool()
  }
  /** Water in the Tempest's basin: a dark rippling mirror. */
  pool() {
    const [x, y, z, r] = this.m.pool, g = new THREE.CircleGeometry(r, 64); g.rotateX(-PI / 2); this.poolU = { t: { value: 0 }, drops: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, -9, 0)) } }; this.dropI = 0
    const m = new THREE.MeshStandardMaterial({ color: '#0b2a33', roughness: .06, metalness: 0, envMapIntensity: 1.7 }); m.onBeforeCompile = s => { Object.assign(s.uniforms, { uT: this.poolU.t, uD: this.poolU.drops }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWq;').replace('#include <project_vertex>', '#include <project_vertex>\n vWq=(modelMatrix*vec4(transformed,1.)).xyz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWq; uniform float uT; uniform vec4 uD[6];').replace('#include <normal_fragment_maps>', `vec2 g=vec2(cos(vWq.x*9.+uT*1.9)+.6*cos(vWq.z*17.-uT*2.7+vWq.x*6.), cos(vWq.z*11.-uT*2.2)+.6*cos(vWq.x*15.+uT*2.4))*.035;
      for(int i=0;i<6;i++){ vec2 d=vWq.xz-uD[i].xy; float r=length(d), a=uT-uD[i].z; if(a>0.&&a<3.) g+=d/max(r,.02)*cos((r-a*.55)*46.)*exp(-pow((r-a*.55)*7.,2.))*exp(-a*1.4)*uD[i].w; } normal=normalize((viewMatrix*vec4(-g.x,1.,-g.y,0.)).xyz);`).replace('#include <opaque_fragment>', 'outgoingLight+=vec3(.012,.06,.075); \n#include <opaque_fragment>') }
    this.water = new THREE.Mesh(g, m); this.water.position.set(x, z, -y); this.game.arena.group.add(this.water)
  }
  drop(x, z, k = .5) { this.poolU.drops.value[this.dropI = (this.dropI + 1) % 6].set(x, z, this.t, k) }
  show(...names) { for (const k of RAIL) { const c = this.cast[k], on = names.includes(k); if (on && !c.on) c.fresh = true; c.on = on; c.v.group.visible = on; if (!on) { c.v.scarf?.hide(); c.trail?.clear() } } }
  rest(k) { const c = this.cast[k], a = c.a; c.p.at(a.o.x, a.o.z, a.yaw); c.p.y = c.p.py = FLOOR_Y + a.lift; c.p.play('idle', { blend: 0 }); c.v.fresh = false; c.v.chains.reset() }
  play(k, clip, o) { this.cast[k].p.play(clip, o) }
  update(dt, cam) {
    this.t += dt; this.poolU.t.value = this.t; this.acc += dt; let n = 0; while (this.acc >= 1 / 60 && n++ < 5) { this.acc -= 1 / 60; for (const k of RAIL) if (this.cast[k].on) { const c = this.cast[k]; c.p.tick(); c.fall?.(c.p); for (const e of c.p.events) this.mark(k, c, e) } } if (n >= 5) this.acc = 0
    for (const k of RAIL) { const c = this.cast[k]; if (!c.on) continue; if (c.fresh) { c.v.fresh = false; c.v.chains.reset(); c.fresh = false } c.v.update(c.p, clamp(this.acc * 60), dt, { lookAt: c.look, lookW: c.lookW, floor: FLOOR_Y + c.a.lift }); this.dress(k, c, dt, cam) }
    // water running round the brass ring
    const [rx, ry, rz, rr] = this.m.water_ring, near = cam.distanceTo(_a.set(rx, rz, -ry)) < 9; this.ringK = lerp(this.ringK, this.ringOn ? 1 : .25, 1 - Math.exp(-3 * dt)); const s = this.at.tempest.s
    this.ringWater.forEach((h, i) => near ? h.draw((u, o) => { const a = u * 2 * PI + this.t * (1.7 + i * .5) + i * 2, q = rr - .06 + .035 * sin(a * 7 + this.t * 6 + i); return o.set(rx + s.x * cos(a) * q, rz + sin(a) * q, -ry + s.z * cos(a) * q) }, u => (.018 + .040 * this.ringK) * (1 + .4 * sin(u * 40 + this.t * 9)), cam, .4 + .6 * this.ringK, 0, 4) : h.hide()); if (near && R() < dt * (2 + 12 * this.ringK)) { const a = R() * 6.28, x = rx + s.x * cos(a) * rr, z = -ry + s.z * cos(a) * rr; this.game.vfx.add({ x, y: rz + sin(a) * rr, z, s: .035, life: .9, spr: SPR.drop, c: HUE.foam, mode: 3, g: 9.5, st: .012 }); this.drop(x + (R() - .5) * .3, z + (R() - .5) * .3, .35) }
  }
  dress(k, c, dt, cam) {
    const v = c.v; if (k === 'tempest') { const L = v.world('middle_1_l').clone(), H = v.world('middle_1_r').clone(); v.world('chest', _c); v.scarf.update(dt, this.t, L, H, V(_c.x - sin(c.p.yaw) * .52, _c.y + .22, _c.z - cos(c.p.yaw) * .52), c.p.yaw, 1, cam) }
    else if (k === 'ronin') { const b = v.bones.weapon_r; _a.set(0, .34, 0).applyMatrix4(b.matrixWorld); _b.set(0, .86, 0).applyMatrix4(b.matrixWorld); const sp = (c.lb ||= V()).distanceTo(_b) / Math.max(dt, 1e-4); c.lb.copy(_b); c.trail.push(_a, _b, sp > 5 && sp < 80) }
    else if (k === 'outlaw') { v.world('ram_r', _a); const sp = (c.lb ||= V()).distanceTo(_a) / Math.max(dt, 1e-4); c.lb.copy(_a); _b.copy(_a); _a.y -= .08; _b.y += .08; c.trail.push(_a, _b, sp > 6.5 && sp < 80) }
    v.u.uWet.value = k === 'tempest' ? .6 : 0
  }
  snd(n, g = 1, r = 1) { this.game.audio?.play(n, { gain: g * (this.quiet ? .5 : 1), rate: r }) }
  mark(k, c, e) {
    const { vfx, arena } = this.game, p = c.p, at = n => p.point(n)
    if (e.mark.startsWith('strap')) { this.snd('strap', 1); return }
    if (e.clip === 'entrance') {
      if (k === 'outlaw' && e.mark === 'charge') this.snd('charge_outlaw', .8)
      if (k === 'outlaw' && e.mark === 'bag') { const q = at('fist_r'), d = [sin(p.yaw), 0, cos(p.yaw)]; this.snd('bag_hit', 1); arena.hitBag(d[0], d[2], 2.6); vfx.steam([q[0] - d[0] * .5, q[1], q[2] - d[2] * .5], [-d[0], .3, -d[2]], 14, 1.4); vfx.ringDust(q[0], q[1] - .1, q[2], .5, .5); vfx.many(18, i => ({ x: q[0], y: q[1], z: q[2], vx: R.gauss() * 1.5, vy: R.gauss() * 1.2, vz: R.gauss() * 1.5, s: .06, s1: .4, life: .7, spr: SPR.smoke + (i & 7), c: HUE.dust, a: .5, drag: 3 })); this.game.dir.kick([d[0], .2, d[2]], 2.2, 2.2); arena.flash(q, '#ffb27a', 30, .15) }
      if (k === 'ronin' && e.mark === 'draw') this.snd('draw', 1)
      if (k === 'ronin' && e.mark === 'whoosh') this.snd('whoosh_blade', .9)
      if (k === 'ronin' && e.mark === 'bag') this.slicePaper()
      if (k === 'hunter' && e.mark === 'slam') { const q = [p.x, FLOOR_Y + c.a.lift, p.z]; this.snd('drop_land', 1); vfx.ringDust(q[0], q[1], q[2], .9, 1.2); vfx.shed('steel', [q[0], q[1] + .06, q[2]], [0, .5, 0], .7); this.game.dir.kick([0, 1, 0], 2.4, 2.2); arena.flash([q[0], q[1] + .3, q[2]], '#ff9a4a', 34, .2) }
      if (k === 'hunter' && e.mark === 'optics') { this.snd('servo', 1, 1.2); c.glow = 3 }
      if (k === 'hunter' && e.mark === 'servo') { this.snd('blades_out', 1); for (const h of ['hand_l', 'hand_r']) vfx.shed('steel', at(h), [sin(p.yaw), .2, cos(p.yaw)], .35) }
      if (k === 'tempest' && e.mark === 'water') { this.snd('ring_water', 1); this.ringOn = true }
      if (k === 'tempest' && e.mark === 'water2') { this.snd('water_move', .9); vfx.shed('water', at('palm_l'), [sin(p.yaw), .3, cos(p.yaw)], .7) }
    } else if (e.clip === 'select') { if (e.mark === 'clang') { this.snd('clang', .9); vfx.shed('steel', at('hand_r'), [0, .5, 0], .4) } if (e.mark === 'whoosh') this.snd(k === 'ronin' ? 'whoosh_blade' : 'whoosh_blade2', .9); if (e.mark === 'servo') this.snd('blades_out', .8); if (e.mark === 'water') { this.snd('water_move', 1); vfx.shed('water', at('palm_l'), [sin(p.yaw), .4, cos(p.yaw)], .6) } }
  }
  slicePaper() {
    const n = this.game.arena.nodes, a = n.paper_a, b = n.paper_b; this.snd('paper_cut', 1); if (!b) return; const f = this.at.ronin.f, g = [a, b].find(q => { q.updateMatrixWorld(true); const bb = new THREE.Box3().setFromObject(q), c = bb.getCenter(V()); q.userData.cy = c.y; return true }); const low = a.userData.cy < b.userData.cy ? a : b, top = low === a ? b : a
    this.cutPaper = { low, top, t: 0, v: 0, s: 0 }; this.game.vfx.slash('ink', [low.position.x, low.position.y + .06, low.position.z], [this.at.ronin.s.x, -.25, this.at.ronin.s.z], 1.5, .16, .5, .06, .05); this.game.vfx.shed('ink', low.position.toArray(), [-f.x, .3, -f.z], .5); void g
  }
  papers(dt) { const c = this.cutPaper; if (!c) return; c.t += dt; const f = this.at.ronin.f, h = c.low.userData.home, s = this.at.ronin.s; c.v += 5.2 * dt; c.s += c.v * dt; const d = Math.min(c.s, .92), k = clamp(c.t / .7); c.low.position.set(h.x - f.x * .22 * k + s.x * .16 * k, h.y - d, h.z - f.z * .22 * k + s.z * .16 * k); c.low.rotation.set(-.6 * k * f.z, 0, .6 * k * f.x + .35 * k); c.top.rotation.y = .16 * sin(c.t * 9) * Math.exp(-c.t * 2.2) }
  mend() { this.cutPaper = null; for (const k of ['paper_a', 'paper_b']) { const n = this.game.arena.nodes[k]; if (n) { n.position.copy(n.userData.home); n.rotation.set(0, 0, 0) } } }
  dispose() { this.show() }

  // -- cameras -------------------------------------------------------------------------------------------------------------------
  menuShot() { const S = this.m.screen, asp = () => this.game.camera.aspect; return (t, o) => { const a = asp(), need = 2 * Math.atan(Math.tan(31.5 * PI / 180) / a) * 180 / PI; o.p.set(.10 * sin(t * .22), 3.22 + .05 * sin(t * .31), -6.25 + .12 * sin(t * .17)); o.q.set(0, S.z + .62, -S.y); o.fov = clamp(need, 44, 78); o.dof = .0035; o.range = 7; o.focus = o.q } }
  cardShot(k) { const a = this.at[k], g = { outlaw: [3.55, -1.05, 1.30, 0, .32, 1.10], tempest: [3.75, .75, 1.35, 0, -.35, 1.22], hunter: [3.45, .95, 1.10, 0, -.34, 1.08], ronin: [3.70, -.85, 1.40, 0, .30, 1.20] }[k]; return { p: a.p(g[0], g[1], g[2]), q: a.p(g[3], g[4], g[5]), fov: 34 } }
  /** Camera on the rail. pos runs 0..3 along RAIL; it glides out over the workshop floor between stops. */
  rail(pos) {
    const i = clamp(Math.floor(pos), 0, 2), u = clamp(pos - i), k = ease.inOutCubic(u), A = this.cardShot(RAIL[i]), B = this.cardShot(RAIL[i + 1]), th = q => atan2(q.x, q.z); let a0 = th(A.p), a1 = th(B.p); if (i === 0) { a0 = a0 < 0 ? a0 : a0 - 2 * PI } if (i === 2 && a1 < a0) a1 += 2 * PI; if (i === 0 && a1 < a0) a1 += 2 * PI
    const r = lerp(Math.hypot(A.p.x, A.p.z), Math.hypot(B.p.x, B.p.z), k) + (i === 1 ? .35 : 0) * sin(PI * k), a = lerp(a0, a1, k), y = lerp(A.p.y, B.p.y, k) + .85 * sin(PI * k); const p = V(sin(a) * r, y, cos(a) * r), q = V().lerpVectors(A.q, B.q, k); const out = V(p.x, 0, p.z).normalize().multiplyScalar(r + 3.4); out.y = lerp(A.q.y, B.q.y, k); q.lerp(out, sin(PI * k) * .85); return { p, q, fov: 34 + 6 * sin(PI * k) }
  }
  closeShot(k) { const a = this.at[k], v = this.cast[k].v, s = { outlaw: [1.75, -.55, 1.42], tempest: [1.70, .60, 1.52], hunter: [1.65, .62, 1.30], ronin: [1.75, -.62, 1.45] }[k], P = a.p(...s); P.y += a.lift; return (t, o) => { const h = v.world('head', _c); o.p.copy(P).lerp(_a.set(h.x, h.y - .1, h.z), .12 * ease.out(clamp(t / .9))); o.q.copy(h); o.q.y -= .16; o.fov = 32; o.roll = k === 'outlaw' || k === 'ronin' ? 2 : -2; o.dof = .008; o.focus = h.clone(); o.range = 1.1 } }
}

// -- opening ---------------------------------------------------------------------------------------------------------------------------
export class Opening {
  constructor(game, st) { this.game = game; this.st = st; this.t = 0; this.cue = 0; this.done = false; this.cues = this.write() }
  write() {
    const G = this.game, S = this.st, A = G.arena, au = n => G.audio?.play(n), dir = G.dir, at = S.at, key = (a, b, f) => ({ from: a, to: b, f }), C = []
    const cut = (t, fn) => C.push([t, fn]), shot = f => dir.play(f, 0, 'opening')
    const dark = { house: .035, spots: .0, sign: 0, bulbs: 0, glow: .10, env: .1, tint: [.75, .85, 1.1], key: 0 }
    const solo = (k, o = {}) => A.setMood({ ...dark, house: .05, ['st_' + k]: 17, glow: 1, beam: .004, ...o, g_tank: k === 'tempest' ? 1 : .1, g_fluoro: k === 'hunter' ? 1 : .05, g_lantern: k === 'ronin' ? 1 : .05, g_crt: k === 'hunter' ? 1 : 0, g_dusk0: .06, g_dusk1: .06, g_dusk2: .06, g_dusk3: .06, g_dusk4: .06 }, .01)
    // 0.0  the switch, the projector, a beam full of dust
    cut(0, () => { A.setMood(dark, .01); S.show(); G.film.set('off'); G.light?.(0); shot((t, o) => { const u = ease.inOutCubic(clamp(t / 3.6)); o.p.set(lerp(1.35, .55, u), lerp(1.95, 2.35, u), lerp(12.2, 8.6, u)); o.q.set(lerp(0, 0, u), lerp(1.35, 2.55, u), lerp(8.2, -13, u * u)); o.fov = lerp(38, 33, u); o.dof = .008; o.focus = _b.set(0, 1.2, lerp(9.9, -8, u * u)); o.range = 3 }) })
    cut(.12, () => au('switch')); cut(.30, () => { au('projector_start'); G.audio?.ambience('projector', .5, .8) }); cut(1.0, () => { G.film.set('leader', { from: 3, k: 1 }); A.setMood({ ...dark, house: .09, beam: .20, scaffold: 2 }, .35) }); for (const t of [1.0, 2.0, 3.0]) cut(t, () => au('beep'))
    // each maker's bench: a macro, then the same line in a living fighter
    const seg = (t0, k, macro, live, opt) => {
      cut(t0, () => { S.show(k); opt.prep?.(); solo(k); G.film.set('blank', { k: .35 }); shot(macro); opt.sound?.() })
      cut(t0 + opt.m, () => { opt.start(); G.light?.(1, k); shot(live) })
    }
    const lin = (a, b) => (t, d) => { const u = clamp(t / d); return a.map((q, i) => lerp(q, b[i], u)) }
    // OUTLAW  clay maquette -> straps -> bag
    { const a = at.outlaw, c = S.cast.outlaw, mk = [.15, -1.75, 1.13], P = lin([mk[0] + .34, mk[1] + .22, 1.20], [mk[0] + .30, mk[1] - .06, 1.17]); seg(3.7, 'outlaw', (t, o) => { const [f, l, u] = P(t, .9); a.p(f, l, u, o.p); a.p(mk[0] + .02, mk[1] + .02 - .05 * t, 1.155, o.q); o.fov = 26; o.dof = .018; o.focus = o.q; o.range = .12 }, (t, o) => { const u = clamp(t / 1.75), w = smooth(.55, .95, t); a.p(lerp(1.15, 1.35, u), lerp(-.62, -.95, u), lerp(1.55, 1.42, u) + a.lift, o.p); a.p(lerp(.10, .42, w), lerp(.05, .55, w), lerp(1.62, 1.55, w) + a.lift, o.q); o.fov = lerp(30, 44, w); o.roll = -3 * w; o.dof = .006; o.range = 1.4 }, { m: .85, sound: () => au('kneed'), prep: () => { const b = V(...[S.m.bag[0], 0, -S.m.bag[1]]), d = b.clone().sub(a.o).setY(0).normalize(), yaw = atan2(d.x, d.z) - .124; c.p.at(b.x - d.x * 1.46, b.z - d.z * 1.46, yaw); c.p.y = c.p.py = FLOOR_Y + a.lift; c.p.play('entrance', { frame: 16, blend: 0 }); c.look = null; c.fresh = true }, start: () => c.p.play('entrance', { frame: 22, blend: 0 }) }) }
    // RONIN  brush tip -> drawn blade -> falling paper
    { const a = at.ronin, c = S.cast.ronin; seg(6.35, 'ronin', (t, o) => { const u = clamp(t / .9); a.p(lerp(-.62, -.72, u), lerp(-1.42, -1.02, u), .82 + a.lift, o.p); a.p(-.90, lerp(-1.24, -1.12, u), .66 + a.lift, o.q); o.fov = 26; o.dof = .018; o.focus = o.q; o.range = .14 }, (t, o) => { const u = clamp(t / 1.7), w = smooth(.35, .62, t); a.p(lerp(1.10, 2.55, w), lerp(-1.05, -.55, w), lerp(1.12, 1.25, w) + a.lift, o.p); a.p(lerp(.10, .55, w), lerp(.12, .30, w), lerp(1.02, 1.24, w) + a.lift, o.q); o.fov = lerp(30, 42, w); o.roll = 3 * (1 - w); o.dof = .007; o.range = 1.5; void u }, { m: .80, sound: () => { au('nib') }, prep: () => { S.mend(); const q = V(S.m.paper[0], 0, -S.m.paper[1]), d = q.clone().sub(a.o).setY(0).normalize(); c.p.at(q.x - d.x * 1.24, q.z - d.z * 1.24, atan2(d.x, d.z)); c.p.y = c.p.py = FLOOR_Y + a.lift; c.p.play('entrance', { frame: 20, blend: 0 }); c.fresh = true }, start: () => c.p.play('entrance', { frame: 24, blend: 0 }) }) }
    // HUNTER  hook and piston -> drop -> blades
    { const a = at.hunter, c = S.cast.hunter, drop = 2.5, pre = 20; seg(8.95, 'hunter', (t, o) => { const u = clamp(t / .8); a.p(lerp(.55, .42, u), lerp(1.42, 1.12, u), lerp(2.62, 2.42, u), o.p); a.p(-.2, .9, lerp(2.60, 2.40, u), o.q); o.fov = 28; o.dof = .014; o.focus = o.q; o.range = .22 }, (t, o) => { const w = smooth(.95, 1.45, t), y = c.p.y - FLOOR_Y - a.lift; a.p(lerp(2.35, 1.55, w), lerp(.95, .60, w), lerp(.38, .95, w) + a.lift, o.p); a.p(.05, 0, lerp(.75 + y * .75, 1.02, w) + a.lift, o.q); o.fov = lerp(46, 36, w); o.roll = -3; o.dof = .005; o.range = 1.6 }, { m: .75, sound: () => { au('piston'); G.audio?.play('chain', { when: .15, gain: .7 }) }, prep: () => { S.rest('hunter'); c.p.play('entrance', { frame: 0, blend: 0 }); c.p.rate = 0; c.p.y = c.p.py = FLOOR_Y + a.lift + drop; c.fresh = true }, start: () => { let n = 0; c.p.play('entrance', { frame: 0, blend: 0 }); c.p.rate = 0; c.fall = p => { n++; const T = (pre + 22) / 60, t = Math.min(n / 60, T); p.py = p.y; p.y = FLOOR_Y + a.lift + drop * Math.max(0, 1 - (t / T) ** 2); if (n === pre) p.rate = 1; if (n > pre + 24) { p.y = p.py = FLOOR_Y + a.lift; c.fall = null } } } }) }
    // TEMPEST  droplets -> ring of water
    { const a = at.tempest, c = S.cast.tempest; seg(11.95, 'tempest', (t, o) => { const u = clamp(t / .8); a.p(lerp(1.20, 1.02, u), lerp(-1.05, -.72, u), lerp(.30, .26, u), o.p); a.p(.35, lerp(-.42, -.30, u), .20, o.q); o.fov = 30; o.dof = .014; o.focus = o.q; o.range = .3 }, (t, o) => { const u = ease.out(clamp(t / 1.9)); a.p(lerp(2.75, 2.30, u), lerp(-.75, .55, u), lerp(.62, 1.10, u), o.p); a.p(.12, 0, lerp(1.32, 1.30, u) + a.lift, o.q); o.fov = lerp(48, 42, u); o.roll = 2 * (1 - u); o.dof = .005; o.range = 1.8 }, { m: .80, sound: () => { au('droplet'); G.audio?.play('droplet', { when: .34, rate: 1.2 }); for (const [w, x] of [[0, .32], [.34, .18], [.55, .5]]) G.later(w, () => { a.p(x, -.35 + x * .2, .2, _a); S.drop(_a.x, _a.z, .9); G.vfx.many(5, i => ({ x: _a.x, y: _a.y - .04, z: _a.z, vx: R.gauss() * .3, vy: .9 + R() * .7, vz: R.gauss() * .3, s: .016 + R() * .02, life: .5, spr: SPR.drop + (i & 3), c: HUE.foam, mode: 3, g: 9 })) }) }, prep: () => { c.p.at(a.o.x + a.f.x * .42, a.o.z + a.f.z * .42, a.yaw); const h = -.9; c.p.x += a.f.x * h; c.p.z += a.f.z * h; c.p.px = c.p.x; c.p.pz = c.p.z; c.p.y = c.p.py = FLOOR_Y + a.lift; c.p.play('entrance', { frame: 0, blend: 0 }); c.fresh = true; S.ringOn = true }, start: () => c.p.play('entrance', { frame: 10, blend: 0 }) }) }
    // the workshop lights up round the stage and the sign strikes
    cut(14.75, () => { S.show(...RAIL); for (const k of RAIL) if (k !== 'tempest') { S.rest(k) } else S.cast[k].p.play('idle', { blend: 20 }); G.light?.(0); A.setMood({ house: .30, spots: .25, sign: 0, bulbs: .4, beam: .03, tint: [.9, .95, 1.05] }, .3); G.film.set('blank', { k: .55 }); au('bulbs'); shot((t, o) => { const u = ease.inOutCubic(clamp(t / 3.1)); o.p.set(lerp(-3.2, 0, u), lerp(1.4, 4.05, u), lerp(2.2, 11.6, u)); o.q.set(lerp(-6.5, 0, u), lerp(.3, 1.35, u), lerp(1.6, -5, u)); o.fov = lerp(46, 43, u) }) })
    cut(15.35, () => { au('switch'); A.setMood({ house: 1, spots: 1, sign: 0, bulbs: 1, chase: 1, beam: .02 }, .5) }); cut(16.3, () => { au('sign_on'); A.setMood({ house: 1, spots: 1, sign: 1.35, bulbs: 1.2, chase: 1, beam: .02 }, .12) }); cut(16.9, () => A.setMood({ house: 1, spots: 1, sign: 1, bulbs: 1, chase: 0, beam: .02 }, .8))
    cut(18.0, () => { this.done = true })
    return C.sort((a, b) => a[0] - b[0])
  }
  update(dt) { this.t += dt; while (this.cue < this.cues.length && this.cues[this.cue][0] <= this.t) this.cues[this.cue++][1](); this.st.papers(dt); return !this.done }
}

/** Both fighters come up over the lip of the stage and walk to their marks. */
export class WalkOn {
  constructor(game, assets, ids) {
    this.game = game; this.t = 0; this.done = false; this.v = ids.map((id, i) => { const v = new FighterView(assets[id], { outline: game.pipe.q.outline }), p = new Puppet(assets[id].pack), s = i ? 1 : -1; if (i && ids[0] === ids[1]) v.u.uTint.value.setRGB(.62, .70, .92); game.scene.add(v.group); p.at(s * 6.35, .25 * s, s > 0 ? -PI / 2 : PI / 2); p.y = p.py = FLOOR_Y; p.play('jump', { blend: 0 }); p.state = 'intro'; return { v, p, s, vy: 0, st: 0, n: i ? -52 : 6, scarf: null } })
    const [A, B] = this.v, vault = (q, side) => (t, o) => { const x = q.v.x, u = clamp(t / 1.0); o.p.set(q.s * lerp(4.1, 3.5, u), lerp(.34, .62, u), side * lerp(2.5, 2.9, u)); o.q.set(x - q.s * .1, lerp(.35, 1.02, smooth(0, .55, t)) + q.v.y * .35, q.v.z); o.fov = 50; o.roll = -q.s * 3; o.dof = .004; o.range = 2.4; o.focus = _a.set(x, 1, q.v.z).clone() }
    const wide = (t, o) => { const u = ease.inOutCubic(clamp(t / 1.7)); o.p.set(lerp(1.5, 0, u), lerp(.55, 1.62, u), lerp(5.3, 6.35, u)); o.q.set(0, lerp(1.15, 1.05, u), 0); o.fov = lerp(50, 36, u); o.dof = .003; o.range = 3.4 }
    this.cams = [[0, () => game.dir.play(vault(A, 1), .35, 'walkon')], [1.02, () => game.dir.play(vault(B, 1), 0, 'walkon')], [2.0, () => game.dir.play(wide, 0, 'walkon')]]
  }
  tick() {
    for (const q of this.v) { const p = q.p; q.n++; if (q.n < 0) continue; p.tick()
      if (q.st === 0) { p.py = p.y; if (q.n < 4) continue; if (q.n === 4) { q.vy = 7.4; this.game.audio?.play('jump', { gain: .7, pan: q.s * .5 }) } q.vy -= 22 / 60; p.y += q.vy / 60; p.x -= q.s * 2.6 / 60; if (q.vy < -.5 && p.clipName !== 'fall') p.play('fall'); if (p.y <= 0 && q.vy < 0) { p.y = 0; q.st = 1; p.play('land'); this.game.audio?.play('land', { gain: .9, pan: q.s * .5 }); this.game.vfx.ringDust(p.x, 0, p.z, .55, .8); this.game.arena.jolt(p.x, p.z, .2) } } else if (q.st === 1 && p.f > 8) { q.st = 2; p.play('walk_f') } else if (q.st === 2) { if (Math.abs(p.x) <= 1.75 || (this.t > 3.1 && Math.abs(p.x) < 2.6)) { q.st = 3; p.play('idle', { blend: 12 }) } p.z *= .97; if (p.f === 3 || p.f === 18) this.game.audio?.play({ clay: 'step_boot', ink: 'step_sandal', steel: 'step_metal', water: 'step_water' }[q.v.medium], { gain: .5, pan: q.s * .3 }) } else if (q.st === 3) { p.x += (q.s * 1.35 - p.x) * .10 }
    }
    if (this.v.every(q => q.st === 3 && Math.abs(q.p.x - q.s * 1.35) < .04) && this.t > 3.3) this.done = true
  }
  frame(alpha, dt) { this.t += dt; while (this.cams.length && this.cams[0][0] <= this.t) this.cams.shift()[1](); const [A, B] = this.v; for (const [q, o] of [[A, B], [B, A]]) q.v.update(q.p, alpha, dt, { lookAt: o.v.bones.head.getWorldPosition(q.l ||= V()), floor: q.st === 0 ? FLOOR_Y : 0 }) }
  end() { for (const q of this.v) q.v.dispose() }
}
