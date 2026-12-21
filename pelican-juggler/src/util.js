import * as THREE from 'three';

export const TAU = Math.PI * 2;
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const ease = (t) => t * t * (3 - 2 * t);
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const col = (hex) => new THREE.Color(hex);

export function rng(seed = 1) {
  let s = seed >>> 0;
  const f = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  f.range = (a, b) => a + f() * (b - a);
  f.pick = (arr) => arr[Math.floor(f() * arr.length)];
  f.sign = () => (f() < 0.5 ? -1 : 1);
  return f;
}

/* ---------------- value noise (seamless in 3D) ---------------- */
function hash3(x, y, z) {
  let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(z | 0, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
export function noise3(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const xf = x - xi, yf = y - yi, zf = z - zi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf), w = zf * zf * (3 - 2 * zf);
  const a = lerp(hash3(xi, yi, zi), hash3(xi + 1, yi, zi), u);
  const b = lerp(hash3(xi, yi + 1, zi), hash3(xi + 1, yi + 1, zi), u);
  const c = lerp(hash3(xi, yi, zi + 1), hash3(xi + 1, yi, zi + 1), u);
  const d = lerp(hash3(xi, yi + 1, zi + 1), hash3(xi + 1, yi + 1, zi + 1), u);
  return lerp(lerp(a, b, v), lerp(c, d, v), w);
}
export function fbm3(x, y, z, oct = 5) {
  let s = 0, a = 0.5, f = 1;
  for (let i = 0; i < oct; i++) { s += a * noise3(x * f, y * f, z * f); a *= 0.5; f *= 2.03; }
  return s / (1 - a * 2);
}

/* ---------------- canvas textures ---------------- */
export function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return [c, c.getContext('2d', { willReadFrequently: true })];
}
export function tex(c, { srgb = true, repeat = false, aniso = 8 } = {}) {
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.wrapS = t.wrapT = repeat ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
  t.anisotropy = aniso;
  return t;
}
/** Tangent-space normal map from a grayscale height canvas (tiles). */
export function normalFromHeight(src, strength = 2) {
  const w = src.width, h = src.height;
  const sd = src.getContext('2d').getImageData(0, 0, w, h).data;
  const [c, g] = canvas(w, h);
  const out = g.createImageData(w, h);
  const d = out.data;
  const H = (x, y) => sd[(((y + h) % h) * w + ((x + w) % w)) * 4] / 255;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const dx = (H(x + 1, y) - H(x - 1, y)) * strength;
      const dy = (H(x, y + 1) - H(x, y - 1)) * strength;
      const l = Math.hypot(dx, dy, 1);
      const i = (y * w + x) * 4;
      d[i] = (-dx / l * 0.5 + 0.5) * 255;
      d[i + 1] = (dy / l * 0.5 + 0.5) * 255;
      d[i + 2] = (1 / l * 0.5 + 0.5) * 255;
      d[i + 3] = 255;
    }
  }
  g.putImageData(out, 0, 0);
  return tex(c, { srgb: false, repeat: true });
}
/** Fill a canvas per pixel: fn(u, v) -> [r,g,b,a?] in 0..255 */
export function pixels(w, h, fn) {
  const [c, g] = canvas(w, h);
  const img = g.createImageData(w, h);
  const d = img.data;
  for (let y = 0; y < h; y++) {
    for (let x = 0; x < w; x++) {
      const r = fn(x / w, y / h, x, y);
      const i = (y * w + x) * 4;
      d[i] = r[0]; d[i + 1] = r[1]; d[i + 2] = r[2]; d[i + 3] = r[3] ?? 255;
    }
  }
  g.putImageData(img, 0, 0);
  return c;
}
/** Speckled noise height canvas used for leather, felt, skin, fabric. */
export function grainCanvas(size = 256, scale = 24, oct = 4, contrast = 1.6) {
  return pixels(size, size, (u, v) => {
    // sample on a torus so it tiles
    const a = u * TAU, b = v * TAU, k = scale / TAU;
    const n = fbm3(Math.cos(a) * k + 7, Math.sin(a) * k + Math.cos(b) * k, Math.sin(b) * k, oct);
    const x = clamp((n - 0.5) * contrast + 0.5) * 255;
    return [x, x, x];
  });
}

/* ---------------- curves / profiles ---------------- */
/** Catmull-Rom through evenly spaced scalar keys, t in 0..1 */
export function prof(keys, t) {
  const n = keys.length - 1;
  const x = clamp(t) * n;
  const i = Math.min(n - 1, Math.floor(x));
  const f = x - i;
  const p0 = keys[Math.max(0, i - 1)], p1 = keys[i], p2 = keys[i + 1], p3 = keys[Math.min(n, i + 2)];
  const f2 = f * f, f3 = f2 * f;
  return 0.5 * (2 * p1 + (-p0 + p2) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f2 + (-p0 + 3 * p1 - 3 * p2 + p3) * f3);
}
export const curve = (pts) => new THREE.CatmullRomCurve3(pts.map((p) => V(...p)), false, 'centripetal');

