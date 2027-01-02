// Stand-in water surface.
#include "common/frame.wgsl"
#include "common/math.wgsl"
#include "common/brdf.wgsl"
#include "common/bottle.wgsl"
#include "common/sea.wgsl"
#include "common/ship.wgsl"
struct V { @builtin(position) clip: vec4f, @location(0) world: vec3f, @location(1) xz: vec2f };
const N = 360u;
@vertex fn vs(@builtin(vertex_index) vi: u32) -> V {
  let q = vi / 6u; let c = array<vec2u, 6>(vec2u(0, 0), vec2u(0, 1), vec2u(1, 1), vec2u(0, 0), vec2u(1, 1), vec2u(1, 0))[vi % 6u]; let g = vec2f(vec2u(q % N, q / N) + c) / f32(N);
  let xz = (g - 0.5) * vec2f(190.0, 92.0); let d = seaDisp(xz); let p = vec3f(xz.x + d.x, F.seaLevel + d.y, xz.y + d.z); let w = (F.sea * vec4f(p, 1.0)).xyz; return V(F.viewProj * vec4f(w, 1.0), w, xz);
}
@fragment fn fs(i: V) -> @location(0) vec4f {
  if (bottleSdf(toBottle(i.world)).y > 0.0 || seaInHull(i.world)) { discard; }
  let inf = seaInfo(i.xz); let n = normalize((F.sea * vec4f(-inf.x, 1.0, -inf.y, 0.0)).xyz); let v = normalize(F.camPos - i.world); let fr = fresnelDielectric(max(dot(n, v), 0.02), IOR_WATER); let r = reflect(-v, n);
  var c = mix(vec3f(0.05, 0.12, 0.10), F.ambientI.rgb / PI * mix(0.35, 1.1, smoothstep(0.0, 0.5, r.y)), fr);
  for (var k = 0u; k < F.lightCount; k++) { let L = F.lights[k]; if (L.kind == LIGHT_WINDOW) { continue; } let d = L.pos - i.world; let l = normalize(d); let h = normalize(l + v); let E = L.color / dot(d, d); c += E * (fr * dGGX(sat(dot(n, h)), 0.03) * 0.25 + 0.006 * sat(l.y + 0.3)); }
  return vec4f(mix(c, (F.ambientI.rgb + 12.0) * 0.25, inf.z * 0.8), 1.0);
}
