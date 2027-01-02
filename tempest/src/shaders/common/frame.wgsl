// Everything one frame shares. Bound as group 0 in every pass. Written by src/render/frame.js, which reads these structs for its offsets.
// Units: 1 = one metre on deck = 2.667 mm on the desk (1 : 375). World: Y up, desk top at y = 0. See DESIGN.md for the frames.
const MAX_LIGHTS = 20;
const MAX_FLAMES = 6;
const MAX_SHADOWS = 10;

const LIGHT_FLAME = 0u;      // candle outside the bottle, a glowing upright capsule
const LIGHT_LANTERN = 1u;    // lamp on a ship
const LIGHT_FLASH = 2u;      // gun flash, explosion, fire on board
const LIGHT_WINDOW = 3u;     // moonlight through the stern windows: direction in axis, wide source
const LIGHT_SKY = 4u;        // lightning in the bottle's own clouds

struct Light {
  pos: vec3f, kind: u32,
  color: vec3f, radius: f32,       // intensity in lux x units^2 (so illuminance = color / distance^2); radius of the source
  axis: vec3f, halfLen: f32,       // capsule axis and half length; for a window the direction the light travels
  shadowE: i32, shadowI: i32,      // shadow views for things outside / inside the bottle, -1 for none
  range: f32, inside: u32,         // fades to nothing at range; inside = 1 when the light is in the bottle
};
struct Flame { pos: vec3f, height: f32, tilt: vec3f, radius: f32, color: vec3f, power: f32 };   // pos = foot of the flame (wick), tilt = sideways bend at the tip
struct Shadow { mat: mat4x4f, rect: vec4f, pos: vec3f, lightSize: f32, texel: f32, near: f32, far: f32, kind: u32 };   // rect = atlas offset.xy, scale.zw
struct ShipInfo {
  toWorld: mat4x4f, fromWorld: mat4x4f, prevToWorld: mat4x4f,
  hull: vec4f,                     // hull table: x of its left edge, x extent, y of its bottom edge, y extent (ship metres)
  deck: vec4f,                     // deck water table: x0, width, z0, width
  state: vec4f,                    // wetness 0..1, fire 0..1, flooding 0..1, layer in tHull
};
struct Frame {
  viewProj: mat4x4f, viewProjClean: mat4x4f, prevViewProjClean: mat4x4f, invViewProj: mat4x4f,   // clean = without the anti-aliasing jitter
  view: mat4x4f, invView: mat4x4f,
  camPos: vec3f, time: f32,
  prevCamPos: vec3f, dt: f32,
  res: vec4f,                      // render size: w, h, 1/w, 1/h
  outRes: vec4f,                   // canvas size
  jitter: vec4f,                   // this frame's and last frame's jitter, in NDC
  near: f32, tanY: f32, aspect: f32, index: u32,
  bottle: mat4x4f, invBottle: mat4x4f, prevBottle: mat4x4f,     // bottle space: X along the axis towards the neck
  sea: mat4x4f, invSea: mat4x4f, prevSea: mat4x4f,               // sea space: origin at the bottle's centre, level with gravity, X along the bottle
  seaLevel: f32, storm: f32, seaSize: f32, camIn: f32,           // mean water height in sea space; 0..1.5; width of the sea textures; 1 when the camera is inside
  wind: vec4f,                     // direction xz in sea space, speed m/s, gust 0..1
  exposure: f32, lightCount: u32, flameCount: u32, flags: u32,
  ambientE: vec4f, ambientI: vec4f,                              // fallback ambient light outside / inside, lux
  lightning: vec4f,                // position in sea space, brightness
  lights: array<Light, MAX_LIGHTS>,
  flames: array<Flame, MAX_FLAMES>,
  shadows: array<Shadow, MAX_SHADOWS>,
  ships: array<ShipInfo, 2>,
};
@group(0) @binding(0) var<uniform> F: Frame;
@group(0) @binding(1) var sAniso: sampler;                 // repeat, trilinear, anisotropic: materials
@group(0) @binding(2) var sLinear: sampler;                // clamp, trilinear
@group(0) @binding(3) var sPoint: sampler;                 // clamp, nearest
@group(0) @binding(4) var sCompare: sampler_comparison;
@group(0) @binding(5) var tBlue: texture_2d<f32>;          // 128 x 128 blue noise, four independent channels
@group(0) @binding(6) var tBottle: texture_2d<f32>;        // signed distance to the outer and inner glass, over (axis, radius)
@group(0) @binding(7) var tSea: texture_2d<f32>;           // sea displacement xyz (metres), w = folding (small or negative = breaking)
@group(0) @binding(8) var tSeaInfo: texture_2d<f32>;       // slope x, slope z, foam 0..1, aeration 0..1
@group(0) @binding(9) var tShadow: texture_depth_2d;       // shadow atlas, reversed depth
@group(0) @binding(10) var tHull: texture_2d_array<f32>;   // half-breadth of each hull over (x, y), outside planking
@group(0) @binding(11) var tDeck: texture_2d_array<f32>;   // water on deck per ship over (x, z): depth in metres, flow x, flow z, foam

fn blue4(px: vec2f) -> vec4f { return fract(textureLoad(tBlue, vec2u(px) % 128u, 0) + f32(F.index % 64u) * vec4f(0.61803399, 0.75487767, 0.56984029, 0.81917251)); }
fn blueStill(px: vec2f) -> vec4f { return textureLoad(tBlue, vec2u(px) % 128u, 0); }

// ---- depth and position --------------------------------------------------------------------------------------
fn linearDepth(d: f32) -> f32 { return F.near / max(d, 1e-9); }                         // distance along the view axis
fn uvToNdc(uv: vec2f) -> vec2f { return vec2f(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0); }
fn ndcToUv(n: vec2f) -> vec2f { return vec2f(n.x * 0.5 + 0.5, 0.5 - n.y * 0.5); }
/// Direction through a pixel, scaled so that it advances one unit along the view axis.
fn viewRay(uv: vec2f) -> vec3f { let n = uvToNdc(uv) + F.jitter.xy; return F.invView[0].xyz * (n.x * F.tanY * F.aspect) + F.invView[1].xyz * (n.y * F.tanY) - F.invView[2].xyz; }
fn worldAt(uv: vec2f, d: f32) -> vec3f { return F.camPos + viewRay(uv) * linearDepth(d); }
/// World position to screen uv and reversed depth (z).
fn project(p: vec3f) -> vec3f { let c = F.viewProj * vec4f(p, 1.0); return vec3f(ndcToUv(c.xy / c.w), c.z / c.w); }
fn projectPrev(p: vec3f) -> vec2f { let c = F.prevViewProjClean * vec4f(p, 1.0); return ndcToUv(c.xy / c.w); }
fn toSea(p: vec3f) -> vec3f { return (F.invSea * vec4f(p, 1.0)).xyz; }
fn toBottle(p: vec3f) -> vec3f { return (F.invBottle * vec4f(p, 1.0)).xyz; }

@vertex fn vsFull(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f { return vec4f(f32((i << 1u) & 2u) * 2.0 - 1.0, f32(i & 2u) * 2.0 - 1.0, 0.0, 1.0); }
