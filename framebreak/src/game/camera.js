// Camera director. One gameplay camera that always frames both fighters, plus short authored shots it cuts or eases to.
import * as THREE from 'three'
import { clamp, damp, lerp, smooth, ease, rng } from '../core/math.js'

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D2R = Math.PI / 180
const _a = V(), _b = V(), _c = V(), UP = V(0, 1, 0)

/** How far out a camera may stand at each bearing: the scaffold closes the back of the stage. */
export function reach(x, z) {
  const back = Math.atan2(-z, x) / D2R                                  // 90 is straight behind the stage
  const k = smooth(28, 42, back) * (1 - smooth(138, 152, back))
  return lerp(8.5, 5.45, k)
}

/** Pull a camera in until nothing of the scaffold wall stands between it and what it looks at. */
export function clear(p, q, r = 5.45) {
  const dx = p.x - q.x, dz = p.z - q.z, a = dx * dx + dz * dz, b = q.x * dx + q.z * dz, c = q.x * q.x + q.z * q.z - r * r
  if (p.x * p.x + p.z * p.z <= r * r || a < 1e-6) return p
  const disc = b * b - a * c; if (disc <= 0) return p
  const t = (-b + Math.sqrt(disc)) / a; if (t <= 0 || t >= 1) return p                       // where the line of sight leaves the ring
  const x = q.x + dx * t, z = q.z + dz * t, back = Math.atan2(-z, x) / D2R, k = smooth(29, 40, back) * (1 - smooth(140, 151, back))
  p.x = lerp(p.x, x, k); p.z = lerp(p.z, z, k); return p
}

/** keys: [t, px,py,pz, tx,ty,tz, fov, roll?, dof?]; a repeated t is a cut. Positions are (along the attack, up, toward the camera side). */
export function keyed(keys, frame, out) {
  let i = 0; while (i < keys.length - 2 && keys[i + 1][0] <= frame) i++
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], span = b[0] - a[0], u = span > 0 ? clamp((frame - a[0]) / span) : 1, t = u * u * (3 - 2 * u) * .55 + u * .45
  for (let k = 1; k < 10; k++) out[k - 1] = lerp(a[k] ?? 0, b[k] ?? 0, t)
  return out
}

export const SUPER = {
  outlaw: [[0, -.35, .62, 1.75, .45, 1.22, 0, 40, -5, .006], [26, .05, .50, 1.55, .50, 1.28, 0, 36, -3, .006], [54, .10, .52, 1.62, .55, 1.32, 0, 36, -2, .004], [54, 1.95, .40, 1.75, .38, 1.35, 0, 42, 6, .004], [78, 1.80, .36, 1.70, .42, 1.60, 0, 44, 5, 0], [84, 1.45, .30, 1.95, .42, 1.05, 0, 46, 2, 0], [130, 1.75, .60, 2.50, .60, .85, 0, 42, 0, 0]],
  ronin: [[0, -.55, .95, 2.45, .72, 1.22, 0, 40, 4, .003], [26, -.20, .78, 2.40, .70, 1.18, 0, 40, 2, .003], [30, 2.25, .42, 1.75, .55, 1.20, 0, 40, -7, .003], [58, 2.00, .40, 1.95, .58, 1.18, 0, 40, -4, .003], [60, .58, .34, 2.75, .66, 1.18, 0, 44, 0, 0], [98, .62, .32, 3.05, .68, 1.32, 0, 46, 0, 0], [140, .66, .70, 3.40, .75, .95, 0, 42, 0, 0]],
  hunter: [[0, -.70, .55, 1.65, .55, 1.20, 0, 40, -6, .005], [24, -.30, .48, 1.80, .55, 1.20, 0, 40, -3, .004], [28, 1.95, .52, 1.55, .42, 1.20, 0, 42, 6, .004], [56, 1.75, .46, 1.75, .45, 1.22, 0, 42, 4, .003], [60, .45, .32, 2.45, .50, 1.30, 0, 44, 0, 0], [92, .48, .30, 2.70, .52, 1.20, 0, 46, 0, 0], [130, .60, .75, 3.30, .75, 1.10, 0, 42, 0, 0]],
  tempest: [[0, -.60, .70, 1.75, .85, 1.25, 0, 40, 4, .005], [24, -.35, .52, 2.15, .95, 1.55, 0, 42, 2, .003], [30, .75, .28, 2.90, 1.05, 1.70, 0, 48, 0, 0], [84, 1.30, .30, 3.10, 1.10, 1.66, 0, 48, 0, 0], [94, 1.20, .28, 3.20, 1.25, 1.00, 0, 48, 0, 0], [140, 1.0, .80, 3.60, 1.05, .85, 0, 44, 0, 0]]
}

