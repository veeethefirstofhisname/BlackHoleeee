// Building geometry in code. A MeshBuilder collects triangles in one shared vertex format; helpers make the usual solids.
//
// Vertex, 32 bytes:  position f32x3 | normal snorm16x2 (octahedral) | tangent snorm16x2 (octahedral) | uv f32x2 | node, material, ao, seed u8x4
//   node      which moving part the vertex belongs to (index into the model's node list)
//   material  number understood by the model's shader family
//   uv        metres along and across the surface, so textures keep their real size
//   ao        baked occlusion, 255 = open
//   seed      random number per plank / part, so neighbours differ
// Optional skin stream, 8 bytes: four bone indices u8x4 | four weights unorm8x4
import { v3, quat, m4, TAU, clamp } from './math.js';

export const VERTEX_LAYOUT = { arrayStride: 32, attributes: [
  { shaderLocation: 0, offset: 0, format: 'float32x3' }, { shaderLocation: 1, offset: 12, format: 'snorm16x2' }, { shaderLocation: 2, offset: 16, format: 'snorm16x2' },
  { shaderLocation: 3, offset: 20, format: 'float32x2' }, { shaderLocation: 4, offset: 28, format: 'uint8x4' }] };
export const SKIN_LAYOUT = { arrayStride: 8, attributes: [{ shaderLocation: 5, offset: 0, format: 'uint8x4' }, { shaderLocation: 6, offset: 4, format: 'unorm8x4' }] };

const oct = (n) => { const s = Math.abs(n[0]) + Math.abs(n[1]) + Math.abs(n[2]) || 1; let x = n[0] / s, y = n[1] / s; if (n[2] < 0) { const a = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1), b = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } return [Math.round(clamp(x, -1, 1) * 32767), Math.round(clamp(y, -1, 1) * 32767)]; };

