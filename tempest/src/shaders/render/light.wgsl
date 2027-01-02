// Deferred lighting of one layer (outside or inside the bottle): reads the geometry buffers, writes linear light in cd/m2.
#include "common/frame.wgsl"
#include "common/math.wgsl"
#include "common/brdf.wgsl"
#include "common/surface.wgsl"
#include "common/light.wgsl"
@group(1) @binding(0) var gA: texture_2d<f32>;
@group(1) @binding(1) var gB: texture_2d<f32>;
@group(1) @binding(2) var gC: texture_2d<f32>;
@group(1) @binding(3) var gDepth: texture_depth_2d;
override LAYER: u32 = 0u;
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let px = vec2u(pos.xy); let d = textureLoad(gDepth, px, 0); if (d <= 0.0) { discard; }
  let s = unpackSurface(textureLoad(gA, px, 0), textureLoad(gB, px, 0), textureLoad(gC, px, 0)); let uv = pos.xy * F.res.zw; let p = worldAt(uv, d); let v = normalize(F.camPos - p);
  return vec4f(directLight(s, p, v, pos.xy, LAYER) + ambientLight(s, v, LAYER) + emission(s), 1.0);
}
#if DEBUG
override VIEW: u32 = 0u;
@fragment fn fsDebug(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let px = vec2u(pos.xy); let d = textureLoad(gDepth, px, 0); if (d <= 0.0) { discard; }
  let s = unpackSurface(textureLoad(gA, px, 0), textureLoad(gB, px, 0), textureLoad(gC, px, 0)); var c = s.albedo;
  if (VIEW == 1u) { c = s.normal * 0.5 + 0.5; } if (VIEW == 2u) { c = vec3f(s.rough); } if (VIEW == 3u) { c = vec3f(s.ao); } if (VIEW == 4u) { c = vec3f(s.metal, s.wet, s.sub); } if (VIEW == 5u) { c = vec3f(fract(log2(linearDepth(d)))); }
  return vec4f(c * 60.0, 1.0);
}
#endif