const LEAD = { hunter: -1 }, BULK = { outlaw: .42, ronin: .1 }               // everyone leads with the left foot except the Hunter
const FACES = [[.95, .62], [.60, .98], [.22, 1.13], [-.28, 1.10], [.95, -.62], [.60, -.98]]                  // portrait angles, best first: (toward the opponent, toward the open side)

export class Director {
  constructor(camera) {
    this.cam = camera; this.p = V(0, 1.6, 7.5); this.q = V(0, 1.1, 0); this.fov = 30; this.roll = 0; this.dof = 0; this.focus = 6; this.range = 3
    this.g = { p: V(0, 1.6, 7.5), q: V(0, 1.1, 0), fov: 30, view: 0, d: 6.4, init: false }
    this.shot = null; this.blend = 1; this.blendT = 0; this.from = { p: V(), q: V(), fov: 30, roll: 0, dof: 0 }
    this.k = { x: 0, y: 0, vx: 0, vy: 0, f: 0, vf: 0, r: 0, vr: 0 }; this.trauma = 0; this.t = 0; this.rand = rng(9); this.shake = 1; this.side = 1
  }
  /** shot: (t, out, ctx) fills out.p, out.q, out.fov, out.roll, out.dof. blend 0 is a cut. */
  play(shot, blend = 0, name = '') { this.grab(); this.orbit = false; this.shot = shot; this.name = name; this.st = 0; this.blendT = blend; this.blend = blend > 0 ? 0 : 1 }
  release(blend = .55) { if (!this.shot) return; this.grab(); this.orbit = this.name === 'super' || this.name === 'windup'; if (this.orbit && blend) { const a = Math.atan2(this.p.x - this.q.x, this.p.z - this.q.z), d = Math.atan2(Math.sin(this.g.view - a), Math.cos(this.g.view - a)); blend += Math.abs(d) * .14 } this.shot = null; this.name = ''; this.blendT = blend; this.blend = blend > 0 ? 0 : 1 }
  grab() { const f = this.from; f.p.copy(this.p); f.q.copy(this.q); f.fov = this.fov; f.roll = this.roll; f.dof = this.dof }
  /** Impulse along the blow. Only meaningful impacts call this. */
  kick(dir, power, fov = 0) {
    if (dir) { const [rx, rz] = [Math.cos(this.g.view), -Math.sin(this.g.view)]; const s = dir[0] * rx + dir[2] * rz; this.k.vx += s * power * 1.9; this.k.vy += -(.35 + (dir[1] || 0)) * power * .9; this.k.vr += -s * power * 2.2 }
    this.k.vf -= fov * 26; this.trauma = Math.min(1, this.trauma + power * .16)
  }
  game(dt, w, views, asp) {
    const g = this.g, [A, B] = views, dv = Math.atan2(Math.sin(w.view - g.view), Math.cos(w.view - g.view)), snap = !g.init
    g.view += snap ? dv : dv * (1 - Math.exp(-7 * dt))
    // at arm's length one body can hide the other: swing a few degrees so the slimmer fighter, or the one whose chest faces the lens, stands nearer
    const lat = (A.x - B.x) * Math.cos(g.view) - (A.z - B.z) * Math.sin(g.view), shows = v => (LEAD[v.name] || 1) * (-Math.cos(v.yaw) * Math.sin(g.view) + Math.sin(v.yaw) * Math.cos(g.view)) * .6 - (BULK[v.name] || 0)
    const lean = clamp((shows(A) - shows(B)) * 2.5, -1, 1) * Math.sign(lat || 1) * (1 - smooth(1.05, 1.9, Math.hypot(A.x - B.x, A.z - B.z))) * 17 * D2R; g.lean = snap ? 0 : damp(g.lean || 0, lean, 2.4, dt)
    const vv = g.view + g.lean, rx = Math.cos(vv), rz = -Math.sin(vv), ox = Math.sin(vv), oz = Math.cos(vv)
    const ax = A.x * rx + A.z * rz, bx = B.x * rx + B.z * rz, ad = A.x * ox + A.z * oz, bd = B.x * ox + B.z * oz, sep = Math.abs(ax - bx), hi = Math.max(A.y, B.y, 0), lo = Math.min(A.y, B.y, 0)
    const f0 = 31, hw = Math.tan(f0 * D2R / 2) * asp, vw = Math.tan(f0 * D2R / 2)
    const top = hi + 1.98, bot = Math.min(lo, 0) - .12, spanY = (top - bot) / .84                       // the top eighth belongs to the HUD
    let need = Math.max((sep / 2 + .92) / hw, spanY / 2 / vw) + Math.abs(ad - bd) * .35; need = clamp(need, 3.75, 9.4)
    const cx = (A.x + B.x) / 2, cz = (A.z + B.z) / 2, cd = (ad + bd) / 2, ty = Math.max(1.02 + lo * .35, hi > .02 ? top - spanY * .84 * .5 + (spanY * .08) - .06 : 0)
    g.d = snap ? need : damp(g.d, need, need > g.d ? 7.5 : 2.6, dt)
    _b.set(cx, ty, cz); if (snap) g.q.copy(_b); else g.q.lerp(_b, 1 - Math.exp(-(9 + 6 * Math.min(1, g.q.distanceTo(_b))) * dt))
    const h = 1.30 + (g.d - 3.7) * .085 + hi * .12
    let d = Math.min(g.d, Math.max(2.3, -(g.q.x * ox + g.q.z * oz) + Math.sqrt(Math.max(0, (g.q.x * ox + g.q.z * oz) ** 2 - (g.q.x ** 2 + g.q.z ** 2 - 8.5 * 8.5)))))
    _a.set(g.q.x + ox * d, h, g.q.z + oz * d); clear(_a, g.q); d = Math.max(2.0, Math.hypot(_a.x - g.q.x, _a.z - g.q.z))
    if (snap) g.p.copy(_a); else g.p.lerp(_a, 1 - Math.exp(-13 * dt))
    const fov = clamp(2 * Math.atan(Math.tan(f0 * D2R / 2) * g.d / Math.max(d, .1)) / D2R, 28, 66); g.fov = snap ? fov : damp(g.fov, fov, 8, dt)
    g.init = true
  }
  cut() { this.g.init = false; this.k = { x: 0, y: 0, vx: 0, vy: 0, f: 0, vf: 0, r: 0, vr: 0 }; this.trauma = 0 }
  update(dt, ctx) {
    this.t += dt; const o = this.out ||= { p: V(), q: V(), fov: 30, roll: 0, dof: 0, focus: null, range: 3 }
    if (ctx.world) this.game(dt, ctx.world, ctx.views, this.cam.aspect)
    o.roll = 0; o.dof = 0; o.focus = null; o.range = 3
    if (this.shot) { this.st += dt; if (this.shot(this.st, o, ctx) === false) { this.release(ctx.releaseBlend ?? .55) } }
    if (!this.shot) { o.p.copy(this.g.p); o.q.copy(this.g.q); o.fov = this.g.fov; o.roll = 0; o.dof = ctx.gameDof || 0 }
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + dt / this.blendT); const k = ease.inOutCubic(this.blend), f = this.from; this.q.lerpVectors(f.q, o.q, k); const a0 = Math.atan2(f.p.x - f.q.x, f.p.z - f.q.z), a1 = Math.atan2(o.p.x - o.q.x, o.p.z - o.q.z), da = Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0)); if (Math.abs(da) > .9 && this.orbit) { const a = a0 + da * k, r = lerp(Math.hypot(f.p.x - f.q.x, f.p.z - f.q.z), Math.hypot(o.p.x - o.q.x, o.p.z - o.q.z), k) + .5 * Math.sin(Math.PI * k); this.p.set(this.q.x + Math.sin(a) * r, lerp(f.p.y, o.p.y, k), this.q.z + Math.cos(a) * r); fence(this.p, this.q) } else this.p.lerpVectors(f.p, o.p, k); this.fov = lerp(f.fov, o.fov, k); this.roll = lerp(f.roll, o.roll, k); this.dof = lerp(f.dof, o.dof, k) } else { this.p.copy(o.p); this.q.copy(o.q); this.fov = o.fov; this.roll = o.roll; this.dof = o.dof }
    // springy impulse, never a constant wobble
    const k = this.k, h = Math.min(dt, .033); for (const [a, v, s, c] of [['x', 'vx', 420, 22], ['y', 'vy', 420, 22], ['f', 'vf', 260, 20], ['r', 'vr', 300, 20]]) { k[v] += (-s * k[a] - c * k[v]) * h; k[a] += k[v] * h }
    this.trauma = Math.max(0, this.trauma - dt * 3.2); const tr = this.trauma ** 2 * this.shake, n = (s, f) => Math.sin(this.t * f + s) * Math.sin(this.t * f * .73 + s * 2.1)
    const cam = this.cam; cam.position.copy(this.p); cam.up.copy(UP); cam.lookAt(this.q)
    const d = this.p.distanceTo(this.q), m = d * .05 * this.shake
    _a.set(1, 0, 0).applyQuaternion(cam.quaternion); _b.set(0, 1, 0).applyQuaternion(cam.quaternion)
    const sx = k.x * m + tr * n(1, 61) * d * .010, sy = k.y * m + tr * n(4, 67) * d * .010
    cam.position.addScaledVector(_a, sx).addScaledVector(_b, sy); _c.copy(this.q).addScaledVector(_a, sx * .55).addScaledVector(_b, sy * .55); cam.lookAt(_c)
    cam.rotateZ((this.roll + k.r * .35 * this.shake) * D2R)
    cam.fov = clamp(this.fov + k.f * this.shake, 8, 90); cam.updateProjectionMatrix(); cam.updateMatrixWorld()
    this.focus = o.focus ? cam.position.distanceTo(o.focus) : d; this.range = o.range
  }
  // -- authored shots ------------------------------------------------------------------------------------------
  /** Basis of an attack: origin at the attacker, x along the blow, z toward the open side of the stance, where chest and face are. */
  frameOf(a) {
    const fx = Math.sin(a.yaw), fz = Math.cos(a.yaw), l = LEAD[a.name] || 1, sx = -fz * l, sz = fx * l
    return { o: V(a.x, 0, a.z), fx, fz, sx, sz, at(x, y, z, out) { return out.set(this.o.x + fx * x + sx * z, y, this.o.z + fz * x + sz * z) } }
  }
  /** Where to film a super from: the open side of the stance, unless the set stands there; and a portrait angle the other body does not block. */
  plan(id, a, d) {
    const f = this.frameOf(a), room = s => { let m = 1; for (const k of SUPER[id]) { f.at(k[1], k[2], k[3] * s, _a); f.at(k[4], k[5], k[6] * s, _b); const w = _a.distanceTo(_b); fence(_a, _b); m = Math.min(m, _a.distanceTo(_b) / w) } return m }
    const r = room(1), s = this.flip = r > .84 || r >= room(-1) ? 1 : -1, h = a.world('head', V()), P = d ? ['head', 'chest', 'pelvis', 'calf_l', 'calf_r'].map(b => d.world(b, V())) : []
    const see = ([x, z]) => { f.at(x, h.y - .1, z * s, _a); let m = 9; for (const p of P) { _b.copy(h).sub(_a); const u = clamp(_c.copy(p).sub(_a).dot(_b) / _b.lengthSq()); m = Math.min(m, _a.addScaledVector(_b, u).distanceTo(p)); f.at(x, h.y - .1, z * s, _a) } return m }
    this.face = FACES.find(c => see(c) > .48) || FACES.reduce((b, c) => see(c) > see(b) ? c : b); return s * (LEAD[a.name] || 1)
  }
  /** 0.3 s portrait while the super winds up. */
  windup(view, T = .30) {
    const f = this.frameOf(view), [fx, fz] = this.face || FACES[0], n = this.flip || 1; let hold = 0
    this.play((t, o) => {
      hold = Math.min(1, t / T); const h = view.world('head', _c); f.at(fx * (1 - .12 * hold), h.y - .10, fz * n * (1 - .06 * hold), o.p); o.p.x += view.x - f.o.x; o.p.z += view.z - f.o.z; o.q.copy(h); o.q.y -= .05; o.fov = 30 - 5 * hold; o.roll = -4 * n; o.dof = .010; o.focus = h; o.range = .9
      return t < T
    }, 0, 'windup')
  }
  super(id, a, d, clock) {
    const f = this.frameOf(a), k = [], keys = SUPER[id], n = this.flip || 1
    this.play((t, o) => { const fr = clock(); keyed(keys, fr, k); f.o.set(a.x, 0, a.z); f.at(k[0], k[1], k[2] * n, o.p); f.at(k[3], k[4] + Math.max(0, d.y) * .35, k[5] * n, o.q); fence(o.p, o.q); o.fov = k[6]; o.roll = k[7] * n * (LEAD[id] || 1); o.dof = k[8]; return true }, 0, 'super')
  }
  ko(v, w) {
    const ang0 = this.g.view, s = this.rand() < .5 ? 1 : -1, tan = Math.tan(19 * D2R); let d = Math.min(5.4, this.p.distanceTo(V(v.x, 1, v.z))), h = null
    this.play((t, o, c) => { // both bodies stay in frame however high the last blow threw one of them
      const x1 = w ? w.x : v.x, z1 = w ? w.z : v.z, y1 = w ? w.y : 0, sep = Math.hypot(v.x - x1, v.z - z1), top = Math.max(v.y, y1) + 1.92, lo = Math.min(v.y, y1, 0) - .1, need = clamp(Math.max((sep / 2 + 1.05) / (tan * this.cam.aspect), (top - lo + .55) / 2 / tan), 3.4, 7.6); d = damp(d, need, need > d ? 10 : 2.4, 1 / 60)
      const k = w ? .44 : 0, a = ang0 + s * (.18 + .13 * t); _c.set(lerp(v.x, x1, k), (top + lo) / 2 + .14, lerp(v.z, z1, k)); h ||= _c.clone(); h.lerp(_c, .22); o.q.copy(h); o.p.set(h.x + Math.sin(a) * d, clamp(h.y - .45, .5, 1.6), h.z + Math.cos(a) * d); fence(o.p, o.q); o.fov = 38; o.dof = .002; o.range = 3; return t < 2.9 }, .16, 'ko')
  }
  ringout(v, n) {
    this.play((t, o) => { const u = Math.min(1, t / 1.1), a = Math.atan2(n[0], n[2]) + .95, k = V(n[0] * 6.6, 0, n[2] * 6.6); _c.set(lerp(v.x, k.x, u * .3), Math.max(v.y + .55, -.75), lerp(v.z, k.z, u * .3)); o.q.copy(_c); o.p.set(n[0] * 4.9 + Math.sin(a) * 2.3, lerp(1.5, 1.05, u), n[2] * 4.9 + Math.cos(a) * 2.3); fence(o.p, o.q); o.fov = 46; o.dof = .002; return t < 2.9 }, .12, 'ringout')
  }
  victory(v, l) {
    const base = v.yaw, at = q => V(v.x + Math.sin(base + q * .62) * 2.6, 0, v.z + Math.cos(base + q * .62) * 2.6), near = q => { if (!l) return 9; const p = at(q), ux = v.x - p.x, uz = v.z - p.z, t = clamp(((l.x - p.x) * ux + (l.z - p.z) * uz) / (ux * ux + uz * uz)); return Math.hypot(l.x - p.x - ux * t, l.z - p.z - uz * t) - (Math.hypot(p.x, p.z) > reach(p.x, p.z) ? .6 : 0) }
    const s = near(1) > near(-1) ? 1 : -1; this.side = s
    this.play((t, o) => { const a = base + s * (.62 - .10 * Math.min(t, 5)), d = 2.75 - .16 * Math.min(t, 4), c = v.world('chest', _c); o.q.set(v.x, lerp(1.12, c.y + .04, .4), v.z); o.p.set(v.x + Math.sin(a) * d, .92, v.z + Math.cos(a) * d); fence(o.p, o.q); o.fov = 36; o.dof = .006; o.focus = v.world('head', _b).clone(); o.range = 1.6; return true }, .5, 'victory')
  }
  /** Round one: crane down from the lamps to the fighters. Later rounds: a short push. */
  intro(first) {
    const T = first ? 1.55 : .8
    this.play((t, o) => { const u = ease.inOutCubic(Math.min(1, t / T)), g = this.g; o.p.copy(g.p); o.q.copy(g.q); o.p.y += (1 - u) * (first ? 1.9 : .5); const k = 1 + (1 - u) * (first ? .20 : .22); o.p.x = g.q.x + (o.p.x - g.q.x) * k; o.p.z = g.q.z + (o.p.z - g.q.z) * k; const a = (1 - u) * (first ? .50 : -.12), dx = o.p.x - g.q.x, dz = o.p.z - g.q.z; o.p.x = g.q.x + dx * Math.cos(a) + dz * Math.sin(a); o.p.z = g.q.z - dx * Math.sin(a) + dz * Math.cos(a); o.q.y += (1 - u) * .2; o.fov = g.fov + (1 - u) * 4; return t < T }, 0, 'intro')
  }
}