/**
 * Loft along a curve lying (mostly) in the XY plane.
 * Returns {point(u,a,out), normal(u,a,out)}; a = 0 is "top" (N), a = +PI/2 faces +Z.
 */
export function loftSurface(path, ry, rz, shape) {
  const Z = V(0, 0, 1);
  const T = V(), N = V(), P = V(), S = V();
  const point = (u, a, out = V()) => {
    const uu = clamp(u);
    path.getPoint(uu, P);
    path.getTangent(uu, T);
    N.crossVectors(Z, T).normalize();
    S.crossVectors(T, N).normalize();
    let cy = Math.cos(a) * prof(ry, uu);
    const cz = Math.sin(a) * prof(rz, uu);
    if (shape) cy = shape(uu, a, cy);
    return out.copy(P).addScaledVector(N, cy).addScaledVector(S, cz);
  };
  const a1 = V(), a2 = V(), b1 = V(), b2 = V();
  const normal = (u, a, out = V()) => {
    const e = 0.004;
    const uu = clamp(u, e, 1 - e);
    point(uu + e, a, a1); point(uu - e, a, a2);
    point(uu, a + 0.02, b1); point(uu, a - 0.02, b2);
    a1.sub(a2); b1.sub(b2);
    out.crossVectors(a1, b1).normalize();
    point(uu, a, a2);
    path.getPoint(uu, b2);
    if (out.dot(a2.sub(b2)) < 0) out.negate();
    return out;
  };
  return { point, normal, path };
}

