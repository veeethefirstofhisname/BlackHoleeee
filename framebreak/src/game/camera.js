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

/** keys: [t, px,py,pz, tx,ty,tz, fov, roll?, dof?]; a repeated t is a cut. Positions are (along the attack, up, toward the camera side). */
export function keyed(keys, frame, out) {
  let i = 0; while (i < keys.length - 2 && keys[i + 1][0] <= frame) i++
  const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], span = b[0] - a[0], u = span > 0 ? clamp((frame - a[0]) / span) : 1, t = u * u * (3 - 2 * u) * .55 + u * .45
  for (let k = 1; k < 10; k++) out[k - 1] = lerp(a[k] ?? 0, b[k] ?? 0, t)
  return out
}

export const SUPER = {
  outlaw: [[0, -.35, .62, 1.75, .45, 1.22, 0, 40, -5, .006], [26, .05, .50, 1.55, .50, 1.28, 0, 36, -3, .006], [54, .10, .52, 1.62, .55, 1.32, 0, 36, -2, .004], [54, 1.95, .42, .85, .25, 1.35, 0, 40, 6, .004], [78, 1.75, .38, .95, .35, 1.55, 0, 42, 5, 0], [84, 1.70, .30, 1.45, .30, 1.00, 0, 44, 2, 0], [130, 1.95, .55, 2.30, .55, .85, 0, 42, 0, 0]],
  ronin: [[0, -.95, 1.15, 1.35, .75, 1.20, 0, 34, 4, .006], [26, -.70, .95, 1.55, .70, 1.18, 0, 34, 2, .004], [30, 2.55, .42, .90, .35, 1.22, 0, 36, -7, .004], [58, 2.30, .40, 1.15, .45, 1.20, 0, 36, -4, .004], [60, .50, .36, 2.65, .62, 1.15, 0, 40, 0, 0], [98, .55, .34, 2.95, .66, 1.25, 0, 42, 0, 0], [140, .60, .70, 3.40, .75, .95, 0, 40, 0, 0]],
  hunter: [[0, -.70, .55, 1.55, .55, 1.20, 0, 38, -6, .006], [24, -.30, .48, 1.75, .55, 1.20, 0, 38, -3, .004], [28, 1.85, .55, -.95, .30, 1.20, 0, 40, 6, .004], [56, 1.75, .50, -1.15, .40, 1.22, 0, 40, 4, .004], [60, .40, .32, 2.35, .50, 1.30, 0, 42, 0, 0], [92, .45, .30, 2.60, .52, 1.20, 0, 44, 0, 0], [130, .55, .75, 3.30, .75, 1.10, 0, 40, 0, 0]],
  tempest: [[0, -.60, .70, 1.65, .85, 1.25, 0, 38, 4, .006], [24, -.35, .52, 2.05, .95, 1.55, 0, 40, 2, .003], [30, .75, .28, 2.75, 1.05, 1.75, 0, 46, 0, 0], [84, 1.30, .30, 2.95, 1.10, 1.70, 0, 46, 0, 0], [94, 1.20, .28, 3.10, 1.25, 1.00, 0, 46, 0, 0], [140, 1.0, .80, 3.50, 1.05, .85, 0, 42, 0, 0]]
}

