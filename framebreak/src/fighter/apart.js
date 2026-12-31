// Two bodies never share space in the picture. The simulation separates fighters with simple volumes; throws, rolls and landings come closer than those allow,
// so the struck body is moved aside by as much as it sinks in. Only the drawing moves: nothing here is ever read by the simulation.
import * as THREE from 'three'

const TRUNK = /^(pelvis|spine|chest|neck|head|thigh)/, SKIN = .03, LIMIT = .30, { max, exp } = Math, clamp = x => x < 0 ? 0 : x > 1 ? 1 : x
const n = new THREE.Vector3(), best = new THREE.Vector3()

/** Overlap of two tapered capsules in metres; leaves the direction from the first to the second in n. */
function overlap(c, e) {
  const p = c.A, q = e.A, ax = c.B.x - p.x, ay = c.B.y - p.y, az = c.B.z - p.z, bx = e.B.x - q.x, by = e.B.y - q.y, bz = e.B.z - q.z, rx = p.x - q.x, ry = p.y - q.y, rz = p.z - q.z
  const a = ax * ax + ay * ay + az * az + 1e-9, b = bx * bx + by * by + bz * bz + 1e-9, f = bx * rx + by * ry + bz * rz, d = ax * rx + ay * ry + az * rz, m = ax * bx + ay * by + az * bz, den = a * b - m * m
  let s = den > 1e-9 ? clamp((m * f - d * b) / den) : 0, t = (m * s + f) / b
  if (t < 0) { t = 0; s = clamp(-d / a) } else if (t > 1) { t = 1; s = clamp((m - d) / a) }
  n.set(q.x + bx * t - p.x - ax * s, q.y + by * t - p.y - ay * s, q.z + bz * t - p.z - az * s); return c.ra + (c.rb - c.ra) * s + e.ra + (e.rb - e.ra) * t - n.length()
}
const trunk = v => v.trunk ||= v.chains.caps.filter(c => TRUNK.test(c.bone.name))
/** Deepest overlap of two bodies' trunks, thighs and heads; `out` receives the way out for the second one. */
export function sink(a, d, out = best) { let k = 0; for (const c of trunk(a)) for (const e of trunk(d)) { const o = overlap(c, e); if (o > k) { k = o; out.copy(n) } } return k }

const soft = new Set(['grabbed', 'launch', 'hit', 'stagger']), was = new THREE.Vector3(), step = new THREE.Vector3()
/** a strikes or holds, d gives way. Both are already posed for this frame; d is moved as one piece, cloth and all. */
export function apart(a, d, fd, yaw, dt) {
  const s = d.off, busy = soft.has(fd.state); was.copy(s)
  if (fd.state !== 'down' && fd.state !== 'ko') s.multiplyScalar(exp(-(busy ? 1.5 : 6) * dt))                    // whoever lies on the boards does not slide about
  if (s.lengthSq() < 1e-8) s.set(0, 0, 0)
  d.shift(step.subVectors(s, was))
  if (!busy || Math.abs(a.x - d.x) + Math.abs(a.z - d.z) > 2.4) return
  for (let i = 0; i < 4; i++) {
    const k = sink(a, d) - SKIN; if (k <= 0) break
    best.y = fd.y < .12 ? 0 : max(0, best.y); const l = best.length(); if (l < .02) best.set(Math.sin(yaw), 0, Math.cos(yaw)); else best.multiplyScalar(1 / l)
    was.copy(s); s.addScaledVector(best, k); if (s.length() > LIMIT) s.setLength(LIMIT); d.shift(step.subVectors(s, was))
  }
}
