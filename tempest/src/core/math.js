// Small maths library. Vectors are plain arrays, quaternions [x,y,z,w], matrices column-major arrays of 16.
// Functions return new values unless the name ends in "To". Right-handed, Y up.

export const TAU = Math.PI * 2;
export const DEG = Math.PI / 180;
export const clamp = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const lerp = (a, b, t) => a + (b - a) * t;
export const invLerp = (a, b, x) => clamp((x - a) / (b - a));
export const smoothstep = (a, b, x) => { const t = invLerp(a, b, x); return t * t * (3 - 2 * t); };
export const smootherstep = (a, b, x) => { const t = invLerp(a, b, x); return t * t * t * (t * (t * 6 - 15) + 10); };
export const damp = (x, target, rate, dt) => target + (x - target) * Math.exp(-rate * dt);
export const wrapAngle = (a) => { a = (a + Math.PI) % TAU; if (a < 0) a += TAU; return a - Math.PI; };
export const dampAngle = (x, target, rate, dt) => x + wrapAngle(target - x) * (1 - Math.exp(-rate * dt));
export const moveTowards = (x, target, maxStep) => (Math.abs(target - x) <= maxStep ? target : x + Math.sign(target - x) * maxStep);
/** Critically damped spring. s = {x, v}. halfLife-ish time `t`. Stable for any dt. */
export function spring(s, target, t, dt) {
  const w = 2 / Math.max(1e-4, t), x = w * dt, e = 1 / (1 + x + 0.48 * x * x + 0.235 * x * x * x);
  const d = s.x - target, tmp = (s.v + w * d) * dt;
  s.v = (s.v - w * tmp) * e; s.x = target + (d + tmp) * e; return s.x;
}

export const v3 = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, b) => [a[0] * b[0], a[1] * b[1], a[2] * b[2]],
  scale: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  mad: (a, b, s) => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: (a) => Math.hypot(a[0], a[1], a[2]),
  len2: (a) => a[0] * a[0] + a[1] * a[1] + a[2] * a[2],
  dist: (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]),
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t],
  neg: (a) => [-a[0], -a[1], -a[2]],
  clampLen: (a, m) => { const l = Math.hypot(a[0], a[1], a[2]); return l > m ? [a[0] * m / l, a[1] * m / l, a[2] * m / l] : a.slice(); },
  damp: (a, b, rate, dt) => { const k = Math.exp(-rate * dt); return [b[0] + (a[0] - b[0]) * k, b[1] + (a[1] - b[1]) * k, b[2] + (a[2] - b[2]) * k]; },
  /** Any unit vector at right angles to unit n. */
  perp: (n) => { const a = Math.abs(n[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]; return v3.norm(v3.cross(a, n)); },
};

export const quat = {
  id: () => [0, 0, 0, 1],
  axis: (a, ang) => { const s = Math.sin(ang / 2); return [a[0] * s, a[1] * s, a[2] * s, Math.cos(ang / 2)]; },
  mul: (a, b) => [
    a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
    a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
    a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
    a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2]],
  conj: (q) => [-q[0], -q[1], -q[2], q[3]],
  norm: (q) => { const l = Math.hypot(q[0], q[1], q[2], q[3]) || 1; return [q[0] / l, q[1] / l, q[2] / l, q[3] / l]; },
  rot: (q, v) => {
    const [x, y, z, w] = q, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
    return [v[0] + w * tx + y * tz - z * ty, v[1] + w * ty + z * tx - x * tz, v[2] + w * tz + x * ty - y * tx];
  },
  irot: (q, v) => quat.rot([-q[0], -q[1], -q[2], q[3]], v),
  slerp: (a, b, t) => {
    let d = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3], s = 1; if (d < 0) { d = -d; s = -1; }
    let wa = 1 - t, wb = t; if (d < 0.9995) { const th = Math.acos(d), sn = Math.sin(th); wa = Math.sin((1 - t) * th) / sn; wb = Math.sin(t * th) / sn; }
    wb *= s; return quat.norm([a[0] * wa + b[0] * wb, a[1] * wa + b[1] * wb, a[2] * wa + b[2] * wb, a[3] * wa + b[3] * wb]);
  },
  /** Integrate angular velocity w (world frame, rad/s) over dt. */
  integrate: (q, w, dt) => { const a = v3.len(w) * dt; return a < 1e-9 ? q.slice() : quat.norm(quat.mul(quat.axis(v3.norm(w), a), q)); },
  /** yaw about Y, then pitch about Z, then roll about X: R = Ry * Rz * Rx. Ships and bottle both point along +X. */
  ypr: (yaw, pitch, roll) => quat.mul(quat.mul(quat.axis([0, 1, 0], yaw), quat.axis([0, 0, 1], pitch)), quat.axis([1, 0, 0], roll)),
  toYpr: (q) => {
    const f = quat.rot(q, [1, 0, 0]), yaw = Math.atan2(-f[2], f[0]), pitch = Math.asin(clamp(f[1], -1, 1));
    const r = quat.mul(quat.conj(quat.ypr(yaw, pitch, 0)), q); return [yaw, pitch, wrapAngle(2 * Math.atan2(r[0], r[3]))];
  },
  fromTo: (a, b) => { const c = v3.cross(a, b), d = v3.dot(a, b); return d < -0.99999 ? quat.axis(v3.perp(a), Math.PI) : quat.norm([c[0], c[1], c[2], 1 + d]); },
  /** Rotation whose columns are x,y,z (orthonormal, right-handed). */
  fromBasis: (x, y, z) => {
    const m00 = x[0], m10 = x[1], m20 = x[2], m01 = y[0], m11 = y[1], m21 = y[2], m02 = z[0], m12 = z[1], m22 = z[2], t = m00 + m11 + m22; let s;
    if (t > 0) { s = 0.5 / Math.sqrt(t + 1); return [(m21 - m12) * s, (m02 - m20) * s, (m10 - m01) * s, 0.25 / s]; }
    if (m00 > m11 && m00 > m22) { s = 2 * Math.sqrt(1 + m00 - m11 - m22); return [0.25 * s, (m01 + m10) / s, (m02 + m20) / s, (m21 - m12) / s]; }
    if (m11 > m22) { s = 2 * Math.sqrt(1 + m11 - m00 - m22); return [(m01 + m10) / s, 0.25 * s, (m12 + m21) / s, (m02 - m20) / s]; }
    s = 2 * Math.sqrt(1 + m22 - m00 - m11); return [(m02 + m20) / s, (m12 + m21) / s, 0.25 * s, (m10 - m01) / s];
  },
};