export class Director {
  constructor(camera) {
    this.cam = camera; this.p = V(0, 1.6, 7.5); this.q = V(0, 1.1, 0); this.fov = 30; this.roll = 0; this.dof = 0; this.focus = 6; this.range = 3
    this.g = { p: V(0, 1.6, 7.5), q: V(0, 1.1, 0), fov: 30, view: 0, d: 6.4, init: false }
    this.shot = null; this.blend = 1; this.blendT = 0; this.from = { p: V(), q: V(), fov: 30, roll: 0, dof: 0 }
    this.k = { x: 0, y: 0, vx: 0, vy: 0, f: 0, vf: 0, r: 0, vr: 0 }; this.trauma = 0; this.t = 0; this.rand = rng(9); this.shake = 1; this.side = 1
  }
  /** shot: (t, out, ctx) fills out.p, out.q, out.fov, out.roll, out.dof. blend 0 is a cut. */
  play(shot, blend = 0, name = '') { this.grab(); this.shot = shot; this.name = name; this.st = 0; this.blendT = blend; this.blend = blend > 0 ? 0 : 1 }
  release(blend = .55) { if (!this.shot) return; this.grab(); this.shot = null; this.name = ''; this.blendT = blend; this.blend = blend > 0 ? 0 : 1 }
  grab() { const f = this.from; f.p.copy(this.p); f.q.copy(this.q); f.fov = this.fov; f.roll = this.roll; f.dof = this.dof }
  /** Impulse along the blow. Only meaningful impacts call this. */
  kick(dir, power, fov = 0) {
    if (dir) { const [rx, rz] = [Math.cos(this.g.view), -Math.sin(this.g.view)]; const s = dir[0] * rx + dir[2] * rz; this.k.vx += s * power * 1.9; this.k.vy += -(.35 + (dir[1] || 0)) * power * .9; this.k.vr += -s * power * 2.2 }
    this.k.vf -= fov * 26; this.trauma = Math.min(1, this.trauma + power * .16)
  }
  game(dt, w, views, asp) {
    const g = this.g, [A, B] = views, dv = Math.atan2(Math.sin(w.view - g.view), Math.cos(w.view - g.view)), snap = !g.init
    g.view += snap ? dv : dv * (1 - Math.exp(-7 * dt))
    const rx = Math.cos(g.view), rz = -Math.sin(g.view), ox = Math.sin(g.view), oz = Math.cos(g.view)
    const ax = A.x * rx + A.z * rz, bx = B.x * rx + B.z * rz, ad = A.x * ox + A.z * oz, bd = B.x * ox + B.z * oz, sep = Math.abs(ax - bx), hi = Math.max(A.y, B.y, 0), lo = Math.min(A.y, B.y, 0)
    const f0 = 31, hw = Math.tan(f0 * D2R / 2) * asp, vw = Math.tan(f0 * D2R / 2)
    let need = Math.max((sep / 2 + .92) / hw, (hi - lo + 2.15) / 2 / vw) + Math.abs(ad - bd) * .35; need = clamp(need, 3.75, 9.4)
    const cx = (A.x + B.x) / 2, cz = (A.z + B.z) / 2, cd = (ad + bd) / 2, ty = 1.02 + hi * .42 + lo * .35
    g.d = snap ? need : damp(g.d, need, need > g.d ? 7.5 : 2.6, dt)
    _b.set(cx, ty, cz); if (snap) g.q.copy(_b); else g.q.lerp(_b, 1 - Math.exp(-(9 + 6 * Math.min(1, g.q.distanceTo(_b))) * dt))
    const h = 1.30 + (g.d - 3.7) * .085 + hi * .12
    _a.set(g.q.x + ox * g.d, h, g.q.z + oz * g.d)
    const r = Math.hypot(_a.x, _a.z), lim = reach(_a.x, _a.z); let d = g.d
    if (r > lim) { const u = ox, v = oz, b = g.q.x * u + g.q.z * v, c = g.q.x ** 2 + g.q.z ** 2 - lim * lim; d = Math.max(2.2, -b + Math.sqrt(Math.max(0, b * b - c))); _a.set(g.q.x + ox * d, h, g.q.z + oz * d) }
    if (snap) g.p.copy(_a); else g.p.lerp(_a, 1 - Math.exp(-13 * dt))
    const fov = clamp(2 * Math.atan(Math.tan(f0 * D2R / 2) * g.d / Math.max(d, .1)) / D2R, 28, 58); g.fov = snap ? fov : damp(g.fov, fov, 8, dt)
    g.init = true
  }
  cut() { this.g.init = false; this.k = { x: 0, y: 0, vx: 0, vy: 0, f: 0, vf: 0, r: 0, vr: 0 }; this.trauma = 0 }
  update(dt, ctx) {
    this.t += dt; const o = this.out ||= { p: V(), q: V(), fov: 30, roll: 0, dof: 0, focus: null, range: 3 }
    if (ctx.world) this.game(dt, ctx.world, ctx.views, this.cam.aspect)
    o.roll = 0; o.dof = 0; o.focus = null; o.range = 3
    if (this.shot) { this.st += dt; if (this.shot(this.st, o, ctx) === false) { this.release(ctx.releaseBlend ?? .55) } }
    if (!this.shot) { o.p.copy(this.g.p); o.q.copy(this.g.q); o.fov = this.g.fov; o.roll = 0; o.dof = ctx.gameDof || 0 }
    if (this.blend < 1) { this.blend = Math.min(1, this.blend + dt / this.blendT); const k = ease.inOutCubic(this.blend), f = this.from; this.p.lerpVectors(f.p, o.p, k); this.q.lerpVectors(f.q, o.q, k); this.fov = lerp(f.fov, o.fov, k); this.roll = lerp(f.roll, o.roll, k); this.dof = lerp(f.dof, o.dof, k) } else { this.p.copy(o.p); this.q.copy(o.q); this.fov = o.fov; this.roll = o.roll; this.dof = o.dof }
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
  /** Basis of an attack: origin at the attacker, x along the blow, z toward the side the gameplay camera is on. */
  frameOf(a, d) {
    const fx = Math.sin(a.yaw), fz = Math.cos(a.yaw), ox = Math.sin(this.g.view), oz = Math.cos(this.g.view); let sx = -fz, sz = fx; if (sx * ox + sz * oz < 0) { sx = -sx; sz = -sz }
    return { o: V(a.x, 0, a.z), fx, fz, sx, sz, at(x, y, z, out) { return out.set(this.o.x + fx * x + sx * z, y, this.o.z + fz * x + sz * z) } }
  }
  /** 0.3 s portrait while the super winds up. */
  windup(view, T = .30) {
    const f = this.frameOf(view); let hold = 0
    this.play((t, o) => {
      hold = Math.min(1, t / T); const h = view.world('head', _c); f.at(.95 - .12 * hold, h.y - .10, .62, o.p); o.p.x += view.x - f.o.x; o.p.z += view.z - f.o.z; o.q.copy(h); o.q.y -= .05; o.fov = 30 - 5 * hold; o.roll = -4 * f.sx; o.dof = .010; o.focus = h; o.range = .9
      return t < T
    }, 0, 'windup')
  }
  super(id, a, d, clock) {
    const f = this.frameOf(a), k = [], keys = SUPER[id]
    this.play((t, o) => { const fr = clock(); keyed(keys, fr, k); f.o.set(a.x, 0, a.z); f.at(k[0], k[1], k[2], o.p); f.at(k[3], k[4] + Math.max(0, d.y) * .35, k[5], o.q); const r = Math.hypot(o.p.x, o.p.z), l = reach(o.p.x, o.p.z) + .1; if (r > l) { o.p.x *= l / r; o.p.z *= l / r } o.fov = k[6]; o.roll = k[7] * (this.g.view > 0 ? 1 : 1); o.dof = k[8]; return true }, 0, 'super')
  }
  ko(v, w) {
    const ang0 = this.g.view, s = this.rand() < .5 ? 1 : -1, d0 = this.p.distanceTo(V(v.x, 1, v.z))
    this.play((t, o) => { const a = ang0 + s * (.25 + .16 * t), d = lerp(Math.min(4.4, d0), 3.3, ease.out(Math.min(1, t / 1.2))); _c.set(v.x, clamp(v.y + .9, .45, 2.2), v.z); if (w) _c.lerp(_a.set(w.x, .95, w.z), .30); o.q.copy(_c); o.p.set(_c.x + Math.sin(a) * d, .62 + .25 * t * .4, _c.z + Math.cos(a) * d); const r = Math.hypot(o.p.x, o.p.z), l = reach(o.p.x, o.p.z); if (r > l) { o.p.x *= l / r; o.p.z *= l / r } o.fov = 38; o.dof = .003; o.range = 3; return t < 2.6 }, .16, 'ko')
  }
  ringout(v, n) {
    this.play((t, o) => { _c.set(v.x, Math.max(v.y + .7, -.6), v.z); o.q.copy(_c); const a = Math.atan2(n[0], n[2]) + .75; o.p.set(n[0] * 5.0 + Math.sin(a) * 2.6, 1.9 - .3 * Math.min(1, t), n[2] * 5.0 + Math.cos(a) * 2.6); const r = Math.hypot(o.p.x, o.p.z), l = Math.min(7.6, reach(o.p.x, o.p.z) + 1.2); if (r > l) { o.p.x *= l / r; o.p.z *= l / r } o.fov = 44; return t < 2.6 }, .12, 'ringout')
  }
  victory(v) {
    const base = v.yaw, s = Math.sin(this.g.view - base) >= 0 ? 1 : -1
    this.play((t, o) => { const a = base + s * (.62 - .10 * t), d = 2.75 - .16 * Math.min(t, 4), c = v.world('chest', _c); o.q.set(v.x, lerp(1.12, c.y + .04, .4), v.z); o.p.set(v.x + Math.sin(a) * d, .78, v.z + Math.cos(a) * d); const r = Math.hypot(o.p.x, o.p.z), l = reach(o.p.x, o.p.z) + .15; if (r > l) { o.p.x *= l / r; o.p.z *= l / r } o.fov = 36; o.dof = .006; o.focus = v.world('head', _b).clone(); o.range = 1.6; return true }, .5, 'victory')
  }
  /** Round one: crane down from the lamps to the fighters. Later rounds: a short push. */
  intro(first) {
    const T = first ? 1.55 : .8
    this.play((t, o) => { const u = ease.inOutCubic(Math.min(1, t / T)), g = this.g; o.p.copy(g.p); o.q.copy(g.q); o.p.y += (1 - u) * (first ? 1.9 : .5); const k = 1 + (1 - u) * (first ? .20 : .22); o.p.x = g.q.x + (o.p.x - g.q.x) * k; o.p.z = g.q.z + (o.p.z - g.q.z) * k; const a = (1 - u) * (first ? .50 : -.12), dx = o.p.x - g.q.x, dz = o.p.z - g.q.z; o.p.x = g.q.x + dx * Math.cos(a) + dz * Math.sin(a); o.p.z = g.q.z - dx * Math.sin(a) + dz * Math.cos(a); o.q.y += (1 - u) * .2; o.fov = g.fov + (1 - u) * 4; return t < T }, 0, 'intro')
  }
}

/** Replay cameras: chosen ahead of time because the whole fight is already known. */
export const REPLAY = {
  low: (seed) => (t, o, c) => { const g = c.dir.g, a = g.view + (seed % 2 ? .42 : -.42) + Math.sin(t * .22) * .12, [A, B] = c.views, sep = Math.hypot(A.x - B.x, A.z - B.z); mid(o.q, A, B, .95); const d = clamp(sep * .82 + 1.9, 2.6, 5.2); o.p.set(o.q.x + Math.sin(a) * d, .34, o.q.z + Math.cos(a) * d); fence(o.p); o.fov = 42; o.roll = seed % 2 ? 2 : -2; o.dof = .004; o.range = 2.4 },
  orbit: (seed) => (t, o, c) => { const s = seed % 2 ? 1 : -1, a = c.dir.g.view + s * (-.7 + t * .24), [A, B] = c.views, sep = Math.hypot(A.x - B.x, A.z - B.z); mid(o.q, A, B, 1.05); const d = clamp(sep * .9 + 2.5, 3.2, 5.6); o.p.set(o.q.x + Math.sin(a) * d, 1.15 + .1 * Math.sin(t * .4), o.q.z + Math.cos(a) * d); fence(o.p); o.fov = 38 },
  shoulder: (seed) => (t, o, c) => { const [A, B] = seed % 2 ? c.views : [...c.views].reverse(), yaw = Math.atan2(B.x - A.x, B.z - A.z), s = seed % 4 < 2 ? 1 : -1, a = yaw + Math.PI + s * .42, d = 2.0; o.p.set(A.x + Math.sin(a) * d, 1.52 + Math.max(0, A.y), A.z + Math.cos(a) * d); fence(o.p); o.q.set(lerp(A.x, B.x, .72), 1.12 + B.y * .5, lerp(A.z, B.z, .72)); o.fov = 40; o.dof = .009; const f = t < 1.2 ? A : B; o.focus = f.world('head', V()); if (t > 1.0 && t < 1.7) { const k = smooth(1, 1.7, t); o.focus = A.world('head', V()).lerp(B.world('head', V()), k) } o.range = 1.4 },   // rack focus from one to the other
  long: (seed) => (t, o, c) => { const g = c.dir.g, a = g.view + (seed % 2 ? .16 : -.16); mid(o.q, ...c.views, 1.02); const d = 7.4; o.p.set(o.q.x + Math.sin(a) * d, 1.25, o.q.z + Math.cos(a) * d); fence(o.p); const [A, B] = c.views, sep = Math.hypot(A.x - B.x, A.z - B.z); o.fov = clamp(sep * 7 + 14, 20, 40); o.dof = .005; o.range = 2 }
}
function mid(o, A, B, y) { return o.set((A.x + B.x) / 2, y + Math.max(A.y, B.y, 0) * .45, (A.z + B.z) / 2) }
function fence(p) { const r = Math.hypot(p.x, p.z), l = reach(p.x, p.z); if (r > l) { p.x *= l / r; p.z *= l / r } }
