// Everything about the two ships that more than one system needs: hull lines, deck heights, masts, yards, sails, guns, fittings.
// Ship space: X forward, Y up, Z to starboard, metres, origin amidships on the centre line at the design waterline.
import { clamp, lerp, curve, smoothstep } from '../core/math.js';

// ---- hull lines ------------------------------------------------------------------------------------------------
// Half-breadths to the outside of the planking (m), by station X and height Y, for a ship-sloop of about 33 m on the gun deck.
const YS = [-3.5, -3.1, -2.6, -2.0, -1.3, -0.6, 0, 0.7, 1.5, 2.3, 3.1, 4.0, 5.0];
const ST = [
  [-16.6, .16, .16, .17, .20, .28, .45, .95, 2.05, 2.90, 3.05, 2.98, 2.86, 2.76],
  [-15.6, .17, .18, .22, .33, .55, 1.05, 1.95, 2.85, 3.25, 3.25, 3.14, 3.00, 2.90],
  [-14.0, .18, .22, .35, .65, 1.20, 2.10, 2.95, 3.45, 3.60, 3.50, 3.35, 3.20, 3.10],
  [-11.5, .18, .32, .70, 1.35, 2.25, 3.15, 3.70, 3.95, 3.96, 3.80, 3.62, 3.47, 3.38],
  [-8.0, .18, .65, 1.50, 2.50, 3.40, 3.98, 4.22, 4.30, 4.22, 4.02, 3.84, 3.70, 3.62],
  [-4.0, .18, 1.15, 2.35, 3.30, 3.98, 4.34, 4.46, 4.48, 4.37, 4.15, 3.95, 3.82, 3.76],
  [0.0, .18, 1.35, 2.55, 3.45, 4.08, 4.40, 4.50, 4.52, 4.40, 4.18, 3.98, 3.85, 3.80],
  [4.0, .18, 1.30, 2.48, 3.38, 4.02, 4.36, 4.47, 4.50, 4.40, 4.19, 4.00, 3.88, 3.83],
  [7.5, .18, 1.05, 2.10, 3.00, 3.68, 4.08, 4.24, 4.32, 4.28, 4.12, 3.97, 3.87, 3.83],
  [10.5, .18, .65, 1.40, 2.18, 2.88, 3.38, 3.65, 3.85, 3.93, 3.87, 3.80, 3.76, 3.75],
  [12.8, .18, .35, .78, 1.32, 1.88, 2.38, 2.72, 3.05, 3.30, 3.40, 3.45, 3.50, 3.55],
  [14.4, .17, .22, .40, .70, 1.08, 1.48, 1.80, 2.18, 2.55, 2.80, 2.98, 3.12, 3.22],
  [15.6, .16, .16, .20, .32, .52, .78, 1.02, 1.36, 1.75, 2.08, 2.35, 2.56, 2.70],
  [16.6, .14, .14, .14, .14, .16, .22, .34, .56, .88, 1.22, 1.52, 1.76, 1.92],
];
/** Natural cubic spline through (x[i], y[i]). */
function spline(x, y) {
  const n = x.length, m = new Array(n).fill(0), c = [], d = [];
  for (let i = 1; i < n - 1; i++) { const h0 = x[i] - x[i - 1], h1 = x[i + 1] - x[i], r = 6 * ((y[i + 1] - y[i]) / h1 - (y[i] - y[i - 1]) / h0), b = 2 * (h0 + h1) - (i > 1 ? h0 * c[i - 1] : 0); c[i] = h1 / b; d[i] = (r - (i > 1 ? h0 * d[i - 1] : 0)) / b; }
  for (let i = n - 2; i > 0; i--) m[i] = d[i] - c[i] * (i < n - 2 ? m[i + 1] : 0);
  return (v) => { v = clamp(v, x[0], x[n - 1]); let i = 0; while (i < n - 2 && v > x[i + 1]) i++; const h = x[i + 1] - x[i], a = (x[i + 1] - v) / h, b = 1 - a; return a * y[i] + b * y[i + 1] + ((a * a * a - a) * m[i] + (b * b * b - b) * m[i + 1]) * h * h / 6; };
}
const rows = ST.map((s) => spline(YS, s.slice(1))), X = ST.map((s) => s[0]);
/** Forward edge of the stem and after edge of the sternpost at height y. */
export const stemX = curve([[-3.9, 11.6], [-3.5, 13.3], [-2.9, 14.7], [-2.0, 15.7], [-1.0, 16.25], [0, 16.6], [1.5, 17.0], [3.1, 17.3], [5, 17.5]]);
export const postX = curve([[-3.9, -16.0], [0, -16.6], [1.2, -16.75], [5, -16.9]]);
/** The stations are stretched near the ends so that they always close on the raked stem and sternpost. */
const warp = (Xs, y) => Xs + (stemX(y) - 16.6) * smoothstep(9, 16.6, Xs) + (postX(y) + 16.6) * smoothstep(-11, -16.6, Xs);
function unwarp(x, y) { let s = x; for (let i = 0; i < 6; i++) s += x - warp(s, y); return s; }