export const m4 = {
  id: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
  mul: (a, b) => { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; },
  /** Rigid transform from position and quaternion, with optional uniform or per-axis scale. */
  rt: (p, q, s = 1) => {
    const [x, y, z, w] = q, sx = s.length ? s[0] : s, sy = s.length ? s[1] : s, sz = s.length ? s[2] : s;
    return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
      2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
      2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, p[0], p[1], p[2], 1];
  },
  /** Inverse of a rigid (rotation + translation) matrix. */
  invRigid: (m) => [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0,
    -(m[0] * m[12] + m[1] * m[13] + m[2] * m[14]), -(m[4] * m[12] + m[5] * m[13] + m[6] * m[14]), -(m[8] * m[12] + m[9] * m[13] + m[10] * m[14]), 1],
  inv: (m) => {
    const [a00, a01, a02, a03, a10, a11, a12, a13, a20, a21, a22, a23, a30, a31, a32, a33] = m;
    const b00 = a00 * a11 - a01 * a10, b01 = a00 * a12 - a02 * a10, b02 = a00 * a13 - a03 * a10, b03 = a01 * a12 - a02 * a11, b04 = a01 * a13 - a03 * a11, b05 = a02 * a13 - a03 * a12;
    const b06 = a20 * a31 - a21 * a30, b07 = a20 * a32 - a22 * a30, b08 = a20 * a33 - a23 * a30, b09 = a21 * a32 - a22 * a31, b10 = a21 * a33 - a23 * a31, b11 = a22 * a33 - a23 * a32;
    const d = 1 / (b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06);
    return [(a11 * b11 - a12 * b10 + a13 * b09) * d, (a02 * b10 - a01 * b11 - a03 * b09) * d, (a31 * b05 - a32 * b04 + a33 * b03) * d, (a22 * b04 - a21 * b05 - a23 * b03) * d,
      (a12 * b08 - a10 * b11 - a13 * b07) * d, (a00 * b11 - a02 * b08 + a03 * b07) * d, (a32 * b02 - a30 * b05 - a33 * b01) * d, (a20 * b05 - a22 * b02 + a23 * b01) * d,
      (a10 * b10 - a11 * b08 + a13 * b06) * d, (a01 * b08 - a00 * b10 - a03 * b06) * d, (a30 * b04 - a31 * b02 + a33 * b00) * d, (a21 * b02 - a20 * b04 - a23 * b00) * d,
      (a11 * b07 - a10 * b09 - a12 * b06) * d, (a00 * b09 - a01 * b07 + a02 * b06) * d, (a31 * b01 - a30 * b03 - a32 * b00) * d, (a20 * b03 - a21 * b01 + a22 * b00) * d];
  },
  point: (m, p) => [m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12], m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13], m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14]],
  dir: (m, d) => [m[0] * d[0] + m[4] * d[1] + m[8] * d[2], m[1] * d[0] + m[5] * d[1] + m[9] * d[2], m[2] * d[0] + m[6] * d[1] + m[10] * d[2]],
  /** Reversed-Z perspective with an infinite far plane: depth 1 at near, 0 at infinity. jx,jy = jitter in NDC. */
  perspInfRev: (fovY, aspect, near, jx = 0, jy = 0) => { const f = 1 / Math.tan(fovY / 2); return [f / aspect, 0, 0, 0, 0, f, 0, 0, jx, jy, 0, -1, 0, 0, near, 0]; },
  /** Ordinary reversed-Z perspective with near/far, for shadow views. */
  perspRev: (fovY, aspect, near, far) => { const f = 1 / Math.tan(fovY / 2); return [f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, near / (far - near), -1, 0, 0, near * far / (far - near), 0]; },
  orthoRev: (hw, hh, near, far) => [1 / hw, 0, 0, 0, 0, 1 / hh, 0, 0, 0, 0, 1 / (far - near), 0, 0, 0, far / (far - near), 1],
  /** World-to-view matrix looking from eye to target. */
  lookAt: (eye, target, up = [0, 1, 0]) => m4.invRigid(m4.camera(eye, target, up)),
  /** View-to-world matrix (camera looks along its own -Z). */
  camera: (eye, target, up = [0, 1, 0]) => {
    const z = v3.norm(v3.sub(eye, target)); let x = v3.cross(up, z); if (v3.len2(x) < 1e-10) x = v3.perp(z); x = v3.norm(x); const y = v3.cross(z, x);
    return [x[0], x[1], x[2], 0, y[0], y[1], y[2], 0, z[0], z[1], z[2], 0, eye[0], eye[1], eye[2], 1];
  },
};

