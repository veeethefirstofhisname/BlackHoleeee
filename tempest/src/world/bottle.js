// The bottle: its glass profile, signed-distance table, and where its water settles at any tilt.
// Bottle space: X along the axis towards the neck, origin in the middle of the body.
// One scale for everything: 1 unit = 1 m on deck = 2.667 mm on the desk (1 : 375). Model desk things in millimetres and multiply by MM.
import { clamp, lerp, curve } from '../core/math.js';

export const MM = 0.375;                   // units per millimetre of the outside world

export const BOTTLE = {
  x0: -98, width: 240, rMax: 60,           // extent of the distance table (same numbers in shaders/common/bottle.wgsl)
  nx: 640, nr: 160,
  rOut: 45, rIn: 43.05, base: -84, neckEnd: 132.75, corkInner: 118.5,
  rest: [0, 54, 0], restYaw: -0.34,        // lying on its cradle; neck turned a little towards the viewer
  restLevel: -10.5,                         // water surface below the axis when lying level
};

// Outlines as [x, r], from the centre of the base round to the mouth. Concave "punt" pushed up into the base, like hand-blown bottles.
const outerBase = [[-70.5, 0], [-70.95, 4.5], [-72.375, 10.5], [-75, 17.25], [-78.375, 24], [-81.75, 30], [-83.55, 33.75], [-84, 36.375], [-83.7, 39], [-82.5, 41.55], [-80.25, 43.5], [-77.25, 44.625], [-73.5, 45]];
const innerBase = [[-65.25, 0], [-65.7, 4.5], [-67.125, 10.5], [-69.75, 17.25], [-73.125, 23.25], [-76.5, 28.5], [-78.45, 31.875], [-78.975, 34.5], [-78.6, 37.2], [-77.25, 39.75], [-75, 41.7], [-72, 42.825], [-68.25, 43.05]];
const outerSide = curve([[-73.5, 45], [-30, 45.188], [15, 45.075], [50.25, 44.925], [59.25, 44.1], [66.75, 42.15], [74.25, 37.95], [80.25, 32.1], [85.125, 25.2], [89.25, 18.9], [93, 14.55], [97.5, 12], [104.25, 10.875], [114.75, 10.35], [124.5, 10.35]]);
const innerSide = curve([[-68.25, 43.05], [-30, 43.312], [15, 43.125], [48.75, 42.825], [57.75, 41.775], [65.25, 39.45], [72.75, 34.95], [78.75, 28.95], [83.625, 22.05], [87.75, 15.75], [91.5, 11.55], [96, 9.075], [102.75, 7.95], [114.75, 7.5], [134.25, 7.5]]);
const outerLip = [[124.5, 10.35], [124.95, 11.55], [125.85, 12.675], [127.2, 13.275], [129, 13.425], [130.8, 13.125], [132.15, 12.15], [132.75, 10.8], [132.75, 8.625]];

function outline(base, side, x0, x1, tail) { const p = base.map((q) => q.slice()); for (let x = x0 + 1.5; x < x1; x += 1.5) p.push([x, side(x)]); return p.concat(tail); }
export const OUTER = outline(outerBase, outerSide, -73.5, 124.5, outerLip.concat([[132.75, 0]]));
export const INNER = outline(innerBase, innerSide, -68.25, 135.75, [[135.75, 7.5], [135.75, 0]]);

/** Signed distance from (x, r) to a closed outline whose last edge runs along the axis. Negative inside. */
function outlineDistance(P, x, r) {
  let d = Infinity, inside = false; const n = P.length;
  for (let i = 0; i < n; i++) {
    const a = P[i], b = P[(i + 1) % n], ex = b[0] - a[0], ey = b[1] - a[1], wx = x - a[0], wy = r - a[1];
    if (i < n - 1) { const t = clamp((wx * ex + wy * ey) / (ex * ex + ey * ey || 1)), dx = wx - ex * t, dy = wy - ey * t; d = Math.min(d, dx * dx + dy * dy); } // the axis itself is not a surface
    if ((a[1] > r) !== (b[1] > r) && x < (ex * (r - a[1])) / (ey || 1e-12) + a[0]) inside = !inside;
  }
  return inside ? -Math.sqrt(d) : Math.sqrt(d);
}

