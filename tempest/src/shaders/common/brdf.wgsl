// Microfacet shading. Needs math.wgsl. `a` is alpha = roughness squared.
fn dGGX(nh: f32, a: f32) -> f32 { let a2 = a * a; let d = (nh * a2 - nh) * nh + 1.0; return a2 / (PI * d * d + 1e-9); }
fn vSmith(nv: f32, nl: f32, a: f32) -> f32 { let a2 = a * a; return 0.5 / (nl * sqrt((nv - a2 * nv) * nv + a2) + nv * sqrt((nl - a2 * nl) * nl + a2) + 1e-6); }
fn fSchlick(f0: vec3f, vh: f32) -> vec3f { let k = pow(1.0 - vh, 5.0); return f0 + (vec3f(1.0) - f0) * k; }
fn fSchlick1(f0: f32, vh: f32) -> f32 { return f0 + (1.0 - f0) * pow(1.0 - vh, 5.0); }
/// Exact Fresnel reflectance of a dielectric. eta = n_transmitted / n_incident. Returns 1 on total internal reflection.
fn fresnelDielectric(cosI0: f32, eta: f32) -> f32 {
  let c = clamp(abs(cosI0), 0.0, 1.0); let g2 = eta * eta - 1.0 + c * c; if (g2 <= 0.0) { return 1.0; }
  let g = sqrt(g2); let a = (g - c) / (g + c); let b = (c * (g + c) - 1.0) / (c * (g - c) + 1.0); return 0.5 * a * a * (1.0 + b * b);
}
/// Lambert with the extra retro-reflection of rough surfaces (Burley).
fn diffuseBurley(nv: f32, nl: f32, lh: f32, rough: f32) -> f32 { let f90 = 0.5 + 2.0 * lh * lh * rough; return (1.0 + (f90 - 1.0) * pow(1.0 - nl, 5.0)) * (1.0 + (f90 - 1.0) * pow(1.0 - nv, 5.0)) / PI; }
/// Cloth sheen (Estevez & Kulla "Charlie" lobe with Ashikhmin visibility).
fn sheen(nh: f32, nv: f32, nl: f32, rough: f32) -> f32 { let inv = 1.0 / max(rough, 0.07); let s = sqrt(max(1.0 - nh * nh, 0.0)); return (2.0 + inv) * pow(s, inv) / TAU / (4.0 * (nl + nv - nl * nv) + 1e-4); }
/// Analytic fit of the split-sum environment BRDF (Karis). Returns scale and bias for f0.
fn envBRDF(rough: f32, nv: f32) -> vec2f { let c0 = vec4f(-1.0, -0.0275, -0.572, 0.022); let c1 = vec4f(1.0, 0.0425, 1.04, -0.04); let r = rough * c0 + c1; let a = min(r.x * r.x, exp2(-9.28 * nv)) * r.x + r.y; return vec2f(-1.04, 1.04) * a + r.zw; }
/// Nearest point to the reflected ray on a capsule (segment a..b with radius r), as seen from p: the representative point for its highlight.
fn capsulePoint(p: vec3f, refl: vec3f, a: vec3f, b: vec3f, r: f32) -> vec3f {
  let L0 = a - p; let L1 = b - p; let Ld = L1 - L0; let rl = dot(refl, Ld);
  let t = sat((dot(refl, L0) * rl - dot(L0, Ld)) / max(dot(Ld, Ld) - rl * rl, 1e-5)); let c = L0 + Ld * t;
  let toRay = refl * dot(c, refl) - c; return c + toRay * sat(r / max(length(toRay), 1e-5));
}
