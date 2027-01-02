// Joins the two layers: what is outside the bottle, what is inside, and the glass between them.
// First version: a straight look through the glass with a plain reflection. src/shaders/render/glass.wgsl replaces it.
#include "common/frame.wgsl"
#include "common/math.wgsl"
#include "common/brdf.wgsl"
#include "common/bottle.wgsl"
@group(1) @binding(0) var tOut: texture_2d<f32>;        // lit layer outside the bottle
@group(1) @binding(1) var tOutDepth: texture_depth_2d;
@group(1) @binding(2) var tIn: texture_2d<f32>;         // lit layer inside
@group(1) @binding(3) var tInDepth: texture_depth_2d;
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let px = vec2u(pos.xy); let uv = pos.xy * F.res.zw; let ray = viewRay(uv); let d = normalize(ray); let k = length(ray);
  let dOut = linearDepth(textureLoad(tOutDepth, px, 0)) * k; let dIn = linearDepth(textureLoad(tInDepth, px, 0)) * k;
  let cOut = textureLoad(tOut, px, 0).rgb; let cIn = textureLoad(tIn, px, 0).rgb;
  let p = toBottle(F.camPos); let dir = (F.invBottle * vec4f(d, 0.0)).xyz;
  if (F.camIn > 0.5) { let t = bottleTrace(p, dir, 1u, -1.0, 1000.0); if (dIn < t || t < 0.0) { return vec4f(cIn, 1.0); } return vec4f(cOut * GT + vec3f(0.02), 1.0); }
  let b = bottleBound(p, dir); if (b.x > b.y || b.y < 0.0) { return vec4f(cOut, 1.0); }
  let t0 = max(b.x, 0.0); let t = bottleTrace(p + dir * t0, dir, 0u, 1.0, b.y - t0); if (t < 0.0 || t + t0 > dOut) { return vec4f(cOut, 1.0); }
  let n = bottleNormal(p + dir * (t + t0), 0u); let fr = fresnelDielectric(dot(n, -dir), IOR_GLASS);
  let through = select(cOut * GT, cIn, dIn < 1e6); return vec4f(mix(through * GT, vec3f(2.0, 2.2, 2.4), fr), 1.0);
}
const GT = vec3f(0.80, 0.90, 0.86);
