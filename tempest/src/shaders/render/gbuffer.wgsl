// Geometry for ordinary meshes. The material file named by the mesh's family is appended; it must define
//   fn material(i: SurfIn) -> Surface
#include "common/frame.wgsl"
#include "common/math.wgsl"
#include "common/surface.wgsl"
struct Node { c0: vec4f, c1: vec4f, c2: vec4f, p0: vec4f, p1: vec4f, p2: vec4f };   // rows of the 3x4 model-to-world matrix, this frame and last
struct Draw { nodeBase: u32, flags: u32, ship: i32, seed: f32, tint: vec4f };
@group(1) @binding(0) var<storage, read> nodes: array<Node>;
@group(1) @binding(1) var<storage, read> draws: array<Draw>;
struct VIn {
  @location(0) pos: vec3f, @location(1) nrm: vec2f, @location(2) tan: vec2f, @location(3) uv: vec2f, @location(4) ids: vec4u,
#if SKIN
  @location(5) bones: vec4u, @location(6) weights: vec4f,
#endif
};
struct VOut {
  @builtin(position) clip: vec4f, @location(0) world: vec3f, @location(1) local: vec3f, @location(2) n: vec3f, @location(3) t: vec3f, @location(4) uv: vec2f,
  @location(5) cur: vec3f, @location(6) prev: vec3f, @location(7) @interpolate(flat) ids: vec4u, @location(8) @interpolate(flat) draw: u32, @location(9) ao: f32, @location(10) nl: vec3f,
};
/// What a material gets to work with.
struct SurfIn {
  world: vec3f, local: vec3f,          // position in the world, and in the part's own space (does not move with the part)
  n: vec3f, t: vec3f, b: vec3f,        // world-space normal, tangent (along u) and bitangent
  nl: vec3f,                           // normal in the part's own space
  uv: vec2f,                           // metres
  mat: u32, node: u32, seed: f32, ao: f32, ship: i32, tint: vec4f,
  v: vec3f, dist: f32, px: vec2f,      // direction to the camera, distance, pixel
  dx: f32,                             // size of a pixel on the surface, metres: fade detail finer than this
};
fn mulN(r0: vec4f, r1: vec4f, r2: vec4f, p: vec4f) -> vec3f { return vec3f(dot(r0, p), dot(r1, p), dot(r2, p)); }
struct Posed { world: vec3f, prev: vec3f, n: vec3f, t: vec3f };
fn pose(v: VIn, d: Draw) -> Posed {
  let p = vec4f(v.pos, 1.0); let n = vec4f(octDecode(v.nrm), 0.0); let t = vec4f(octDecode(v.tan), 0.0); var o: Posed;
#if SKIN
  for (var k = 0; k < 4; k++) { let w = v.weights[k]; if (w <= 0.0) { continue; } let m = nodes[d.nodeBase + v.bones[k]]; o.world += w * mulN(m.c0, m.c1, m.c2, p); o.prev += w * mulN(m.p0, m.p1, m.p2, p); o.n += w * mulN(m.c0, m.c1, m.c2, n); o.t += w * mulN(m.c0, m.c1, m.c2, t); }
#else
  let m = nodes[d.nodeBase + v.ids.x]; o.world = mulN(m.c0, m.c1, m.c2, p); o.prev = mulN(m.p0, m.p1, m.p2, p); o.n = mulN(m.c0, m.c1, m.c2, n); o.t = mulN(m.c0, m.c1, m.c2, t);
#endif
  return o;
}
@vertex fn vs(v: VIn, @builtin(instance_index) ii: u32) -> VOut {
  let di = ii & 0xffffu; let d = draws[di]; let q = pose(v, d); var o: VOut;
  o.clip = F.viewProj * vec4f(q.world, 1.0); o.world = q.world; o.local = v.pos; o.n = q.n; o.t = q.t; o.uv = v.uv; o.ids = v.ids; o.draw = di; o.ao = f32(v.ids.z) / 255.0; o.nl = octDecode(v.nrm);
  let c = F.viewProjClean * vec4f(q.world, 1.0); let p = F.prevViewProjClean * vec4f(q.prev, 1.0); o.cur = c.xyw; o.prev = p.xyw; return o;
}
/// Shadow casters: the view is packed into the instance number.
@vertex fn vsShadow(v: VIn, @builtin(instance_index) ii: u32) -> @builtin(position) vec4f { let d = draws[ii & 0xffffu]; return F.shadows[ii >> 16u].mat * vec4f(pose(v, d).world, 1.0); }

fn surfIn(i: VOut, front: bool) -> SurfIn {
  var s: SurfIn; let d = draws[i.draw]; s.world = i.world; s.local = i.local; s.n = normalize(i.n) * select(-1.0, 1.0, front); s.t = normalize(i.t - s.n * dot(i.t, s.n)); s.b = cross(s.n, s.t); s.nl = normalize(i.nl);
  s.uv = i.uv; s.node = i.ids.x; s.mat = i.ids.y; s.seed = f32(i.ids.w) / 255.0; s.ao = i.ao; s.ship = d.ship; s.tint = d.tint;
  let e = F.camPos - i.world; s.dist = length(e); s.v = e / s.dist; s.px = i.clip.xy; s.dx = s.dist * F.tanY * 2.0 * F.res.w; return s;
}
@fragment fn fs(i: VOut, @builtin(front_facing) front: bool) -> GOut { return packSurface(material(surfIn(i, front)), i.cur, i.prev); }
#if CUTOUT
/// For families with holes: fn cutout(i: SurfIn) -> bool says where to leave the surface out, also in shadows.
@fragment fn fsCut(i: VOut, @builtin(front_facing) front: bool) -> GOut { let s = surfIn(i, front); if (cutout(s)) { discard; } return packSurface(material(s), i.cur, i.prev); }
struct VSh { @builtin(position) clip: vec4f, @location(0) world: vec3f, @location(1) local: vec3f, @location(2) uv: vec2f, @location(3) @interpolate(flat) ids: vec4u, @location(4) @interpolate(flat) draw: u32, @location(5) n: vec3f };
@vertex fn vsShadowCut(v: VIn, @builtin(instance_index) ii: u32) -> VSh { let d = draws[ii & 0xffffu]; let q = pose(v, d); return VSh(F.shadows[ii >> 16u].mat * vec4f(q.world, 1.0), q.world, v.pos, v.uv, v.ids, ii & 0xffffu, octDecode(v.nrm)); }
@fragment fn fsShadowCut(i: VSh) { var s: SurfIn; s.world = i.world; s.local = i.local; s.uv = i.uv; s.node = i.ids.x; s.mat = i.ids.y; s.seed = f32(i.ids.w) / 255.0; s.ship = draws[i.draw].ship; s.nl = i.n; s.dx = 0.02; if (cutout(s)) { discard; } }
#endif