/** Stand at a bearing from the target. If the set leaves too little room there, the whole shot moves to the far side; what is still missing is made up with a wider lens. */
function stand(st, o, a, d, y, fov) {
  const put = q => { o.p.set(o.q.x + Math.sin(q) * d, y, o.q.z + Math.cos(q) * d); fence(o.p, o.q); return Math.hypot(o.p.x - o.q.x, o.p.z - o.q.z) }
  if (st.far === undefined) { const n = put(a); st.far = n < d * .8 && put(a + Math.PI) > n }
  const r = put(st.far ? a + Math.PI : a), w = 2 * Math.atan(Math.tan(fov * D2R / 2) * d / Math.max(r, .5)) / D2R; o.fov = Math.min(64, st.fov = st.fov === undefined ? w : damp(st.fov, w, 6, 1 / 60))
}
const apart = c => Math.hypot(c.views[0].x - c.views[1].x, c.views[0].z - c.views[1].z)

/** Replay cameras: chosen ahead of time because the whole fight is already known. */
export const REPLAY = {
  low: (seed, st = {}) => (t, o, c) => { mid(o.q, ...c.views, .95); stand(st, o, c.dir.g.view + (seed % 2 ? .42 : -.42) + Math.sin(t * .22) * .12, clamp(apart(c) * .82 + 1.9, 2.6, 5.2), .34, 42); o.roll = seed % 2 ? 2 : -2; o.dof = .004; o.range = 2.4 },
  orbit: (seed, st = {}) => (t, o, c) => { mid(o.q, ...c.views, 1.05); stand(st, o, c.dir.g.view + (seed % 2 ? 1 : -1) * (-.7 + t * .24), clamp(apart(c) * .9 + 2.5, 3.2, 5.6), 1.15 + .1 * Math.sin(t * .4), 38) },
  shoulder: (seed, st = {}) => (t, o, c) => {
    const s = seed % 4 < 2 ? 1 : -1, d = 2.15, put = ([A, B]) => { const a = Math.atan2(B.x - A.x, B.z - A.z) + Math.PI + s * .42; o.p.set(A.x + Math.sin(a) * d, 1.52 + Math.max(0, A.y), A.z + Math.cos(a) * d); o.q.set(lerp(A.x, B.x, .72), 1.12 + B.y * .5, lerp(A.z, B.z, .72)); fence(o.p, o.q); return Math.hypot(o.p.x - A.x, o.p.z - A.z) }
    if (!st.v) { const v = seed % 2 ? [...c.views] : [...c.views].reverse(), w = [...v].reverse(); st.v = put(v) > d * .85 || put(v) >= put(w) ? v : w }        // over whichever shoulder has room behind it
    const [A, B] = st.v; put(st.v); o.fov = 40; o.dof = .009; o.focus = (t < 1.2 ? A : B).world('head', V()); if (t > 1.0 && t < 1.7) o.focus = A.world('head', V()).lerp(B.world('head', V()), smooth(1, 1.7, t)); o.range = 1.4      // rack focus from one to the other
  },
  long: (seed, st = {}) => (t, o, c) => { mid(o.q, ...c.views, 1.02); stand(st, o, c.dir.g.view + (seed % 2 ? .16 : -.16), 7.4, 1.25, clamp(apart(c) * 7 + 14, 20, 40)); o.dof = .005; o.range = 2 }
}
function mid(o, A, B, y) { return o.set((A.x + B.x) / 2, y + Math.max(A.y, B.y, 0) * .45, (A.z + B.z) / 2) }
function fence(p, q) { const r = Math.hypot(p.x, p.z), l = 8.4; if (r > l) { p.x *= l / r; p.z *= l / r } if (q) clear(p, q); return p }
