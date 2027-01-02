// What a material hands to the renderer, and how it is packed into the geometry buffers. Needs frame.wgsl, math.wgsl.
const MAT_DEFAULT = 0u;    // wood, metal, stone, paper, leather, rope
const MAT_CLOTH = 1u;      // thin canvas: light comes through. sub = how much (0..1)
const MAT_SKIN = 2u;       // sub = how thin the flesh is here (0 palm, 1 edge of a finger)
const MAT_WAX = 3u;        // sub = glow of the flame inside the wax (0..1, squared, times 400 cd/m2)
const MAT_EMISSIVE = 4u;   // albedo = colour, spec = brightness: luminance 2^(16 spec) - 1 cd/m2
struct Surface { albedo: vec3f, rough: f32, normal: vec3f, metal: f32, ao: f32, model: u32, sub: f32, wet: f32, spec: f32 };
fn surface0(n: vec3f) -> Surface { return Surface(vec3f(0.5), 0.6, n, 0.0, 1.0, MAT_DEFAULT, 0.0, 0.0, 0.5); }    // spec 0.5 = ordinary 4 % reflectance; wet adds a smooth water film

struct GOut { @location(0) a: vec4f, @location(1) b: vec4f, @location(2) c: vec4f, @location(3) m: vec2f };
/// cur, prev = clip-space x, y, w without jitter, this frame and last.
fn packSurface(s: Surface, cur: vec3f, prev: vec3f) -> GOut {
  let o = octEncode(normalize(s.normal)); let m = (cur.xy / cur.z - prev.xy / prev.z) * vec2f(0.5, -0.5);
  return GOut(vec4f(sqrt(sat3(s.albedo)), sat(s.ao)), vec4f(o, clamp(s.rough, 0.02, 1.0), sat(s.metal)), vec4f(f32(s.model) / 255.0, sat(s.sub), sat(s.wet), sat(s.spec)), m);
}
struct GSample { s: Surface, depth: f32, motion: vec2f };
fn unpackSurface(a: vec4f, b: vec4f, c: vec4f) -> Surface { return Surface(a.rgb * a.rgb, b.z, octDecode(b.xy), b.w, a.a, u32(c.r * 255.0 + 0.5), c.g, c.b, c.a); }
