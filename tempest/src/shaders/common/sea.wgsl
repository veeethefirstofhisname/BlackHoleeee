// Reading the sea's surface. Needs frame.wgsl. xz are sea-space coordinates; the textures cover F.seaSize metres around the bottle's centre.
fn seaUV(xz: vec2f) -> vec2f { return xz / F.seaSize + 0.5; }
fn seaDisp(xz: vec2f) -> vec4f { return textureSampleLevel(tSea, sLinear, seaUV(xz), 0.0); }
fn seaInfo(xz: vec2f) -> vec4f { return textureSampleLevel(tSeaInfo, sLinear, seaUV(xz), 0.0); }
/// Height of the surface above a point (sea space), undoing the sideways part of the waves. Includes the mean level.
fn seaHeight(xz: vec2f) -> f32 { var q = xz; for (var i = 0; i < 3; i++) { q = xz - seaDisp(q).xz; } return F.seaLevel + seaDisp(q).y; }
