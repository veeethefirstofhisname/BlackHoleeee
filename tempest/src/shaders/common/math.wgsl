// Hashes, noise and packing. No bindings.
const PI = 3.14159265359;
const TAU = 6.28318530718;
fn sat(x: f32) -> f32 { return clamp(x, 0.0, 1.0); }
fn sat3(x: vec3f) -> vec3f { return clamp(x, vec3f(0.0), vec3f(1.0)); }
fn sq(x: f32) -> f32 { return x * x; }
fn luma(c: vec3f) -> f32 { return dot(c, vec3f(0.2126, 0.7152, 0.0722)); }
fn remap(x: f32, a: f32, b: f32, c: f32, d: f32) -> f32 { return c + (d - c) * sat((x - a) / (b - a)); }

fn pcg(v: u32) -> u32 { let s = v * 747796405u + 2891336453u; let w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u; return (w >> 22u) ^ w; }
fn pcg3(v0: vec3u) -> vec3u { var v = v0 * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> vec3u(16u); v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
fn hash1(n: f32) -> f32 { return f32(pcg(bitcast<u32>(i32(floor(n))))) / 4294967295.0; }
fn hash2(p: vec2f) -> vec2f { return vec2f(pcg3(vec3u(bitcast<vec2u>(vec2i(floor(p))), 7u)).xy) / 4294967295.0; }
fn hash3(p: vec3f) -> vec3f { return vec3f(pcg3(bitcast<vec3u>(vec3i(floor(p))))) / 4294967295.0; }
fn hash21(p: vec2f) -> f32 { return hash2(p).x; }
fn hash31(p: vec3f) -> f32 { return hash3(p).x; }

/// Value noise in 0..1 with its gradient in yzw.
fn noiseD(x: vec3f) -> vec4f {
  let i = floor(x); let w = x - i; let u = w * w * w * (w * (w * 6.0 - 15.0) + 10.0); let du = 30.0 * w * w * (w * (w - 2.0) + 1.0);
  let a = hash31(i); let b = hash31(i + vec3f(1, 0, 0)); let c = hash31(i + vec3f(0, 1, 0)); let d = hash31(i + vec3f(1, 1, 0));
  let e = hash31(i + vec3f(0, 0, 1)); let f = hash31(i + vec3f(1, 0, 1)); let g = hash31(i + vec3f(0, 1, 1)); let h = hash31(i + vec3f(1, 1, 1));
  let k0 = a; let k1 = b - a; let k2 = c - a; let k3 = e - a; let k4 = a - b - c + d; let k5 = a - c - e + g; let k6 = a - b - e + f; let k7 = -a + b + c - d + e - f - g + h;
  return vec4f(k0 + k1 * u.x + k2 * u.y + k3 * u.z + k4 * u.x * u.y + k5 * u.y * u.z + k6 * u.z * u.x + k7 * u.x * u.y * u.z,
    du * vec3f(k1 + k4 * u.y + k6 * u.z + k7 * u.y * u.z, k2 + k5 * u.z + k4 * u.x + k7 * u.z * u.x, k3 + k6 * u.x + k5 * u.y + k7 * u.x * u.y));
}
fn noise3(x: vec3f) -> f32 { return noiseD(x).x; }
fn noise2(x: vec2f) -> f32 {
  let i = floor(x); let w = x - i; let u = w * w * (3.0 - 2.0 * w);
  return mix(mix(hash21(i), hash21(i + vec2f(1, 0)), u.x), mix(hash21(i + vec2f(0, 1)), hash21(i + vec2f(1, 1)), u.x), u.y);
}
const ROT3 = mat3x3f(0.00, 0.80, 0.60, -0.80, 0.36, -0.48, -0.60, -0.48, 0.64);
fn fbm3(p0: vec3f, oct: i32) -> f32 { var p = p0; var a = 0.5; var s = 0.0; var n = 0.0; for (var i = 0; i < oct; i++) { s += a * noise3(p); n += a; a *= 0.5; p = ROT3 * p * 2.02; } return s / n; }
fn fbm2(p0: vec2f, oct: i32) -> f32 { var p = p0; var a = 0.5; var s = 0.0; var n = 0.0; for (var i = 0; i < oct; i++) { s += a * noise2(p); n += a; a *= 0.5; p = mat2x2f(0.8, 0.6, -0.6, 0.8) * p * 2.03 + 17.3; } return s / n; }
/// Distance to the nearest and second nearest feature point, and the nearest cell's hash.
fn worley2(p: vec2f) -> vec3f {
  let i = floor(p); let f = p - i; var d1 = 9.0; var d2 = 9.0; var id = 0.0;
  for (var y = -1; y <= 1; y++) { for (var x = -1; x <= 1; x++) { let g = vec2f(f32(x), f32(y)); let h = hash2(i + g); let r = g + h - f; let d = dot(r, r); if (d < d1) { d2 = d1; d1 = d; id = h.x * 7.13 + h.y; } else if (d < d2) { d2 = d; } } }
  return vec3f(sqrt(d1), sqrt(d2), fract(id));
}

fn octEncode(n0: vec3f) -> vec2f { let n = n0 / (abs(n0.x) + abs(n0.y) + abs(n0.z)); let s = select(vec2f(-1.0), vec2f(1.0), n.xy >= vec2f(0.0)); return select((1.0 - abs(n.yx)) * s, n.xy, n.z >= 0.0); }
fn octDecode(e: vec2f) -> vec3f { var n = vec3f(e, 1.0 - abs(e.x) - abs(e.y)); let t = max(-n.z, 0.0); n.x += select(t, -t, n.x >= 0.0); n.y += select(t, -t, n.y >= 0.0); return normalize(n); }
/// Orthonormal basis around n (Duff et al. 2017): columns are two tangents and n.
fn basis(n: vec3f) -> mat3x3f { let s = select(-1.0, 1.0, n.z >= 0.0); let a = -1.0 / (s + n.z); let b = n.x * n.y * a; return mat3x3f(vec3f(1.0 + s * n.x * n.x * a, s * b, -s * n.x), vec3f(b, s + n.y * n.y * a, -n.y), n); }
fn vogel(i: f32, n: f32, rot: f32) -> vec2f { let r = sqrt((i + 0.5) / n); let a = i * 2.39996323 + rot * TAU; return r * vec2f(cos(a), sin(a)); }
/// Blackbody-like tint of a candle at relative heat 0..1, linear sRGB.
fn fireColor(t: f32) -> vec3f { return vec3f(1.0, 0.36 + 0.28 * t, 0.06 + 0.24 * t * t); }
