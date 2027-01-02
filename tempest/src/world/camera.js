// The camera: one continuous body that either looks at the bottle from the holder's chair, stands on deck, or flies between the two through the glass.
import { m4, v3, quat, clamp, lerp, smoothstep, smootherstep, DEG, fbm1, damp } from '../core/math.js';
import { bottleDistance } from './bottle.js';
import { deckHeight } from './ship-spec.js';

/** Vertical field of view of a full-frame lens (36 mm wide) cropped to 16:9. */
export const lens = (mm) => 2 * Math.atan((36 / (2 * mm)) * (9 / 16));
export const HERO = { eye: [12, 160.5, 398], target: [15, 46.5, 0], mm: 50 };
const FLIGHT = 6.0;                                          // seconds from chair to deck

export class CameraRig {
  constructor() {
    this.t = 0;                                              // 0 at the desk, 1 on deck
    this.hold = { yaw: 0, pitch: 0, zoom: 1 };               // small look-around offsets set by the player
    this.shake = 0; this.shot = null; this.override = null; this.exposure = 0.05; this.p = HERO.eye.slice();
  }
  holdPose(w) {
    const b = w.bottle, lift = b.held, c = v3.lerp(HERO.target, [b.p[0] + 15, b.p[1] - 6, b.p[2]], 0.55 * lift), d = v3.sub(HERO.eye, HERO.target), dist = v3.len(d) * this.hold.zoom, y0 = Math.atan2(d[0], d[2]) + this.hold.yaw, p0 = clamp(Math.asin(d[1] / v3.len(d)) + this.hold.pitch, 0.02, 1.35);
    const eye = v3.add(c, [Math.sin(y0) * Math.cos(p0) * dist, Math.sin(p0) * dist, Math.cos(y0) * Math.cos(p0) * dist]); return { eye, target: c, up: [0, 1, 0], mm: HERO.mm };
  }
  deckPose(w) {
    const d = w.player, x = d.p[0], z = d.p[2], feet = [x, deckHeight(x, z) + (d.p[1] || 0), z], look = [Math.cos(d.yaw) * Math.cos(d.pitch), Math.sin(d.pitch), -Math.sin(d.yaw) * Math.cos(d.pitch)], s = w.ships[d.ship], q = quat.mul(w.sea.q, s.q);
    // A standing person keeps their head partly level while the deck rolls under them.
    const up = v3.norm(v3.lerp(quat.rot(q, [0, 1, 0]), [0, 1, 0], 0.35)), eye = v3.add(w.shipToWorld(d.ship, feet), v3.scale(up, d.eye)), dir = quat.rot(q, look); return { eye, target: v3.mad(eye, dir, 10), up, mm: 24 };
  }
  /** Points the flight passes, world space: chair, towards the bottle, through the wall, past the bow, over the rail, to the wheel. */
  flightPose(w, t) {
    const a = this.holdPose(w), b = this.deckPose(w), u = smootherstep(0, 1, t), side = quat.irot(quat.mul(w.sea.q, w.ships[0].q), v3.sub(a.eye, w.shipToWorld(0, [0, 5, 0])))[2] > 0 ? 1 : -1, S = (x, y, z) => w.shipToWorld(0, [x, y, z * side]);
    const P = [a.eye, v3.lerp(a.eye, S(20, 17, 24), 0.74), S(18, 10.5, 21), S(9, 6.6, 11), S(2.2, 4.9, 2.6), S(-5, 5.1, 1.5), b.eye], T = [0, 0.34, 0.55, 0.72, 0.84, 0.92, 1]; let i = 0; while (i < T.length - 2 && u > T[i + 1]) i++;
    const f = (u - T[i]) / (T[i + 1] - T[i]), g = (k) => P[clamp(k, 0, P.length - 1)], h = (k) => v3.scale(v3.sub(g(k + 1), g(k - 1)), (T[i + 1] - T[i]) / ((T[Math.min(k + 1, T.length - 1)] - T[Math.max(k - 1, 0)]) || 1)), m0 = h(i), m1 = h(i + 1), f2 = f * f, f3 = f2 * f;
    const eye = [0, 1, 2].map((k) => (2 * f3 - 3 * f2 + 1) * g(i)[k] + (f3 - 2 * f2 + f) * m0[k] + (-2 * f3 + 3 * f2) * g(i + 1)[k] + (f3 - f2) * m1[k]);
    const look = v3.lerp(a.target, S(0, 6, 0), smoothstep(0, 0.5, u)), dir = v3.norm(v3.lerp(v3.norm(v3.sub(look, eye)), v3.norm(v3.sub(b.target, b.eye)), smoothstep(0.62, 0.97, u))); return { eye, target: v3.mad(eye, dir, 20), up: v3.norm(v3.lerp([0, 1, 0], b.up, smoothstep(0.6, 1, u))), mm: lerp(a.mm, b.mm, smoothstep(0.15, 0.8, u)) };
  }
  update(w, dt) {
    const goal = w.view === 'deck' ? 1 : 0; this.t = clamp(this.t + Math.sign(goal - this.t) * Math.min(Math.abs(goal - this.t), dt / FLIGHT));
    const pose = this.override ? this.override(w) : this.t <= 0 ? this.holdPose(w) : this.t >= 1 ? this.deckPose(w) : this.flightPose(w, this.t), k = Math.max(this.t, pose.inside ?? 0);
    // hands are never quite still, and blows shake the head
    this.shake = damp(this.shake, 0, 2.5, dt); const A = (this.still ? 0 : 0.0011 + this.shake * 0.02), n = (s, f) => fbm1(w.time * f, 3, s) * A; let dir = v3.norm(v3.sub(pose.target, pose.eye)); const M0 = m4.camera([0, 0, 0], dir, pose.up), off = m4.dir(M0, [n(1, 1.1), n(2, 1.3), 0]); dir = v3.norm(v3.add(dir, off));
    const roll = n(3, 0.9), up = v3.add(pose.up, v3.scale(m4.dir(M0, [1, 0, 0]), roll)); this.p = pose.eye.slice(); const inner = bottleDistance(quat.irot(w.bottle.q, v3.sub(pose.eye, w.bottle.p)), 1); w.camInside = inner < 0; w.camera.p = this.p; w.camera.t = pose.inside ?? this.t; w.camera.inside = w.camInside;
    const want = pose.exposure ?? lerp(0.055, 0.075, smoothstep(0.3, 0.8, k)); this.exposure = dt > 0 ? damp(this.exposure, want, 2, dt) : want;
    return { p: this.p, m: m4.camera(pose.eye, v3.add(pose.eye, dir), up), fovY: lens(pose.mm), mm: pose.mm, near: 0.05, exposure: this.exposure, focus: pose.focus, fstop: pose.fstop };
  }
}
export { DEG };