/** Distance table as Float32Array of [outer, inner] pairs, nx by nr. Computed once. */
let table = null;
export function distanceTable() {
  if (table) return table; const { x0, width, rMax, nx, nr } = BOTTLE; table = new Float32Array(nx * nr * 2);
  for (let j = 0; j < nr; j++) for (let i = 0; i < nx; i++) { const x = x0 + ((i + 0.5) / nx) * width, r = Math.max(1e-3, ((j + 0.5) / nr) * rMax), k = (j * nx + i) * 2; table[k] = outlineDistance(OUTER, x, r); table[k + 1] = outlineDistance(INNER, x, r); }
  return table;
}
/** Distance to the inner (which=1) or outer (0) glass at a point in bottle space, bilinear like the shader's. */
export function bottleDistance(p, which = 1) {
  const t = distanceTable(), { x0, width, rMax, nx, nr } = BOTTLE, u = clamp(((p[0] - x0) / width) * nx - 0.5, 0, nx - 1.001), v = clamp((Math.hypot(p[1], p[2]) / rMax) * nr - 0.5, 0, nr - 1.001), i = u | 0, j = v | 0, f = u - i, g = v - j, k = (j * nx + i) * 2 + which;
  return lerp(lerp(t[k], t[k + 2], f), lerp(t[k + nx * 2], t[k + nx * 2 + 2], f), g);
}
export function bottleGradient(p, which = 1, e = 0.45) {
  const g = [0, 1, 2].map((i) => { const a = p.slice(), b = p.slice(); a[i] += e; b[i] -= e; return bottleDistance(a, which) - bottleDistance(b, which); }), l = Math.hypot(...g) || 1; return g.map((v) => v / l);
}

// ---- where the water settles -----------------------------------------------------------------------------------
// For a tilt angle a (0 = lying level, +90 deg = neck straight up, 180 = the other way round), the height of a level surface that holds
// the bottle's fixed amount of water. Heights are relative to the bottle's centre, measured straight up in the world.
const TILTS = 72; let levels = null, volume = 0;
function settle() {
  const pts = []; // equal-volume-weighted sample points inside the inner glass
  for (let x = -78; x < BOTTLE.corkInner; x += 1.5) for (let r = 0.75; r < 43.5; r += 1.5) if (outlineDistance(INNER, x, r) < 0) for (let k = 0; k < 24; k++) pts.push([x, r * Math.cos(((k + 0.5) / 24) * Math.PI), r]); // y position, weight r (mirror half)
  volume = 0; for (const p of pts) if (p[1] < BOTTLE.restLevel) volume += p[2];
  levels = new Float32Array(TILTS + 1);
  for (let i = 0; i <= TILTS; i++) {
    const a = (i / TILTS) * 2 * Math.PI, s = Math.sin(a), c = Math.cos(a), bins = new Float64Array(400); let sum = 0, h = 0;
    for (const p of pts) bins[clamp(Math.floor((p[0] * s + p[1] * c) * 1.5) + 200, 0, 399)] += p[2];
    while (h < 399 && sum + bins[h] < volume) sum += bins[h++]; levels[i] = (h - 200 + (volume - sum) / (bins[h] || 1)) / 1.5;
  }
}
/** Mean water height (relative to the bottle's centre) when the axis is pitched by `tilt` radians. */
export function waterLevel(tilt) { if (!levels) settle(); let u = (tilt / (2 * Math.PI)) % 1; if (u < 0) u += 1; u *= TILTS; const i = Math.floor(u) % TILTS, f = u - Math.floor(u); return lerp(levels[i], levels[i + 1], f); }
export const waterVolume = () => { if (!levels) settle(); return volume; };