export class MeshBuilder {
  constructor() { this.n = 0; this.cap = 1024; this._alloc(this.cap); this.idx = []; this.node = 0; this.mat = 0; this.seed = 0; this.ao = 255; this.xf = null; this.skin = null; }
  _alloc(cap) { const b = new ArrayBuffer(cap * 32), old = this.buf; if (old) new Uint8Array(b).set(new Uint8Array(old, 0, this.n * 32)); this.buf = b; this.f = new Float32Array(b); this.s = new Int16Array(b); this.b = new Uint8Array(b); this.cap = cap; }
  /** Set what following vertices belong to. */
  part({ node, mat, seed, ao } = {}) { if (node !== undefined) this.node = node; if (mat !== undefined) this.mat = mat; if (seed !== undefined) this.seed = seed & 255; if (ao !== undefined) this.ao = ao; return this; }
  /** Run fn with an extra transform (matrix) applied to everything it adds. */
  with(m, fn) { const old = this.xf; this.xf = old ? m4.mul(old, m) : m; fn(this); this.xf = old; return this; }
  at(p, q, fn, s = 1) { return this.with(m4.rt(p, q ?? quat.id(), s), fn); }
  vert(p, n, t, u = 0, v = 0) {
    if (this.n >= this.cap) this._alloc(this.cap * 2);
    if (this.xf) { const m = this.xf; p = m4.point(m, p); n = m4.dir(m, n); t = m4.dir(m, t); }
    const o = this.n * 8, h = this.n * 16, c = this.n * 32, a = oct(n), b = oct(v3.norm(t));
    this.f[o] = p[0]; this.f[o + 1] = p[1]; this.f[o + 2] = p[2]; this.s[h + 6] = a[0]; this.s[h + 7] = a[1]; this.s[h + 8] = b[0]; this.s[h + 9] = b[1]; this.f[o + 5] = u; this.f[o + 6] = v;
    this.b[c + 28] = this.node; this.b[c + 29] = this.mat; this.b[c + 30] = this.ao; this.b[c + 31] = this.seed; return this.n++;
  }
  tri(a, b, c) { this.idx.push(a, b, c); }
  quadIdx(a, b, c, d) { this.idx.push(a, b, c, a, c, d); }
  /** Flat quad a,b,c,d (counter-clockwise seen from outside). uv in metres along a-b and a-d. */
  quad(a, b, c, d, { uv0 = [0, 0], n } = {}) {
    const ab = v3.sub(b, a), ad = v3.sub(d, a), N = n ?? v3.norm(v3.cross(ab, ad)), T = v3.norm(ab), U = (p) => [uv0[0] + v3.dot(v3.sub(p, a), T), uv0[1] + v3.dot(v3.sub(p, a), v3.cross(N, T))];
    const i = [a, b, c, d].map((p) => this.vert(p, N, T, ...U(p))); this.quadIdx(...i); return this;
  }
  /**
   * Smooth surface through a grid of points P[i][j]. Normals come from the grid. closeU/closeV wrap round. uv: function(i,j) or omitted for metres.
   * Faces point towards dP/di x dP/dj unless flip.
   */
  grid(P, { closeU = false, closeV = false, flip = false, uv } = {}) {
    const nu = P.length, nv = P[0].length, base = this.n, L = []; let acc;
    if (!uv) { acc = P.map((r) => { let s = 0; return r.map((p, j) => (j ? (s += v3.dist(p, r[j - 1])) : 0)); }); let s = 0; for (let i = 0; i < nu; i++) { if (i) s += v3.dist(P[i][nv >> 1], P[i - 1][nv >> 1]); L.push(s); } }
    const get = (i, j) => P[closeU ? (i + nu) % nu : clamp(i, 0, nu - 1)][closeV ? (j + nv) % nv : clamp(j, 0, nv - 1)], U = nu + (closeU ? 1 : 0), V = nv + (closeV ? 1 : 0);
    for (let i = 0; i < U; i++) for (let j = 0; j < V; j++) {
      const ii = i % nu, jj = j % nv, du = v3.sub(get(ii + 1, jj), get(ii - 1, jj)), dv = v3.sub(get(ii, jj + 1), get(ii, jj - 1)); let n = v3.cross(du, dv); if (v3.len2(n) < 1e-16) n = [0, 1, 0]; n = v3.norm(n); if (flip) n = v3.neg(n);
      const t = v3.len2(du) > 1e-16 ? du : v3.perp(n), c = uv ? uv(i, j) : [i < nu ? L[i] : L[nu - 1] + v3.dist(P[nu - 1][0], P[0][0]), j < nv ? acc[ii][j] : acc[ii][nv - 1] + v3.dist(P[ii][nv - 1], P[ii][0])];
      this.vert(P[ii][jj], n, t, c[0], c[1]);
    }
    for (let i = 0; i < U - 1; i++) for (let j = 0; j < V - 1; j++) { const a = base + i * V + j, b = a + V; if (flip) this.idx.push(a, a + 1, b + 1, a, b + 1, b); else this.idx.push(a, b, b + 1, a, b + 1, a + 1); }
    return this;
  }
  /** Box centred at the origin with its long edges rounded off by `bevel`. size = full extents. u runs along x. */
  box([sx, sy, sz], bevel = 0.004) {
    const h = [sx / 2, sy / 2, sz / 2], r = Math.min(bevel, h[0] * 0.5, h[1] * 0.5, h[2] * 0.5), F = [[0, 1, 2], [1, 2, 0], [2, 0, 1]];
    for (const [a, b, c] of F) for (const s of [-1, 1]) { // six faces, inset by the bevel
      const P = (u, v) => { const p = [0, 0, 0]; p[a] = u * (h[a] - r); p[b] = v * (h[b] - r); p[c] = s * h[c]; return p; }, n = [0, 0, 0]; n[c] = s;
      const q = s > 0 ? [P(-1, -1), P(1, -1), P(1, 1), P(-1, 1)] : [P(-1, -1), P(-1, 1), P(1, 1), P(1, -1)], T = [0, 0, 0]; T[0 === c ? 1 : 0] = 1;
      const id = q.map((p) => this.vert(p, n, T, c === 0 ? p[1] : p[0], c === 2 ? p[1] : p[2])); this.quadIdx(...id);
    }
    if (r > 0) {
      for (const [a, b, c] of F) for (const sa of [-1, 1]) for (const sb of [-1, 1]) { // twelve edges with smooth normals
        const e = (w, k) => { const p = [0, 0, 0]; p[a] = sa * (k ? h[a] - r : h[a]); p[b] = sb * (k ? h[b] : h[b] - r); p[c] = w * (h[c] - r); return p; }, na = [0, 0, 0], nb = [0, 0, 0], T = [0, 0, 0]; na[a] = sa; nb[b] = sb; T[c] = 1;
        const A = this.vert(e(-1, 0), na, T, e(-1, 0)[c], 0), B = this.vert(e(1, 0), na, T, e(1, 0)[c], 0), C = this.vert(e(1, 1), nb, T, e(1, 1)[c], r), D = this.vert(e(-1, 1), nb, T, e(-1, 1)[c], r); if (sa * sb > 0) this.quadIdx(A, D, C, B); else this.quadIdx(A, B, C, D);
      }
      for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1]) { // eight corners
        const s = [x, y, z], id = [0, 1, 2].map((k) => { const p = s.map((v, i) => v * (i === k ? h[i] : h[i] - r)), n = [0, 0, 0]; n[k] = s[k]; return this.vert(p, n, [0, k === 1 ? 0 : 1, k === 1 ? 1 : 0], p[0], p[2]); }); if (x * y * z > 0) this.tri(...id); else this.tri(id[0], id[2], id[1]);
      }
    }
    return this;
  }
  /** Solid of revolution about +Y. profile = [[radius, y], ...] bottom to top; points given twice make a hard edge. */
  lathe(profile, seg = 24, { uScale } = {}) {
    const runs = [[]]; profile.forEach((p, i) => { if (i && p[0] === profile[i - 1][0] && p[1] === profile[i - 1][1]) runs.push([]); runs[runs.length - 1].push(p); });
    let len = 0; const maxR = Math.max(...profile.map((p) => p[0])), us = uScale ?? maxR;
    for (const run of runs) {
      if (run.length < 2) continue; const base = this.n, S = run.length;
      for (let i = 0; i < S; i++) {
        if (i) len += Math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]); const a = run[Math.max(0, i - 1)], b = run[Math.min(S - 1, i + 1)], dr = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dr, dy) || 1;
        for (let k = 0; k <= seg; k++) { const th = (k / seg) * TAU, c = Math.cos(th), s = Math.sin(th); this.vert([run[i][0] * c, run[i][1], run[i][0] * s], [dy / l * c, -dr / l, dy / l * s], [-s, 0, c], th * us, len); }
      }
      for (let i = 0; i < S - 1; i++) for (let k = 0; k < seg; k++) { const a = base + i * (seg + 1) + k, b = a + seg + 1; if (run[i][0] > 1e-6) this.tri(a, b, a + 1); if (run[i + 1][0] > 1e-6) this.tri(a + 1, b, b + 1); }
    }
    return this;
  }
  /** Round or shaped section swept along a path of points. radius: number or function(t). section: [[x,y],...] outline counter-clockwise, or omitted for a circle. */
  sweep(path, radius, { sides = 8, section, caps = true, up = [0, 1, 0], twist = 0, closed = false } = {}) {
    const N = path.length, R = typeof radius === 'function' ? radius : () => radius, M = section ? section.length : sides, base = this.n; let prevN = null, len = 0; const frames = [];
    for (let i = 0; i < N; i++) {
      const T = v3.norm(v3.sub(path[closed ? (i + 1) % N : Math.min(N - 1, i + 1)], path[closed ? (i - 1 + N) % N : Math.max(0, i - 1)])); let n = prevN ?? (Math.abs(v3.dot(T, up)) > 0.98 ? v3.perp(T) : up); n = v3.norm(v3.sub(n, v3.scale(T, v3.dot(n, T)))); prevN = n; frames.push([T, n, v3.cross(T, n)]);
    }
    for (let i = 0; i < N; i++) {
      if (i) len += v3.dist(path[i], path[i - 1]); const [T, n, b] = frames[i], r = R(i / (N - 1)), tw = twist * len; let per = 0;
      for (let k = 0; k <= M; k++) {
        let x, y, nx, ny; if (section) { const p = section[k % M], a = section[(k - 1 + M) % M], c = section[(k + 1) % M]; x = p[0] * r; y = p[1] * r; nx = c[1] - a[1]; ny = a[0] - c[0]; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l; if (k) per += Math.hypot(p[0] - section[k - 1][0], p[1] - section[k - 1][1]) * r; }
        else { const th = (k / M) * TAU + tw; x = Math.cos(th) * r; y = Math.sin(th) * r; nx = Math.cos(th); ny = Math.sin(th); per = (k / M) * TAU * r; }
        const P = [0, 1, 2].map((j) => path[i][j] + n[j] * x + b[j] * y), Nn = [0, 1, 2].map((j) => n[j] * nx + b[j] * ny); this.vert(P, Nn, T, len, per);
      }
    }
    for (let i = 0; i < N - 1; i++) for (let k = 0; k < M; k++) { const a = base + i * (M + 1) + k, b = a + M + 1; this.idx.push(a, a + 1, b + 1, a, b + 1, b); }
    if (closed) for (let k = 0; k < M; k++) { const a = base + (N - 1) * (M + 1) + k, b = base + k; this.idx.push(a, a + 1, b + 1, a, b + 1, b); }
    else if (caps) for (const e of [0, N - 1]) {
      const [T, n, b] = frames[e], s = e ? 1 : -1, r = R(e / (N - 1)), c = this.vert(path[e], v3.scale(T, s), n, 0, 0), ring = [];
      for (let k = 0; k < M; k++) { const p = section ? [section[k][0] * r, section[k][1] * r] : [Math.cos((k / M) * TAU + twist * (e ? len : 0)) * r, Math.sin((k / M) * TAU + twist * (e ? len : 0)) * r]; ring.push(this.vert([0, 1, 2].map((j) => path[e][j] + n[j] * p[0] + b[j] * p[1]), v3.scale(T, s), n, p[0], p[1])); }
      for (let k = 0; k < M; k++) if (s > 0) this.tri(c, ring[k], ring[(k + 1) % M]); else this.tri(c, ring[(k + 1) % M], ring[k]);
    }
    return this;
  }
  cylinder(a, b, r0, r1 = r0, sides = 12, caps = true) { return this.sweep([a, b], (t) => r0 + (r1 - r0) * t, { sides, caps }); }
  sphere(r = 1, seg = 16, [sx, sy, sz] = [1, 1, 1]) { const p = []; for (let i = 0; i <= seg / 2; i++) { const a = (i / (seg / 2)) * Math.PI; p.push([Math.sin(a) * r, -Math.cos(a) * r]); } p[0][0] = 0; p[p.length - 1][0] = 0; return this.with([sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, sz, 0, 0, 0, 0, 1], (b) => b.lathe(p, seg)); }
  torus(R, r, seg = 24, sides = 8) { const P = []; for (let i = 0; i < seg; i++) { const a = (i / seg) * TAU; P.push([Math.cos(a) * R, 0, Math.sin(a) * R]); } return this.sweep(P, r, { sides, closed: true }); }
  /** Flat outline (x,y) pushed out along z by depth, with bevelled rim. Outline counter-clockwise and not self-crossing. */
  extrude(outline, depth, bevel = 0) {
    const M = outline.length, tris = earcut(outline), nrm = outline.map((p, i) => { const a = outline[(i - 1 + M) % M], c = outline[(i + 1) % M], e0 = [p[0] - a[0], p[1] - a[1]], e1 = [c[0] - p[0], c[1] - p[1]], l0 = Math.hypot(...e0) || 1, l1 = Math.hypot(...e1) || 1; return [[e0[1] / l0, -e0[0] / l0], [e1[1] / l1, -e1[0] / l1]]; });
    const inset = outline.map((p, i) => { const [a, b] = nrm[i], x = a[0] + b[0], y = a[1] + b[1], d = Math.max(0.35, (x * x + y * y) / 2); return [p[0] - x / d * bevel, p[1] - y / d * bevel]; });
    for (const s of [1, -1]) { const id = inset.map((p) => this.vert([p[0], p[1], s * depth / 2], [0, 0, s], [1, 0, 0], p[0], p[1])); for (const t of tris) if (s > 0) this.tri(id[t[0]], id[t[1]], id[t[2]]); else this.tri(id[t[0]], id[t[2]], id[t[1]]); }
    let per = 0; for (let i = 0; i < M; i++) {
      const j = (i + 1) % M, n = nrm[i][1], l = Math.hypot(outline[j][0] - outline[i][0], outline[j][1] - outline[i][1]), T = [n[1] * -1, n[0], 0], z = depth / 2 - bevel, row = (pi, pj, zz, N) => [this.vert([pi[0], pi[1], zz], N, T, per, zz), this.vert([pj[0], pj[1], zz], N, T, per + l, zz)];
      const N = [n[0], n[1], 0], a = row(outline[i], outline[j], -z, N), b = row(outline[i], outline[j], z, N); this.quadIdx(a[0], a[1], b[1], b[0]);
      if (bevel > 0) for (const s of [1, -1]) { const c = row(inset[i], inset[j], s * depth / 2, [0, 0, s]), e = s > 0 ? b : a; if (s > 0) this.quadIdx(e[0], e[1], c[1], c[0]); else this.quadIdx(e[1], e[0], c[0], c[1]); }
      per += l;
    }
    return this;
  }
  /** Finished arrays. */
  build() { return { vertices: new Uint8Array(this.buf, 0, this.n * 32).slice(), indices: new Uint32Array(this.idx), vertexCount: this.n }; }
}

