// Last step: exposure, film curve, output. First version; the camera pipeline (anti-aliasing, focus, bloom, grain) replaces it.
#include "common/frame.wgsl"
#include "common/math.wgsl"
@group(1) @binding(0) var tHdr: texture_2d<f32>;
fn curve(x: vec3f) -> vec3f { let a = x * (x + 0.0245786) - 0.000090537; let b = x * (0.983729 * x + 0.4329510) + 0.238081; return a / b; }   // Hill's ACES fit
fn film(c: vec3f) -> vec3f {
  let i = mat3x3f(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * c;
  return sat3(mat3x3f(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * curve(i));
}
@fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
  let c = textureSampleLevel(tHdr, sLinear, pos.xy * F.outRes.zw, 0.0).rgb * F.exposure; let o = film(c);
  let s = select(1.055 * pow(o, vec3f(1.0 / 2.4)) - 0.055, o * 12.92, o <= vec3f(0.0031308)); return vec4f(s + (blueStill(pos.xy).rgb - 0.5) / 255.0, 1.0);
}
