// The ships' hulls as the water and the glass see them. Needs frame.wgsl.
fn toShip(i: u32, p: vec3f) -> vec3f { return (F.ships[i].fromWorld * vec4f(p, 1.0)).xyz; }
/// Half-breadth of ship i's hull at (x, y) in ship space, 0 beyond it.
fn hullHalf(i: u32, x: f32, y: f32) -> f32 { let h = F.ships[i].hull; let uv = vec2f((x - h.x) / h.y, (y - h.z) / h.w); if (any(uv < vec2f(0.0)) || any(uv > vec2f(1.0))) { return 0.0; } return textureSampleLevel(tHull, sLinear, uv, i, 0.0).r; }
/// How far p (ship space) is outside the hull sideways; negative inside. Good near the side, approximate at the ends.
fn hullSide(i: u32, p: vec3f) -> f32 { return abs(p.z) - hullHalf(i, p.x, p.y); }
/// Height of the top of the hull at x (kept in step with ship-spec.js): bulwark rail.
fn railTop(x: f32) -> f32 { let sheer = select(0.0036, 0.0030, x > 0.0) * x * x; return select(select(2.85, 4.05, x >= 9.0), 4.35, x <= -7.0) + sheer; }
/// Is a point of the sea surface inside a hull, so that no sea may be drawn there?
fn seaInHull(world: vec3f) -> bool { for (var i = 0u; i < 2u; i++) { let p = toShip(i, world); if (p.y < railTop(p.x) && p.y > -3.8 && abs(p.z) < hullHalf(i, p.x, p.y) - 0.12) { return true; } } return false; }