/** Ear clipping for simple outlines. */
function earcut(P) {
  const id = P.map((_, i) => i), out = [], area = (a, b, c) => (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0]);
  for (let guard = 0; id.length > 3 && guard < 20000; guard++) {
    let cut = false; for (let i = 0; i < id.length; i++) {
      const a = id[(i - 1 + id.length) % id.length], b = id[i], c = id[(i + 1) % id.length]; if (area(a, b, c) <= 1e-14) continue;
      if (id.some((p) => p !== a && p !== b && p !== c && area(a, b, p) > 0 && area(b, c, p) > 0 && area(c, a, p) > 0)) continue; out.push([a, b, c]); id.splice(i, 1); cut = true; break;
    }
    if (!cut) { out.push([id[0], id[1], id[2]]); id.splice(1, 1); }
  }
  if (id.length === 3) out.push(id.slice()); return out;
}

/** Tree of moving parts. Each node: name, parent, local position and rotation. matrices() returns model-space matrices. */
export class Nodes {
  constructor() { this.list = []; this.byName = {}; }
  add(name, parent = null, p = [0, 0, 0], q = quat.id()) { const i = this.list.length; this.list.push({ name, parent: parent === null ? -1 : typeof parent === 'number' ? parent : this.byName[parent], p: p.slice(), q: q.slice(), rest: { p: p.slice(), q: q.slice() }, hidden: false }); this.byName[name] = i; return i; }
  get(name) { return this.list[this.byName[name]]; }
  matrices(root = m4.id()) { const M = []; for (const n of this.list) { const l = m4.rt(n.p, n.q, n.hidden ? 0 : n.s ?? 1); M.push(m4.mul(n.parent < 0 ? root : M[n.parent], l)); } return M; }
}
