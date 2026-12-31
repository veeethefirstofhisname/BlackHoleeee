// Cloth, hair and cords: Verlet joint chains that chase the animated pose, collide with body capsules and turn back into bone rotations.
import * as THREE from 'three'

const B = (p, v = new THREE.Vector3()) => v.set(p[0], p[2], -p[1])          // Blender -> three
const _m = new THREE.Matrix4(), _a = new THREE.Vector3(), _b = new THREE.Vector3(), _c = new THREE.Vector3(), _d = new THREE.Vector3(), _e = new THREE.Vector3(), _q = new THREE.Quaternion(), _r = new THREE.Quaternion(), _w = new THREE.Quaternion(), _p = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0)

// how strongly each kind of piece holds its tailored shape against gravity (per 1/60 s, scaled by the exported stiffness)
const HOLD = { skirt: .13, leg: 1.3, sleeve: .11, cord: .3, hair: .40 }
const LEASH = { leg: .055, skirt: .55, sleeve: .34 }          // metres a joint may stray from the tailored pose, growing down the chain
const PAD = { tempest: .052, ronin: .02 }
const SLACK = { leg: .5, skirt: .88 }                    // cloth cannot stretch but it can crumple: a segment may shorten to this much of its length (behind a bent knee, for one)
const BEND = Math.cos(75 * Math.PI / 180)            // furthest a cloth segment turns from its tailored direction
const SOFT = .35, GRIP = .55           // how much of a cross link is corrected per pass; how much speed cloth loses while it rests on a body