/** Seeded random numbers, so every run and every film builds the same world. */
export function rng(seed = 1) {
  let s = seed >>> 0;
  const f = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.range = (a, b) => a + (b - a) * f(); f.int = (a, b) => Math.floor(a + (b - a + 1) * f()); f.sign = () => (f() < 0.5 ? -1 : 1);
  f.pick = (arr) => arr[Math.floor(f() * arr.length)];
  f.gauss = () => Math.sqrt(-2 * Math.log(1 - f())) * Math.cos(TAU * f());
  return f;
}

/** Smooth 1D value noise in [-1,1], for sway and flicker on the CPU. */
export function noise1(x, seed = 0) {
  const h = (n) => { let t = Math.imul((n | 0) ^ (seed * 7919 | 0), 0x27d4eb2d); t ^= t >>> 15; t = Math.imul(t, 0x85ebca6b); t ^= t >>> 13; return ((t >>> 0) / 4294967295) * 2 - 1; };
  const i = Math.floor(x), f = x - i, u = f * f * f * (f * (f * 6 - 15) + 10); return h(i) + (h(i + 1) - h(i)) * u;
}
export const fbm1 = (x, oct = 4, seed = 0) => { let a = 0.5, s = 0, n = 0; for (let i = 0; i < oct; i++) { s += a * noise1(x, seed + i * 17); n += a; x = x * 2.03 + 11.3; a *= 0.5; } return s / n; };

/** Catmull-Rom through points, t in [0,1] over the whole curve. */
export function catmull(points, t) {
  const n = points.length - 1, u = clamp(t) * n, i = Math.min(n - 1, Math.floor(u)), f = u - i;
  const p0 = points[Math.max(0, i - 1)], p1 = points[i], p2 = points[i + 1], p3 = points[Math.min(n, i + 2)];
  return p1.map((_, k) => 0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * f + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * f * f + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * f * f * f));
}
/** Monotone piecewise-cubic interpolation of a table [[x,y],...] (Fritsch-Carlson): no overshoot, for hull lines and curves. */
export function curve(table) {
  const n = table.length, x = table.map((p) => p[0]), y = table.map((p) => p[1]), d = [], m = [];
  for (let i = 0; i < n - 1; i++) d[i] = (y[i + 1] - y[i]) / (x[i + 1] - x[i]);
  for (let i = 0; i < n; i++) m[i] = i === 0 ? d[0] : i === n - 1 ? d[n - 2] : d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) { if (d[i] === 0) { m[i] = m[i + 1] = 0; continue; } const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b; if (s > 9) { const t = 3 / Math.sqrt(s); m[i] = t * a * d[i]; m[i + 1] = t * b * d[i]; } }
  return (v) => {
    if (v <= x[0]) return y[0]; if (v >= x[n - 1]) return y[n - 1]; let i = 0; while (v > x[i + 1]) i++;
    const h = x[i + 1] - x[i], t = (v - x[i]) / h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * y[i] + (t3 - 2 * t2 + t) * h * m[i] + (-2 * t3 + 3 * t2) * y[i + 1] + (t3 - t2) * h * m[i + 1];
  };
}
