// Direct light from candles, lanterns, flashes and the window, with soft shadows; plus the plain ambient fallback. Needs frame, math, brdf, surface.
const LAYER_E = 0u;   // outside the bottle
const LAYER_I = 1u;   // inside
const GLASS_TINT = vec3f(0.80, 0.90, 0.86);   // light that has crossed the wall once

fn shadowDepthToDist(s: Shadow, d: f32) -> f32 { return s.near * s.far / (s.near + d * (s.far - s.near)); }
/// 1 = fully lit. Penumbra grows with the distance between blocker and receiver, as it does for a real flame.
fn shadowAt(view: i32, p: vec3f, n: vec3f, px: vec2f) -> f32 {
  if (view < 0) { return 1.0; }
  let s = F.shadows[view]; let toL = s.pos - p; let dist = length(toL); let slope = 1.0 - sat(dot(n, toL / dist));
  let q = p + n * s.texel * dist * (1.2 + 3.0 * slope); let c = s.mat * vec4f(q, 1.0); if (c.w <= 0.0) { return 1.0; }
  let ndc = c.xyz / c.w; if (any(abs(ndc.xy) > vec2f(0.995))) { return 1.0; }
  let uv = ndcToUv(ndc.xy); let z = ndc.z; let rnd = blue4(px); let size = f32(textureDimensions(tShadow).x);
  let recv = shadowDepthToDist(s, z); let searchR = clamp(s.lightSize / recv * 0.35, 1.5 / size / s.rect.z, 0.06);
  var sum = 0.0; var cnt = 0.0;
  for (var i = 0; i < 6; i++) { let o = vogel(f32(i), 6.0, rnd.x) * searchR; let d = textureSampleLevel(tShadow, sPoint, s.rect.xy + clamp(uv + o, vec2f(0.002), vec2f(0.998)) * s.rect.zw, 0); if (d > z * 1.0005) { sum += shadowDepthToDist(s, d); cnt += 1.0; } }
  if (cnt < 0.5) { return 1.0; }
  let block = sum / cnt; let pen = clamp(s.lightSize * (recv - block) / (block * recv) * 0.5, 0.9 / size / s.rect.z, 0.05);
  var lit = 0.0; for (var i = 0; i < 10; i++) { let o = vogel(f32(i), 10.0, rnd.y) * pen; lit += textureSampleCompareLevel(tShadow, sCompare, s.rect.xy + clamp(uv + o, vec2f(0.002), vec2f(0.998)) * s.rect.zw, z * 1.0003); }
  return lit / 10.0;
}

struct LightSample { toL: vec3f, E: vec3f, spec: vec3f };   // direction to the light, illuminance at normal incidence, direction used for the highlight
fn sampleLight(L: Light, p: vec3f, r: vec3f, layer: u32) -> LightSample {
  var o: LightSample; var cross = 1.0; if ((L.inside == 1u) != (layer == LAYER_I)) { cross = 0.0; }
  if (L.kind == LIGHT_WINDOW) { o.toL = -L.axis; o.spec = -L.axis; o.E = L.color; }
  else {
    let d = L.pos - p; let d2 = max(dot(d, d), sq(L.radius)); o.toL = d / sqrt(max(dot(d, d), 1e-6)); o.E = L.color / d2 * sq(sat(1.0 - sq(d2 / sq(L.range))));
    o.spec = normalize(capsulePoint(p, r, L.pos - L.axis * L.halfLen, L.pos + L.axis * L.halfLen, L.radius));
  }
  if (cross == 0.0) { o.E *= GLASS_TINT; } return o;
}

