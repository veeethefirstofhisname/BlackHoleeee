// The bottle as an exact solid of revolution: signed distances are read from a small table over (axis, radius). Needs frame.wgsl, math.wgsl.
// Table covers x in [BX0, BX0+BXW], r in [0, BRH] (bottle space). Keep in step with src/world/bottle.js.
const BX0 = -98.0; const BXW = 240.0; const BRH = 60.0;
const IOR_GLASS = 1.52; const IOR_WATER = 1.335;
const R_BODY_OUT = 45.0;

fn bottleUV(p: vec3f) -> vec2f { return vec2f((p.x - BX0) / BXW, length(p.yz) / BRH); }
/// Slow unevenness of hand-blown glass (metres): x = outer wall, y = inner wall.
fn glassWobble(p: vec3f) -> vec2f {
  let a = atan2(p.z, p.y); let q = vec3f(p.x * 0.037, cos(a) * 1.7, sin(a) * 1.7);
  return (vec2f(noise3(q), noise3(q * 1.31 + 9.7)) - 0.5) * vec2f(0.42, 0.72);
}
/// Signed distance to the outer (x) and inner (y) surface; negative inside each.
fn bottleSdf(p: vec3f) -> vec2f { return textureSampleLevel(tBottle, sLinear, bottleUV(p), 0.0).xy; }
/// Smooth gradient from a B-spline lookup, so reflections do not show the table's grid. which: 0 outer, 1 inner.
fn bottleSpline(uv: vec2f) -> vec2f {
  let size = vec2f(textureDimensions(tBottle)); let p = uv * size - 0.5; let i = floor(p); let f = p - i; let f2 = f * f; let f3 = f2 * f;
  let w0 = (1.0 - f) * (1.0 - f) * (1.0 - f) / 6.0; let w1 = (4.0 - 6.0 * f2 + 3.0 * f3) / 6.0; let w2 = (1.0 + 3.0 * f + 3.0 * f2 - 3.0 * f3) / 6.0; let w3 = f3 / 6.0;
  let g0 = w0 + w1; let g1 = w2 + w3; let h0 = (i - 0.5 + w1 / g0) / size; let h1 = (i + 1.5 + w3 / g1) / size;
  return (textureSampleLevel(tBottle, sLinear, vec2f(h0.x, h0.y), 0.0).xy * g0.x + textureSampleLevel(tBottle, sLinear, vec2f(h1.x, h0.y), 0.0).xy * g1.x) * g0.y
       + (textureSampleLevel(tBottle, sLinear, vec2f(h0.x, h1.y), 0.0).xy * g0.x + textureSampleLevel(tBottle, sLinear, vec2f(h1.x, h1.y), 0.0).xy * g1.x) * g1.y;
}
fn bottleNormal(p: vec3f, which: u32) -> vec3f {
  let uv = bottleUV(p); let e = vec2f(0.6 / BXW, 0.6 / BRH); let r = max(length(p.yz), 1e-3);
  let dx = (bottleSpline(uv + vec2f(e.x, 0.0)) - bottleSpline(uv - vec2f(e.x, 0.0)))[which]; let dr = (bottleSpline(uv + vec2f(0.0, e.y)) - bottleSpline(uv - vec2f(0.0, e.y)))[which];
  var n = normalize(vec3f(dx, dr * p.yz / r));
  let k = 0.9; let w0 = glassWobble(p)[which]; let t = basis(n);
  let wx = glassWobble(p + t[0] * k)[which] - w0; let wy = glassWobble(p + t[1] * k)[which] - w0;
  return normalize(n - (t[0] * wx + t[1] * wy) / k * 1.0);
}
/// March from p along d until the chosen surface is crossed. `side` = +1 when starting outside it, -1 when starting inside. Returns distance or -1.
fn bottleTrace(p: vec3f, d: vec3f, which: u32, side: f32, maxT: f32) -> f32 {
  var t = 0.0;
  for (var i = 0; i < 48; i++) {
    let q = p + d * t; var s = side * bottleSdf(q)[which];
    if (q.x < BX0 || q.x > BX0 + BXW || dot(q.yz, q.yz) > BRH * BRH) { s = max(s, 2.0); }
    if (s < 0.015) { return t; }
    t += s * 0.985 + 0.002; if (t > maxT) { return -1.0; }
  }
  return select(-1.0, t, abs(bottleSdf(p + d * t)[which]) < 0.3);
}
/// Where a ray from outside enters the cylinder that bounds the bottle, or -1.
fn bottleBound(p: vec3f, d: vec3f) -> vec2f {
  let R = R_BODY_OUT + 1.1; let a = dot(d.yz, d.yz); let b = dot(p.yz, d.yz); let c = dot(p.yz, p.yz) - R * R; var t0 = -1e9; var t1 = 1e9;
  if (a > 1e-7) { let h = b * b - a * c; if (h < 0.0) { return vec2f(1.0, -1.0); } let s = sqrt(h); t0 = (-b - s) / a; t1 = (-b + s) / a; } else if (c > 0.0) { return vec2f(1.0, -1.0); }
  let x0 = -85.5; let x1 = 136.5; let ix = 1.0 / select(d.x, 1e-6, abs(d.x) < 1e-6); let ta = (x0 - p.x) * ix; let tb = (x1 - p.x) * ix;
  return vec2f(max(t0, min(ta, tb)), min(t1, max(ta, tb)));
}