class Lines {
  /** k = overall scale of length, breadth; fullness shifts the sections a little so two ships differ. */
  constructor({ length = 1, breadth = 1, keel = -3.7 } = {}) { this.kx = length; this.kz = breadth; this.keel = keel; this.cache = new Map(); }
  /** Half-breadth of the hull (outside of planking) at station x and height y. 0 beyond the ends. */
  half(x, y) {
    x /= this.kx; if (y < this.keel) return 0; const y1 = clamp(y, YS[0], YS[YS.length - 1]), s = unwarp(x, y1); if (s > 16.62 || s < -16.62) return 0;
    const key = Math.round(y1 * 1000); let f = this.cache.get(key); if (!f) { f = spline(X, rows.map((r) => Math.max(0.05, r(y1)))); if (this.cache.size < 4000) this.cache.set(key, f); }
    return Math.max(0, f(clamp(s, -16.6, 16.6))) * this.kz;
  }
  /** Outward unit normal of the starboard side at (x, y). Mirror z for port. */
  normal(x, y, e = 0.05) { const dx = (this.half(x + e, y) - this.half(x - e, y)) / (2 * e), dy = (this.half(x, y + e) - this.half(x, y - e)) / (2 * e), l = Math.hypot(dx, dy, 1); return [-dx / l, -dy / l, 1 / l]; }
  /** Table of half-breadths for shaders and physics: Float32Array nx*ny over x in [x0, x0+w], y in [y0, y0+h]. */
  table(nx = 256, ny = 128, x0 = -20, w = 40, y0 = -4, h = 9) { const t = new Float32Array(nx * ny); for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) t[j * nx + i] = this.half(x0 + ((i + 0.5) / nx) * w, y0 + ((j + 0.5) / ny) * h); return { data: t, nx, ny, x0, w, y0, h }; }
}

// ---- decks -----------------------------------------------------------------------------------------------------
/** Sheer: how much higher the decks and rails run towards the ends. */
const sheer = (x) => (x > 0 ? 0.0030 * x * x : 0.0036 * x * x);
const CAMBER = 0.14;                                    // deck is this much higher on the centre line than at 4.4 m out
export const DECK = {
  main: (x) => 1.35 + sheer(x), quarter: (x) => 3.20 + sheer(x), fore: (x) => 3.15 + sheer(x),
  quarterFrom: -7.0, foreFrom: 9.0,                     // quarterdeck runs aft of here, forecastle forward of here; the waist between is open
  camber: (z) => -CAMBER * (z / 4.4) * (z / 4.4),
  waistRail: (x) => 2.85 + sheer(x), quarterRail: (x) => 4.35 + sheer(x), foreRail: (x) => 4.05 + sheer(x),   // tops of the bulwarks
  thickness: 0.28,                                      // bulwark, inside to outside
};

