// Stand-in sea: a handful of trochoidal waves written into the shared sea textures.
#include "common/frame.wgsl"
@group(1) @binding(0) var oDisp: texture_storage_2d<rgba16float, write>;
@group(1) @binding(1) var oInfo: texture_storage_2d<rgba16float, write>;
@group(1) @binding(2) var<uniform> W: array<vec4f, 12>;   // kx, kz, amplitude, phase
@compute @workgroup_size(8, 8) fn main(@builtin(global_invocation_id) id: vec3u) {
  let n = textureDimensions(oDisp); let x = ((vec2f(id.xy) + 0.5) / vec2f(n) - 0.5) * F.seaSize; var d = vec3f(0.0); var s = vec2f(0.0); var jx = 1.0; var jz = 1.0; var jxz = 0.0;
  for (var i = 0; i < 12; i++) { let w = W[i]; let k = length(w.xy); let u = w.xy / k; let t = dot(w.xy, x) + w.w; let c = cos(t); let q = sin(t); d += vec3f(-u.x * q, c, -u.y * q) * w.z; s -= w.xy * w.z * q; jx -= w.z * k * u.x * u.x * c; jz -= w.z * k * u.y * u.y * c; jxz -= w.z * k * u.x * u.y * c; }
  let j = jx * jz - jxz * jxz; textureStore(oDisp, id.xy, vec4f(d, j)); textureStore(oInfo, id.xy, vec4f(s / max(j, 0.3), smoothstep(0.55, 0.1, j), 0.0));
}
