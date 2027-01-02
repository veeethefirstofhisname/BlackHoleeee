// Stand-in material: flat colours chosen by the vertex's material number, so shapes can be judged before their real surfaces exist.
fn material(i: SurfIn) -> Surface {
  var s = surface0(i.n); s.ao = i.ao; let w = noise3(i.local * vec3f(1.5, 9.0, 9.0));
  switch (i.mat) {
    case 0u: { s.albedo = vec3f(0.10, 0.055, 0.028) * (0.7 + 0.6 * w); s.rough = 0.45; }                          // dark oak
    case 1u: { s.albedo = vec3f(0.018, 0.018, 0.020); s.rough = 0.4; s.wet = 0.5; }                               // black paint
    case 2u: { s.albedo = vec3f(0.48, 0.28, 0.06); s.rough = 0.45; s.wet = 0.4; }                                 // ochre paint
    case 3u: { s.albedo = vec3f(0.26, 0.17, 0.09) * (0.75 + 0.5 * w); s.rough = 0.4; s.wet = 0.6; }               // deck planks
    case 4u: { s.albedo = vec3f(0.22, 0.15, 0.08); s.rough = 0.5; }                                               // spars
    case 5u: { s.albedo = i.tint.rgb; s.rough = 0.85; s.model = MAT_CLOTH; s.sub = 0.7; }                         // canvas
    case 6u: { s.albedo = vec3f(0.55, 0.38, 0.13); s.metal = 1.0; s.rough = 0.3; }                                // brass
    case 7u: { s.albedo = vec3f(0.04); s.metal = 0.6; s.rough = 0.5; }                                            // iron
    case 8u: { s.albedo = vec3f(0.86, 0.72, 0.46); s.rough = 0.45; s.model = MAT_WAX; s.sub = exp(-max(-i.local.y, 0.0) * 0.07) * 0.8; }   // beeswax, local y = 0 at the top
    case 9u: { s.albedo = vec3f(0.62, 0.40, 0.28); s.rough = 0.45; s.model = MAT_SKIN; s.sub = 0.4; }             // skin
    case 10u: { s.albedo = vec3f(0.56, 0.48, 0.34); s.rough = 0.8; }                                              // paper
    case 11u: { s.albedo = vec3f(0.30, 0.035, 0.02); s.rough = 0.45; s.wet = 0.3; }                               // oxblood, red wax
    case 12u: { s.albedo = vec3f(0.02, 0.025, 0.05); s.rough = 0.95; }                                            // navy wool
    case 13u: { s.albedo = vec3f(0.28, 0.19, 0.11); s.rough = 0.8; }                                              // cork
    default: { s.albedo = vec3f(0.4); }
  }
  return s;
}