// ---- one ship --------------------------------------------------------------------------------------------------
function makeSpec(o) {
  const lines = new Lines(o.lines), gunX = [7.4, 4.75, 2.1, -0.55, -3.2, -5.85].map((x) => x * o.lines.length);
  const k = o.rig; // rig scale
  // Heights are above the waterline. rake in degrees, positive leaning aft. Yard y is the hoisted position; `low` is where it rests when lowered.
  const mast = (name, x, rake, deck, top, lowerHead, topHead, truck, d) => ({ name, x, rake, deck, top: top * k, lowerHead: lowerHead * k, topHeel: (top + 0.1) * k, topHead: topHead * k, tgHeel: (topHead - 1.7) * k, truck: truck * k, d: [d, d * 0.62, d * 0.36], hp: 100 });
  const masts = [
    mast('fore', 11.9, 0.5, DECK.fore(11.9), 13.3, 15.9, 24.3, 31.6, 0.50),
    mast('main', -1.9, 2.0, DECK.main(-1.9), 14.8, 17.7, 27.2, 35.2, 0.56),
    mast('mizzen', -11.6, 3.5, DECK.quarter(-11.6), 12.4, 14.8, 21.6, 27.4, 0.40),
  ];
  const yard = (name, mastName, y, low, length, d, sail) => ({ name, mast: mastName, y: y * k, low: low * k, length: length * k, d, sail });
  // Square sails: head and foot widths and depth in metres; `set` is the state the ship starts in (1 set, 0 furled, between = clewed up or reefed).
  const yards = [
    yard('foreCourse', 'fore', 12.2, 12.2, 16.4, 0.36, { head: 14.6, foot: 15.6, depth: 7.6, set: 1, area: 112 }),
    yard('foreTop', 'fore', 21.6, 15.6, 12.0, 0.25, { head: 10.4, foot: 15.2, depth: 9.0, set: 1, area: 112 }),
    yard('foreTg', 'fore', 27.6, 24.4, 8.1, 0.16, { head: 7.0, foot: 10.8, depth: 5.0, set: 0, area: 44 }),
    yard('mainCourse', 'main', 13.6, 13.6, 18.6, 0.40, { head: 16.6, foot: 17.6, depth: 9.2, set: o.id ? 0.9 : 0.14, area: 152 }),
    yard('mainTop', 'main', 24.2, 17.4, 13.4, 0.28, { head: 11.8, foot: 17.2, depth: 10.2, set: 1, area: 140 }),
    yard('mainTg', 'main', 30.8, 27.4, 9.0, 0.18, { head: 7.8, foot: 12.0, depth: 5.6, set: 0, area: 55 }),
    yard('crossjack', 'mizzen', 11.6, 11.6, 12.2, 0.25, null),
    yard('mizzenTop', 'mizzen', 19.2, 14.4, 9.0, 0.19, { head: 7.6, foot: 11.4, depth: 7.2, set: 1, area: 68 }),
  ];
  // Fore-and-aft sails by corners, ship space at rest: tack, head (peak), clew, and throat for the four-sided spanker.
  const sheets = [
    { name: 'jib', type: 'tri', tack: [24.6, 6.6 * k, 0], peak: [13.4, 22.4 * k, 0], clew: [13.9, 7.4 * k, 0], set: 1, area: 62, stay: 'foreTopmastStay' },
    { name: 'foreStaysail', type: 'tri', tack: [20.6, 5.3 * k, 0], peak: [12.9, 15.8 * k, 0], clew: [12.9, 5.6 * k, 0], set: 1, area: 36, stay: 'foreStay' },
    { name: 'spanker', type: 'gaff', tack: [-12.1, 5.6 * k, 0], throat: [-12.4, 11.6 * k, 0], peak: [-19.4, 15.2 * k, 0], clew: [-21.9, 6.1 * k, 0], set: 1, area: 74, gaff: 8.0, boom: 11.4 },
  ];
  const guns = []; for (const side of [1, -1]) gunX.forEach((x, i) => guns.push({ id: guns.length, side, index: i, x, z: side * (lines.half(x, 2.1) - 0.30), deck: DECK.main(x), sill: DECK.main(x) + 0.46, portW: 0.74, portH: 0.72 }));
  return {
    id: o.id, name: o.name, nation: o.nation, lines, decks: DECK, masts, yards, sheets, guns, rig: k,
    paint: o.paint, sailColor: o.sailColor, sailWear: o.sailWear,
    length: 33.2 * o.lines.length, beam: 9.04 * o.lines.breadth, draught: 3.7, mass: o.mass,                 // tonnes
    bowsprit: { heel: [12.6, 3.4, 0], cap: [22.3, 7.0 * k, 0], boomEnd: [28.6, 9.4 * k, 0], d: 0.52 },
    // Things on deck, as [x, y above that deck, z]. Modelling puts them here; play and collision use the same numbers.
    fittings: {
      wheel: { p: [-9.4, 0, 0], deck: 'quarter', radius: 0.72, axisHeight: 1.08, faces: 'aft' }, binnacle: { p: [-8.35, 0, 0], deck: 'quarter' },
      pumps: [{ p: [-3.35, 0, 0.78], deck: 'main' }, { p: [-3.35, 0, -0.78], deck: 'main' }], capstan: { p: [-5.3, 0, 0], deck: 'main', radius: 0.62 },
      mainHatch: { x: [0.6, 3.4], z: 1.05, deck: 'main' }, foreHatch: { x: [5.9, 7.5], z: 0.85, deck: 'main' }, afterHatch: { x: [-6.6, -6.0], z: 0.5, deck: 'main' },
      bell: { p: [9.05, 1.0, 0], deck: 'fore' }, stove: { p: [10.4, 0, 0], deck: 'fore' }, skylight: { p: [-13.6, 0, 0], deck: 'quarter' },
      ladders: [{ from: [-5.7, 0, 2.55], to: [-7.0, 0, 2.55], decks: ['main', 'quarter'] }, { from: [-5.7, 0, -2.55], to: [-7.0, 0, -2.55], decks: ['main', 'quarter'] }, { from: [7.7, 0, 2.5], to: [9.0, 0, 2.5], decks: ['main', 'fore'] }, { from: [7.7, 0, -2.5], to: [9.0, 0, -2.5], decks: ['main', 'fore'] }],
      lanterns: [{ p: [-18.3, 6.5, 0], big: true }], stern: { transomX: -17.6, galleryY: [2.5, 4.4] },
      channels: [{ mast: 'fore', x: [8.6, 11.9], shrouds: 6 }, { mast: 'main', x: [-6.0, -2.0], shrouds: 7 }, { mast: 'mizzen', x: [-14.6, -11.8], shrouds: 4 }],
    },
  };
}

