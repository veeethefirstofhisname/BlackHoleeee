// Stand-in candle flame: a glowing teardrop facing the camera.
#include "common/frame.wgsl"
#include "common/math.wgsl"
struct V { @builtin(position) clip: vec4f, @location(0) q: vec2f, @location(1) @interpolate(flat) id: u32 };
@vertex fn vs(@builtin(vertex_index) vi: u32, @builtin(instance_index) id: u32) -> V {
  let c = array<vec2f, 6>(vec2f(-1, 0), vec2f(1, 0), vec2f(1, 1), vec2f(-1, 0), vec2f(1, 1), vec2f(-1, 1))[vi % 6u]; let f = F.flames[id]; let right = F.invView[0].xyz; let y = c.y * 1.15 - 0.05;
  let p = f.pos + vec3f(0, 1, 0) * (y * f.height) + f.tilt * y * y + right * c.x * f.radius * 1.6; return V(F.viewProj * vec4f(p, 1.0), vec2f(c.x * 1.6, y), id);
}
@fragment fn fs(i: V) -> @location(0) vec4f {
  let y = i.q.y; let w = max(1e-3, pow(sat(y * 3.2 + 0.05), 0.6) * pow(sat(1.0 - y), 0.75) * 1.12); let r = abs(i.q.x) / w; let body = exp(-r * r * 2.2) * smoothstep(1.25, 0.8, r) * smoothstep(-0.05, 0.06, y) * smoothstep(1.0, 0.86, y);
  let hot = smoothstep(0.02, 0.3, y); let c = mix(vec3f(0.06, 0.10, 0.42) * 300.0, fireColor(0.75) * 9000.0, hot) * body * F.flames[i.id].power; return vec4f(c, body * hot * 0.85);
}
