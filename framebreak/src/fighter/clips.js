// Clip pack reader. The same pack feeds the renderer (poses) and the simulation (root travel, strike points).
import { bytes } from '../core/files.js'
export class ClipPack {
  constructor(meta, buffer) {
    Object.assign(this, { fighter: meta.fighter, bones: meta.bones, slides: meta.slides, face: meta.face, points: meta.points })
    this.nb = meta.bones.length; this.ns = meta.slides.length; this.nf = meta.face.length; this.np = meta.points.length
    this.index = Object.fromEntries(meta.points.map((p, i) => [p, i]))
    this.clips = {}
    const pad = n => n + (-n & 3)
    for (const c of meta.clips) {
      const N = c.frames + 1
      let o = c.offset
      const take = (T, n) => { const a = new T(buffer, o, n); o += pad(n * T.BYTES_PER_ELEMENT); return a }
      this.clips[c.name] = {
        ...c, n: N,
        q: take(Int16Array, N * this.nb * 4), pelvis: take(Float32Array, N * 3), root: take(Float32Array, N * 2),
        slide: take(Float32Array, N * this.ns), faceData: take(Float32Array, N * this.nf), pts: take(Int16Array, N * this.np * 3)
      }
    }
  }
  static async load(url) {
    const [m, b] = await Promise.all([fetch(url + '.anim.json').then(r => r.json()), bytes(url + '.anim.bin')])
    return new ClipPack(m, b)
  }
  get(name) {
    const c = this.clips[name]
    if (!c) throw new Error(`${this.fighter} has no clip "${name}"`)
    return c
  }
  /** Point position (forward, up, left) in metres relative to the root. */
  point(clip, name, frame, out = [0, 0, 0]) {
    const i = Math.max(0, Math.min(clip.n - 1, Math.round(frame))), k = (i * this.np + this.index[name]) * 3
    out[0] = clip.pts[k] / 1000; out[1] = clip.pts[k + 1] / 1000; out[2] = clip.pts[k + 2] / 1000
    return out
  }
}

export class Pose {
  constructor(pack) {
    this.q = new Float32Array(pack.nb * 4); this.p = new Float32Array(3); this.s = new Float32Array(pack.ns); this.f = new Float32Array(pack.nf)
    for (let i = 0; i < pack.nb; i++) this.q[i * 4 + 3] = 1
  }
  copy(o) { this.q.set(o.q); this.p.set(o.p); this.s.set(o.s); this.f.set(o.f); return this }
}

const K = 1 / 32767
export function sample(pack, clip, frame, out) {
  let t = clip.loop ? ((frame % clip.frames) + clip.frames) % clip.frames : Math.max(0, Math.min(clip.frames, frame))
  const i = Math.min(Math.floor(t), clip.n - 2 < 0 ? 0 : clip.n - 2), u = t - i, j = Math.min(i + 1, clip.n - 1)
  const nb = pack.nb * 4, a = i * nb, b = j * nb, q = clip.q, o = out.q
  for (let k = 0; k < nb; k += 4) {
    let x = q[a + k], y = q[a + k + 1], z = q[a + k + 2], w = q[a + k + 3]
    if (u > 0) {
      let X = q[b + k], Y = q[b + k + 1], Z = q[b + k + 2], W = q[b + k + 3]
      if (x * X + y * Y + z * Z + w * W < 0) { X = -X; Y = -Y; Z = -Z; W = -W }
      x += (X - x) * u; y += (Y - y) * u; z += (Z - z) * u; w += (W - w) * u
      const l = 1 / Math.sqrt(x * x + y * y + z * z + w * w)
      x *= l; y *= l; z *= l; w *= l
    } else { x *= K; y *= K; z *= K; w *= K }
    o[k] = x; o[k + 1] = y; o[k + 2] = z; o[k + 3] = w
  }
  const mix = (src, n, dst) => { for (let k = 0; k < n; k++) dst[k] = src[i * n + k] + (src[j * n + k] - src[i * n + k]) * u }
  mix(clip.pelvis, 3, out.p); mix(clip.slide, pack.ns, out.s); mix(clip.faceData, pack.nf, out.f)
  return out
}

/** out = a toward b by t (nlerp). */
export function blend(a, b, t, out) {
  const A = a.q, B = b.q, O = out.q
  for (let k = 0; k < A.length; k += 4) {
    const s = A[k] * B[k] + A[k + 1] * B[k + 1] + A[k + 2] * B[k + 2] + A[k + 3] * B[k + 3] < 0 ? -t : t, r = 1 - t
    const x = A[k] * r + B[k] * s, y = A[k + 1] * r + B[k + 1] * s, z = A[k + 2] * r + B[k + 2] * s, w = A[k + 3] * r + B[k + 3] * s
    const l = 1 / Math.sqrt(x * x + y * y + z * z + w * w)
    O[k] = x * l; O[k + 1] = y * l; O[k + 2] = z * l; O[k + 3] = w * l
  }
  for (const c of ['p', 's', 'f']) for (let i = 0; i < a[c].length; i++) out[c][i] = a[c][i] + (b[c][i] - a[c][i]) * t
  return out
}