/** Mesh geometry from a parametric grid fn(u, v, out). Seam normals welded when wrapV. */
export function gridGeo(nu, nv, fn, { wrapV = false, color, flip = false } = {}) {
  const pos = new Float32Array((nu + 1) * (nv + 1) * 3);
  const uv = new Float32Array((nu + 1) * (nv + 1) * 2);
  const colors = color ? new Float32Array((nu + 1) * (nv + 1) * 3) : null;
  const p = V(), c = new THREE.Color();
  let k = 0;
  for (let i = 0; i <= nu; i++) {
    for (let j = 0; j <= nv; j++, k++) {
      const u = i / nu, v = j / nv;
      fn(u, v, p);
      pos.set([p.x, p.y, p.z], k * 3);
      uv.set([u, v], k * 2);
      if (color) { color(u, v, c, p); colors.set([c.r, c.g, c.b], k * 3); }
    }
  }
  const idx = [];
  for (let i = 0; i < nu; i++) {
    for (let j = 0; j < nv; j++) {
      const a = i * (nv + 1) + j, b = a + nv + 1;
      if (flip) idx.push(a, a + 1, b, b, a + 1, b + 1);
      else idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  if (color) g.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  if (wrapV) weld(g, nu, nv);
  return g;
}
export function weld(g, nu, nv) {
  const n = g.attributes.normal;
  const a = V(), b = V();
  for (let i = 0; i <= nu; i++) {
    const s = i * (nv + 1), e = s + nv;
    a.fromBufferAttribute(n, s); b.fromBufferAttribute(n, e);
    a.add(b).normalize();
    n.setXYZ(s, a.x, a.y, a.z); n.setXYZ(e, a.x, a.y, a.z);
  }
}
/** Loft geometry from a loftSurface, outward facing. */
export function loftGeo(surf, nu, na, opts = {}) {
  const g = gridGeo(nu, na, (u, v, p) => surf.point(u, v * TAU, p), { wrapV: true, ...opts });
  orientOutward(g, surf.path);
  return g;
}
function orientOutward(g, path) {
  // make sure triangle winding produces outward normals
  const n = g.attributes.normal, p = g.attributes.position;
  const i = Math.floor(p.count / 2);
  const c = path.getPoint(0.5);
  const d = V().fromBufferAttribute(p, i).sub(c);
  if (d.dot(V().fromBufferAttribute(n, i)) < 0) {
    const ix = g.index.array;
    for (let k = 0; k < ix.length; k += 3) { const t = ix[k + 1]; ix[k + 1] = ix[k + 2]; ix[k + 2] = t; }
    g.computeVertexNormals();
  }
}

/** Tube with varying radius along a curve (parallel-transport frames). */
export function taper(path, radius, { nu = 24, nr = 10, cap = true } = {}) {
  const frames = path.computeFrenetFrames(nu, false);
  const P = V();
  const g = gridGeo(nu, nr, (u, v, out) => {
    const i = Math.round(u * nu);
    path.getPointAt(u, P);
    let r = typeof radius === 'function' ? radius(u) : radius;
    if (cap && (i === 0 || i === nu)) r = 0.0001;
    const a = v * TAU;
    out.copy(P).addScaledVector(frames.normals[i], Math.cos(a) * r).addScaledVector(frames.binormals[i], Math.sin(a) * r);
  }, { wrapV: true });
  return g;
}

/** Cylinder between two points. */
export function rod(a, b, r, mat, seg = 10, r2 = r) {
  const d = V().subVectors(b, a);
  const g = new THREE.CylinderGeometry(r2, r, d.length(), seg, 1);
  const m = new THREE.Mesh(g, mat);
  m.position.copy(a).addScaledVector(d, 0.5);
  m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
  return m;
}
const _d = V(), _y = V(0, 1, 0);
/** Re-pose a unit-height cylinder (or anything built along +Y from 0..1) between a and b. */
export function aim(mesh, a, b) {
  _d.subVectors(b, a);
  const len = _d.length();
  mesh.position.copy(a);
  mesh.scale.set(1, len, 1);
  mesh.quaternion.setFromUnitVectors(_y, _d.multiplyScalar(1 / len));
}

/** Two-bone IK: returns joint position given root, target, lengths and a pole hint. */
export function ik2(root, target, l1, l2, pole, out = V()) {
  const d = V().subVectors(target, root);
  const dist = clamp(d.length(), Math.abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3);
  const dir = d.normalize();
  const a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist);
  const h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
  const p = V().copy(pole).addScaledVector(dir, -pole.dot(dir)).normalize();
  return out.copy(root).addScaledVector(dir, a).addScaledVector(p, h);
}

/** Set a matrix from position + basis, with scale. */
export function basis(m, pos, X, Y, Z, sx = 1, sy = 1, sz = 1) {
  m.set(
    X.x * sx, Y.x * sy, Z.x * sz, pos.x,
    X.y * sx, Y.y * sy, Z.y * sz, pos.y,
    X.z * sx, Y.z * sy, Z.z * sz, pos.z,
    0, 0, 0, 1,
  );
  return m;
}

/** Merge non-indexed-compatible geometries, keeping position/normal/uv/color. */
export function merge(list) {
  let nv = 0, ni = 0;
  for (const g of list) { nv += g.attributes.position.count; ni += g.index ? g.index.count : g.attributes.position.count; }
  const pos = new Float32Array(nv * 3), nor = new Float32Array(nv * 3), uv = new Float32Array(nv * 2), colr = new Float32Array(nv * 3).fill(1);
  const idx = new Uint32Array(ni);
  let v = 0, i = 0;
  for (const g of list) {
    const c = g.attributes.position.count;
    pos.set(g.attributes.position.array, v * 3);
    if (g.attributes.normal) nor.set(g.attributes.normal.array, v * 3);
    if (g.attributes.uv) uv.set(g.attributes.uv.array, v * 2);
    if (g.attributes.color) colr.set(g.attributes.color.array, v * 3);
    if (g.index) for (let k = 0; k < g.index.count; k++) idx[i++] = g.index.array[k] + v;
    else for (let k = 0; k < c; k++) idx[i++] = k + v;
    v += c;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
  out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  out.setAttribute('color', new THREE.BufferAttribute(colr, 3));
  out.setIndex(new THREE.BufferAttribute(idx, 1));
  return out;
}
/** Paint a whole geometry with one color (for merging). */
export function paint(g, color) {
  const c = new THREE.Color(color);
  const n = g.attributes.position.count;
  const a = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) a.set([c.r, c.g, c.b], i * 3);
  g.setAttribute('color', new THREE.BufferAttribute(a, 3));
  return g;
}

export function mesh(geo, mat, { cast = true, receive = true, pos, rot, scale } = {}) {
  const m = new THREE.Mesh(geo, mat);
  m.castShadow = cast; m.receiveShadow = receive;
  if (pos) m.position.set(...pos);
  if (rot) m.rotation.set(...rot);
  if (scale) Array.isArray(scale) ? m.scale.set(...scale) : m.scale.setScalar(scale);
  return m;
}

/**
 * Bake every still mesh under `root` into one mesh per material, to save draw calls.
 * Anything flagged userData.dynamic (and everything below it) is left alone.
 */
export function mergeStatic(root) {
  root.updateMatrixWorld(true);
  const inverse = root.matrixWorld.clone().invert();
  const buckets = new Map(), used = [];
  const visit = (o) => {
    for (const child of [...o.children]) {
      if (child.userData.dynamic) continue;
      if (child.children.length) { visit(child); continue; }
      if (!child.isMesh || child.isInstancedMesh || !child.matrixAutoUpdate || !child.visible) continue;
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      if (mats.some((m) => m.transparent)) continue;
      const rel = inverse.clone().multiply(child.matrixWorld);
      const source = child.geometry.index ? child.geometry : child.geometry.clone();
      if (!source.index) source.setIndex([...Array(source.attributes.position.count).keys()]);
      mats.forEach((mat, i) => {
        const g = source.clone();
        if (Array.isArray(child.material)) {
          const part = source.groups[i];
          if (!part) return;
          g.setIndex(Array.from(source.index.array.slice(part.start, part.start + part.count)));
        }
        g.applyMatrix4(rel);
        const key = `${mat.uuid}|${child.castShadow}|${child.receiveShadow}`;
        if (!buckets.has(key)) buckets.set(key, { mat, cast: child.castShadow, receive: child.receiveShadow, list: [] });
        buckets.get(key).list.push(g);
      });
      used.push(child);
    }
  };
  visit(root);
  used.forEach((m) => m.removeFromParent());
  for (const b of buckets.values()) root.add(mesh(merge(b.list), b.mat, { cast: b.cast, receive: b.receive }));
  return root;
}