export class Chains {
  constructor(view) {
    this.view = view
    const meta = view.meta, bone = n => view.bones[n], inv = {}
    view.model.updateMatrixWorld(true)
    const root = _m.copy(view.model.matrixWorld).invert().clone()
    const rest = n => inv[n] ||= new THREE.Matrix4().multiplyMatrices(root, bone(n).matrixWorld).invert()
    this.caps = meta.capsules.filter(c => bone(c.bone)).map(c => ({ bone: bone(c.bone), a: new THREE.Vector3(0, c.a, 0), b: new THREE.Vector3(0, c.b, 0), ra: c.ra, rb: c.rb, A: new THREE.Vector3(), B: new THREE.Vector3(), ra0: new THREE.Vector3().applyMatrix4(_m.copy(rest(c.bone)).invert()), }))
    for (const c of this.caps) { const M = _m.copy(rest(c.bone.name)).invert(); c.R0 = c.a.clone().applyMatrix4(M); c.R1 = c.b.clone().applyMatrix4(M) }
    this.chains = []; this.n = 0
    const rings = {}
    for (const c of meta.chains) {
      if (!bone(c.parent) || c.bones.some(b => !bone(b))) continue
      const J = c.joints.map(j => B(j)), o = { ...c, start: this.n, count: J.length, parentBone: bone(c.parent), list: c.bones.map(bone) }
      const P = rest(c.parent)
      if (c.kind === 'leg') { const s = c.limb, knee = B(meta.bones['calf_' + s].head); o.calf = bone('calf_' + s); o.pts = J.map(j => { const w = THREE.MathUtils.smoothstep(knee.y + .12 - j.y, 0, .24); return [j.clone().applyMatrix4(P), j.clone().applyMatrix4(rest('calf_' + s)), w] }) } else o.pts = J.map(j => [j.clone().applyMatrix4(P)])
      o.len = J.slice(1).map((j, i) => j.distanceTo(J[i]))
      o.reach = o.len.reduce((s, l) => s + l, 0)
      o.rest = J
      if (c.kind === 'hair') {                                // which side of the head it grows from, in the head's own space
        const h = this.caps.find(k => k.bone.name === c.parent), m = h ? h.R0.clone().lerp(h.R1, .5) : J[0].clone(); o.out = J[0].clone().sub(m).setY(0)
        if (o.out.length() > .02) o.out.normalize().transformDirection(P); else o.out = null
      }
      this.n += J.length
      this.chains.push(o)
      if (c.ring) (rings[c.ring] ||= []).push(o)
    }
    const F = n => new Float32Array(n)
    this.hit = new Uint8Array(this.n); this.P = F(this.n * 3); this.O = F(this.n * 3); this.T = F(this.n * 3); this.S = F(this.n * 3)
    // neighbours in a ring share loose cross links, so panels fold together instead of crossing
    this.links = []
    for (const k in rings) {
      const r = rings[k].sort((a, b) => a.order - b.order)
      r.forEach((a, i) => { const b = r[i + 1] || (a.closed && r.length > 2 ? r[0] : null); if (!b) return; for (let j = 1; j < Math.min(a.count, b.count); j++) this.links.push([a.start + j, b.start + j, a.rest[j].distanceTo(b.rest[j])]) })
    }
    // never push a joint further out than it rests
    this.cr = []
    for (const c of this.chains) for (let j = 0; j < c.count; j++) this.cr.push(this.caps.map(k => {
      const d = segDist(c.rest[j], k.R0, k.R1), r = Math.max(k.ra, k.rb) + c.radius
      if (c.kind === 'skirt' && /thigh|calf/.test(k.bone.name)) return r + (PAD[view.name] || 0) * Math.min(1, j * .7)     // drape over the trousers, not through them
      return Math.max(0, Math.min(r, d * .97))
    }))
    this.wind = new THREE.Vector3(); this.first = true; this.pd = 1 / 60
  }
  targets() {
    const T = this.T
    for (const c of this.chains) for (let j = 0; j < c.count; j++) {
      const p = c.pts[j], k = (c.start + j) * 3
      _a.copy(p[0]).applyMatrix4(c.parentBone.matrixWorld)
      if (p.length > 1 && p[2] > 0) _a.lerp(_b.copy(p[1]).applyMatrix4(c.calf.matrixWorld), p[2])
      T[k] = _a.x; T[k + 1] = _a.y; T[k + 2] = _a.z
    }
  }
  reset() { this.first = true }
  /** Carry the cloth along when the whole body is moved. */
  shift(d) { const n = this.n * 3; for (const A of [this.P, this.O, this.T, this.S]) for (let i = 0; i < n; i += 3) { A[i] += d.x; A[i + 1] += d.y; A[i + 2] += d.z } for (const c of this.caps) { c.A.add(d); c.B.add(d) } }
  /** Move everything rigidly (teleports, cuts). */
  step(dt, floor = 0) {
    const { P, O, T, S, n } = this
    S.set(T); this.targets()
    if (this.first) { P.set(T); O.set(T); S.set(T); this.first = false }
    for (const c of this.caps) { c.A.copy(c.a).applyMatrix4(c.bone.matrixWorld); c.B.copy(c.b).applyMatrix4(c.bone.matrixWorld) }
    // a jump longer than any animated motion is a cut: carry the cloth along
    let jump = 0
    for (const c of this.chains) { const k = c.start * 3; jump = Math.max(jump, Math.abs(T[k] - S[k]) + Math.abs(T[k + 1] - S[k + 1]) + Math.abs(T[k + 2] - S[k + 2])) }
    if (jump > .9) { for (let i = 0; i < n * 3; i++) { P[i] += T[i] - S[i]; O[i] += T[i] - S[i] } S.set(T) }
    if (dt > 1e-5) { const N = dt > .011 ? 2 : 1; for (let s = 1; s <= N; s++) this.sub(dt / N, s / N, floor) }
    this.solve()
  }
  sub(dt, u, floor) {
    const { P, O, T, S } = this, f = dt * 60, g = -9.8 * dt * dt, ratio = Math.min(2, dt / this.pd), W = this.wind; this.pd = dt
    for (const c of this.chains) {
      const damp = Math.pow(c.damp, f), stiff = 1 - Math.pow(1 - c.stiff * (HOLD[c.kind] ?? .3), f)
      for (let j = 0; j < c.count; j++) {
        const k = (c.start + j) * 3
        if (!j) { for (let a = 0; a < 3; a++) { O[k + a] = P[k + a]; P[k + a] = S[k + a] + (T[k + a] - S[k + a]) * u } continue }
        const lim = .10 + .5 * dt * 60 * .3
        for (let a = 0; a < 3; a++) {
          let v = (P[k + a] - O[k + a]) * ratio * damp; v = v < -lim ? -lim : v > lim ? lim : v
          O[k + a] = P[k + a]
          const t = S[k + a] + (T[k + a] - S[k + a]) * u
          P[k + a] += v + (t - P[k + a]) * stiff * (1.25 - .5 * j / c.count) + (a === 1 ? g * c.gravity : 0) + (a === 0 ? W.x : a === 2 ? W.z : W.y) * dt * dt * (j / c.count)
        }
      }
    }
    this.hit.fill(0)
    for (const c of this.chains) if (c.kind === 'hair') this.cone(c, u)
    for (let it = 0; it < 3; it++) {
      for (const [a, b, l] of this.links) this.pull(a, b, l * .55, l * 1.12)
      for (const c of this.chains) for (let j = 1; j < c.count; j++) this.dist(c.start + j - 1, c.start + j, c.len[j - 1], j === 1 ? 0 : .3, SLACK[c.kind] || 1)
      this.collide(floor)
    }
    for (let i = 0; i < this.n; i++) if (this.hit[i]) for (let a = i * 3; a < i * 3 + 3; a++) { const m = T[a] - S[a]; O[a] += (P[a] - O[a] - m * u) * GRIP }
    for (const c of this.chains) {
      const l = LEASH[c.kind]; if (!l) continue
      for (let j = 1; j < c.count; j++) { const k = (c.start + j) * 3, m = l * (c.kind === 'leg' ? .5 + j * .5 : j), t = a => S[k + a] + (T[k + a] - S[k + a]) * u, x = P[k] - t(0), y = P[k + 1] - t(1), z = P[k + 2] - t(2), d = Math.sqrt(x * x + y * y + z * z); if (d > m) { const e = m / d - 1; P[k] += x * e; P[k + 1] += y * e; P[k + 2] += z * e } }
    }
  }
  /** Hair swings wide but never flips over the skull: each joint stays within an angle of its tailored direction from the root. */
  cone(c, u) {
    const { P, O, T, S } = this, r = c.start * 3, wide = c.name.startsWith('lock') ? 34 : 62, more = c.name.startsWith('lock') ? 7 : 9      // short locks at the temples hang closer
    for (let j = 1; j < c.count; j++) {
      const k = r + j * 3, lim = Math.cos((wide + more * j) * Math.PI / 180)
      _a.set(P[k] - P[r], P[k + 1] - P[r + 1], P[k + 2] - P[r + 2]); _b.set(S[k] - S[r] + (T[k] - T[r] - S[k] + S[r]) * u, S[k + 1] - S[r + 1] + (T[k + 1] - T[r + 1] - S[k + 1] + S[r + 1]) * u, S[k + 2] - S[r + 2] + (T[k + 2] - T[r + 2] - S[k + 2] + S[r + 2]) * u)
      const m = _a.length(), l = _b.length(); if (m < 1e-5 || l < 1e-5) continue
      _b.multiplyScalar(1 / l); const x = _a.dot(_b); if (x >= lim * m) continue
      _c.copy(_a).addScaledVector(_b, -x); const s = _c.length() || 1e-6; _c.multiplyScalar(Math.sqrt(1 - lim * lim) * m / s).addScaledVector(_b, lim * m)
      const dx = _c.x - _a.x, dy = _c.y - _a.y, dz = _c.z - _a.z; P[k] += dx; P[k + 1] += dy; P[k + 2] += dz; O[k] += dx * .9; O[k + 1] += dy * .9; O[k + 2] += dz * .9
    }
    if (!c.out) return
    _d.copy(c.out).transformDirection(c.parentBone.matrixWorld)                 // and it stays on its own side of the head
    for (let j = 1; j < c.count; j++) { const k = r + j * 3, x = (P[k] - P[r]) * _d.x + (P[k + 1] - P[r + 1]) * _d.y + (P[k + 2] - P[r + 2]) * _d.z; if (x < 0) { P[k] -= _d.x * x; P[k + 1] -= _d.y * x; P[k + 2] -= _d.z * x; O[k] -= _d.x * x * .9; O[k + 1] -= _d.y * x * .9; O[k + 2] -= _d.z * x * .9 } }
  }
  dist(a, b, l, w, slack) {
    const P = this.P, i = a * 3, j = b * 3, x = P[j] - P[i], y = P[j + 1] - P[i + 1], z = P[j + 2] - P[i + 2], d = Math.sqrt(x * x + y * y + z * z) || 1e-6
    if (d < l) { if (d > l * slack) return; l *= slack }
    const e = (d - l) / d
    P[i] += x * e * w; P[i + 1] += y * e * w; P[i + 2] += z * e * w
    P[j] -= x * e * (1 - w); P[j + 1] -= y * e * (1 - w); P[j + 2] -= z * e * (1 - w)
  }
  pull(a, b, lo, hi) {
    const P = this.P, i = a * 3, j = b * 3, x = P[j] - P[i], y = P[j + 1] - P[i + 1], z = P[j + 2] - P[i + 2], d = Math.sqrt(x * x + y * y + z * z) || 1e-6
    const l = d < lo ? lo : d > hi ? hi : 0
    if (!l) return
    const e = (d - l) / d * .5 * SOFT                        // under-relaxed: a hem caught between its neighbour and a shin settles instead of flipping
    P[i] += x * e; P[i + 1] += y * e; P[i + 2] += z * e; P[j] -= x * e; P[j + 1] -= y * e; P[j + 2] -= z * e
  }
  collide(floor) {
    const P = this.P
    for (const c of this.chains) for (let j = 1; j < c.count; j++) {
      const n = c.start + j, k = n * 3, R = this.cr[n]
      for (let q = 0; q < this.caps.length; q++) {
        const r = R[q]; if (r < .012) continue
        const A = this.caps[q].A, B = this.caps[q].B, ux = B.x - A.x, uy = B.y - A.y, uz = B.z - A.z
        let t = ((P[k] - A.x) * ux + (P[k + 1] - A.y) * uy + (P[k + 2] - A.z) * uz) / (ux * ux + uy * uy + uz * uz + 1e-9); t = t < 0 ? 0 : t > 1 ? 1 : t
        const x = P[k] - A.x - ux * t, y = P[k + 1] - A.y - uy * t, z = P[k + 2] - A.z - uz * t, d2 = x * x + y * y + z * z
        if (d2 < r * r) { const d = Math.sqrt(d2) || 1e-6, e = (r - d) / d; P[k] += x * e; P[k + 1] += y * e; P[k + 2] += z * e; this.hit[n] = 1 }
      }
      const y0 = floor + .012 + c.radius * .4
      if (P[k + 1] < y0) { P[k + 1] = y0; this.O[k] += (P[k] - this.O[k]) * .5; this.O[k + 2] += (P[k + 2] - this.O[k + 2]) * .5 }
    }
  }
  solve() {
    const { P, T } = this, rest = this.view.rest
    for (const c of this.chains) {
      c.parentBone.matrixWorld.decompose(_d, _p, _c)
      c.list.forEach((b, i) => {
        const k = (c.start + i) * 3, r = rest[b.name]
        _w.multiplyQuaternions(_p, r.q)
        _a.copy(UP).applyQuaternion(_w)
        _b.set(P[k + 3] - P[k], P[k + 4] - P[k + 1], P[k + 5] - P[k + 2])
        const d = _b.length()
        if (d < 1e-5) _b.copy(_a); else _b.multiplyScalar(1 / d)
        if (SLACK[c.kind]) {                                       // a crumpled segment has no direction of its own: lean on the tailored one, and never fold back past it
          _e.set(T[k + 3] - T[k], T[k + 4] - T[k + 1], T[k + 5] - T[k + 2]); const t = _e.length(); if (t > 1e-4) _e.multiplyScalar(1 / t); else _e.copy(_a)
          const u = Math.max(0, Math.min(1, (d / c.len[i] - .5) / .4)), w = u * u * (3 - 2 * u); _b.lerp(_e, 1 - w)
          const x = _b.dot(_e), m = _b.length() || 1e-6; if (x < BEND * m) { _b.addScaledVector(_e, -x); const s = _b.length() || 1e-6; _b.multiplyScalar(Math.sqrt(1 - BEND * BEND) / s).addScaledVector(_e, BEND) }
          _b.normalize()
        }
        _q.setFromUnitVectors(_a, _b).multiply(_w)
        b.quaternion.copy(_r.copy(_p).invert().multiply(_q))
        _p.copy(_q)
      })
    }
  }
  /** Sudden gust or blow. */
  kick(x, y, z, k = 1) { const O = this.O; for (const c of this.chains) for (let j = 1; j < c.count; j++) { const i = (c.start + j) * 3, w = k * j / c.count; O[i] -= x * w; O[i + 1] -= y * w; O[i + 2] -= z * w } }
}
function segDist(p, a, b) { const u = b.clone().sub(a), t = Math.max(0, Math.min(1, p.clone().sub(a).dot(u) / (u.lengthSq() + 1e-9))); return p.distanceTo(a.clone().addScaledVector(u, t)) }