export const SHIPS = [
  makeSpec({ id: 0, name: 'HALCYON', nation: 'british', lines: { length: 1, breadth: 1 }, rig: 1, mass: 560,
    paint: { side: 'black', band: 'ochre', inner: 'ochre', ports: 'black', boot: 'copper' }, sailColor: [0.74, 0.66, 0.52], sailWear: 0.35 }),
  makeSpec({ id: 1, name: 'VENGEUR', nation: 'french', lines: { length: 1.03, breadth: 1.01 }, rig: 1.02, mass: 600,
    paint: { side: 'black', band: 'oxblood', inner: 'oxblood', ports: 'red', boot: 'copper' }, sailColor: [0.50, 0.41, 0.30], sailWear: 0.85 }),
];

/** Name of the deck underfoot at ship-space x. */
export const deckAt = (x) => (x <= DECK.quarterFrom ? 'quarter' : x >= DECK.foreFrom ? 'fore' : 'main');
/** Height of the walkable deck surface at ship-space (x, z). */
export const deckHeight = (x, z = 0) => DECK[deckAt(x)](x) + DECK.camber(z);
/** Top of the bulwark at x. */
export const railHeight = (x) => (x <= DECK.quarterFrom ? DECK.quarterRail(x) : x >= DECK.foreFrom ? DECK.foreRail(x) : DECK.waistRail(x));