/// Light reflected towards v by one light. Radiance per unit illuminance times E.
fn shade(s: Surface, v: vec3f, l: vec3f, lh: vec3f, rough: f32, E: vec3f) -> vec3f {
  let n = s.normal; let nl = dot(n, l); let nv = max(dot(n, v), 1e-3); let f0 = mix(vec3f(0.08 * s.spec), s.albedo, s.metal); let diff = s.albedo * (1.0 - s.metal);
  let h = normalize(v + lh); let nls = max(dot(n, lh), 0.0); let nh = sat(dot(n, h)); let vh = sat(dot(v, h)); let a = max(rough * rough, 0.002);
  var c = vec3f(0.0);
  if (nls > 0.0) { c += fSchlick(f0, vh) * dGGX(nh, a) * vSmith(nv, nls, a) * nls; }
  if (s.wet > 0.01 && nls > 0.0) { let aw = 0.0036; c = c * (1.0 - 0.6 * s.wet) + s.wet * fSchlick1(0.02, vh) * dGGX(nh, aw) * vSmith(nv, nls, aw) * nls; }
  switch (s.model) {
    case MAT_CLOTH: { c += diff * (sat(nl) * (1.0 - s.sub * 0.5) + sat(-nl) * s.sub * 0.55) / PI; c += vec3f(0.04) * sheen(nh, nv, max(nl, 1e-3), 0.5) * sat(nl); }
    case MAT_SKIN: { let w = vec3f(0.42, 0.16, 0.08) * (0.55 + 0.45 * s.sub); let wrap = sat3((vec3f(nl) + w) / sq3(1.0 + w)); c += diff * wrap / PI; c += s.albedo * vec3f(0.55, 0.11, 0.035) * s.sub * pow(sat(dot(v, -normalize(l + n * 0.35))), 2.0) * 0.6; }
    case MAT_WAX: { let w = vec3f(0.5, 0.42, 0.28); c += diff * sat3((vec3f(nl) + w) / sq3(1.0 + w)) / PI; }
    case MAT_EMISSIVE: {}
    default: { c += diff * diffuseBurley(nv, sat(nl), sat(dot(l, h)), rough) * sat(nl); }
  }
  return c * E;
}
fn sq3(x: vec3f) -> vec3f { return x * x; }

/// All direct light at a surface.
fn directLight(s: Surface, p: vec3f, v: vec3f, px: vec2f, layer: u32) -> vec3f {
  var c = vec3f(0.0); let r = reflect(-v, s.normal);
  for (var i = 0u; i < F.lightCount; i++) {
    let L = F.lights[i]; let q = sampleLight(L, p, r, layer); if (max(q.E.x, q.E.y) < 1e-4) { continue; }
    let through = s.model == MAT_CLOTH || s.model == MAT_SKIN || s.model == MAT_WAX; if (!through && dot(s.normal, q.toL) < -0.05 && dot(s.normal, q.spec) < 0.0) { continue; }
    let sh = shadowAt(select(L.shadowE, L.shadowI, layer == LAYER_I), p, s.normal * select(1.0, sign(dot(s.normal, q.toL) + 1e-4), through), px);
    // A source of real size blurs the highlight: widen the lobe and keep its energy.
    let a = s.rough * s.rough; let a1 = sat(a + L.radius / (2.5 * max(distance(L.pos, p), 1.0))); let rough1 = sqrt(a1);
    c += shade(s, v, q.toL, q.spec, mix(s.rough, rough1, 0.7), q.E) * sh;
  }
  return c;
}
/// Plain ambient light: storm sky above and sea below inside the bottle, dim warm room outside.
fn ambientLight(s: Surface, v: vec3f, layer: u32) -> vec3f {
  let n = s.normal; let up = n.y * 0.5 + 0.5; var E: vec3f; var spec: vec3f; let r = reflect(-v, n);
  if (layer == LAYER_I) { let sky = F.ambientI.rgb; let sea = sky * vec3f(0.10, 0.16, 0.15); E = mix(sea, sky, up); spec = mix(sea, sky * 1.15, smoothstep(-0.25, 0.35, r.y)); }
  else { let a = F.ambientE.rgb; E = a * mix(vec3f(0.9, 0.62, 0.42), vec3f(0.75, 0.85, 1.1), up); spec = E * 0.8; }
  let f0 = mix(vec3f(0.08 * s.spec), s.albedo, s.metal); let b = envBRDF(s.rough, max(dot(n, v), 1e-3)); var c = s.albedo * (1.0 - s.metal) * E / PI + spec / PI * (f0 * b.x + b.y);
  if (s.wet > 0.01) { c += s.wet * spec / PI * fSchlick1(0.02, max(dot(n, v), 0.0)); }
  return c * s.ao;
}
fn emission(s: Surface) -> vec3f { if (s.model == MAT_EMISSIVE) { return s.albedo * (exp2(16.0 * s.spec) - 1.0); } if (s.model == MAT_WAX) { return s.albedo * vec3f(1.0, 0.62, 0.25) * s.sub * s.sub * 400.0; } return vec3f(0.0); }
