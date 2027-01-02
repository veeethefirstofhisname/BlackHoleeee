// Stand-in shapes: enough to sail, fight and film the whole game before the detailed models arrive. Material numbers match materials/plain.wgsl.
import { MeshBuilder } from '../core/mesh.js';
import { shipNodes } from './ship-nodes.js';
import { quat, v3, m4, TAU, DEG, smoothstep } from '../core/math.js';
import { deckHeight, railHeight, DECK, postX, stemX } from '../world/ship-spec.js';
import { BOTTLE } from '../world/bottle.js';

/** One ship: hull, decks, masts, yards, sails, guns, wheel. Nodes: 'hull', 'mast:<name>', 'yard:<name>', 'gun:<id>', 'wheel', 'rudder', 'boom'. */
export function simpleShip(spec) {
  const b = new MeshBuilder(), N = shipNodes(spec), L = spec.lines, hull = 0, band = spec.paint.band === 'ochre' ? 2 : 11;
  b.part({ node: hull, mat: 1 });
  for (const s of [1, -1]) { // skin in three strips: below the band, the band, above it
    const strip = (y0, y1, ny, mat) => { const P = []; for (let i = 0; i <= 64; i++) { const r = [], u = i / 64; for (let j = 0; j <= ny; j++) { const Y0 = typeof y0 === 'function' ? y0 : () => y0, Y1 = typeof y1 === 'function' ? y1 : () => y1, xg = -16.6 + 33.4 * u, y = Y0(xg) + (Y1(xg) - Y0(xg)) * (j / ny), x = Math.max(postX(y) + 0.02, Math.min(stemX(y) - 0.02, xg * spec.lines.kx)); r.push([x, y, s * L.half(x, y)]); } P.push(r); } b.part({ mat }).grid(P, { flip: s > 0 }); };
    strip(-3.7, (x) => DECK.main(x) + 0.2, 20, 1); strip((x) => DECK.main(x) + 0.2, (x) => DECK.main(x) + 1.15, 4, band); strip((x) => DECK.main(x) + 1.15, railHeight, 5, 1);
    const inner = []; for (let i = 0; i <= 64; i++) { const x = -16.2 + 32.2 * (i / 64); inner.push([[x, deckHeight(x) - 0.05, s * (L.half(x, deckHeight(x)) - 0.28)], [x, railHeight(x), s * (L.half(x, railHeight(x)) - 0.28)]]); } b.part({ mat: band }).grid(inner, { flip: s < 0 });
    const rail = []; for (let i = 0; i <= 64; i++) { const x = -16.4 + 33 * (i / 64); rail.push([x, railHeight(x) + 0.04, s * (L.half(x, railHeight(x)) - 0.14)]); } b.part({ mat: 1 }).sweep(rail, 1, { section: [[-0.05, -0.2], [0.05, -0.2], [0.05, 0.2], [-0.05, 0.2]] });
  }
  const deck = (x0, x1, h) => { const P = []; for (let i = 0; i <= 24; i++) { const x = x0 + (x1 - x0) * (i / 24), w = Math.max(0.05, L.half(x, h(x)) - 0.2), r = []; for (let j = 0; j <= 8; j++) { const z = -w + 2 * w * (j / 8); r.push([x, h(x) + DECK.camber(z), z]); } P.push(r); } b.part({ mat: 3 }).grid(P, { flip: true }); };
  deck(-16.3, DECK.quarterFrom, DECK.quarter); deck(DECK.quarterFrom - 0.3, DECK.foreFrom + 0.3, DECK.main); deck(DECK.foreFrom, 16.2, DECK.fore);
  for (const [x, top] of [[DECK.quarterFrom, DECK.quarter], [DECK.foreFrom, DECK.fore]]) b.part({ mat: band }).at([x, (DECK.main(x) + top(x)) / 2, 0], null, (q) => q.box([0.12, top(x) - DECK.main(x), 2 * L.half(x, 2.5) - 0.5]));
  { const h = L.half(-16.5, 2.4); b.part({ mat: 2 }).at([-16.9, 3.2, 0], quat.axis([0, 0, 1], 12 * DEG), (q) => q.box([0.3, 3.9, h * 2])); }
  const f = spec.fittings, yq = 0;
  b.part({ node: N.byName.wheel, mat: 0 }).with([0, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1], (q) => { q.torus(0.56, 0.035, 32, 8); }); for (let i = 0; i < 10; i++) { const a = (i / 10) * TAU; b.cylinder([0, 0, 0], [0, Math.sin(a) * 0.72, Math.cos(a) * 0.72], 0.022, 0.016, 6); }
  b.part({ node: hull, mat: 6 }).at([f.binnacle.p[0], DECK.quarter(f.binnacle.p[0]), 0], null, (q) => q.lathe([[0.2, 0], [0.2, 0.05], [0.08, 0.12], [0.07, 0.8], [0.15, 0.9], [0.15, 1.1], [0, 1.16]], 16));
  for (const p of f.pumps) b.part({ node: hull, mat: 0 }).at([p.p[0], DECK.main(p.p[0]) + 0.5, p.p[2]], null, (q) => q.box([0.4, 1, 0.4]));
  for (const [h, m] of [[f.mainHatch, 0], [f.foreHatch, 0]]) b.part({ node: hull, mat: m }).at([(h.x[0] + h.x[1]) / 2, DECK.main(0) + 0.12, 0], null, (q) => q.box([h.x[1] - h.x[0], 0.24, h.z * 2]));
  for (const m of spec.masts) { const y = (h) => h - m.deck, t = (h) => h - (m.lowerHead - 0.5);
    b.part({ node: N.byName['mast:' + m.name], mat: 4 }).cylinder([0, -0.5, 0], [0, y(m.lowerHead), 0], m.d[0] / 2, m.d[0] * 0.4, 14).part({ mat: 1 }).at([0, y(m.top), 0], null, (q) => q.box([2.2, 0.1, 2.8]));
    b.part({ node: N.byName['topmast:' + m.name], mat: 4 }).cylinder([0, t(m.topHeel), 0], [0, t(m.topHead), 0], m.d[1] / 2, m.d[1] * 0.36, 10).cylinder([0.15, t(m.tgHeel), 0], [0.15, t(m.truck), 0], m.d[2] / 2, 0.05, 8);
  }
  for (const yd of spec.yards) {
    const h = yd.length / 2; b.part({ node: N.byName['yard:' + yd.name], mat: 4 }).sweep([-1, -0.5, 0, 0.5, 1].map((t) => [0, 0, t * h]), (t) => yd.d * 0.5 * (1 - 0.55 * Math.pow(Math.abs(t * 2 - 1), 2)), { sides: 8 });
    if (yd.sail && yd.sail.set > 0.05) { const s = yd.sail, P = []; for (let i = 0; i <= 12; i++) { const r = []; for (let j = 0; j <= 12; j++) { const u = j / 12, v = i / 12, w = (s.head + (s.foot - s.head) * v) / 2, belly = 1.25 * Math.sin(Math.PI * u) * Math.sin(Math.PI * Math.min(1, v * 0.85 + 0.1)); r.push([0.1 + belly * s.set, -0.25 - v * s.depth * s.set + 0.5 * Math.sin(Math.PI * u) * v, (u * 2 - 1) * w]); } P.push(r); } b.part({ mat: 5 }).grid(P); }
  }
  for (const s of spec.sheets) { const q = s.throat ?? s.peak, P = []; for (let i = 0; i <= 10; i++) { const v = i / 10, a = v3.lerp(s.tack, q, v), c = s.throat ? v3.lerp(s.clew, s.peak, v) : v3.lerp(s.clew, s.peak, v), r = []; for (let j = 0; j <= 10; j++) { const u = j / 10, p = v3.lerp(a, c, u); p[2] += 0.7 * Math.sin(Math.PI * u) * Math.sin(Math.PI * Math.min(1, v + 0.15)); r.push(p); } P.push(r); } b.part({ node: hull, mat: 5 }).grid(P); }
  { const B = spec.bowsprit; b.part({ node: hull, mat: 4 }).cylinder(B.heel, B.cap, B.d / 2, B.d * 0.35, 12).cylinder(v3.lerp(B.heel, B.cap, 0.7), B.boomEnd, 0.16, 0.08, 8); const sp = spec.sheets[2]; b.cylinder(sp.tack, v3.lerp(sp.tack, sp.clew, 1.05), 0.14, 0.09, 8).cylinder(sp.throat, v3.lerp(sp.throat, sp.peak, 1.04), 0.11, 0.07, 8); }
  for (const g of spec.guns) { // barrel along +X of the node, which points outboard
    const n = N.byName['gun:' + g.id]; b.part({ node: n, mat: 7 }).sweep([[-0.75, 0.72, 0], [-0.7, 0.72, 0], [0.5, 0.74, 0], [1.25, 0.76, 0], [1.3, 0.76, 0]], (t) => (t < 0.2 ? 0.16 : 0.155 - 0.05 * t), { sides: 14 }); b.part({ mat: 0 }).at([-0.1, 0.38, 0], null, (q) => q.box([1.25, 0.34, 0.5])); for (const [x, z] of [[-0.55, 0.32], [-0.55, -0.32], [0.4, 0.32], [0.4, -0.32]]) b.cylinder([x, 0.15, z - 0.05], [x, 0.15, z + 0.05], 0.15, 0.15, 12);
  }
  return { ...b.build(), nodes: N };
}

/** Desk, chart, cradle, candles, cork and wax. Nodes: 0 desk, 1 bottle (cork and wax move with it), 2.. candles. */
export function simpleDesk(world) {
  const b = new MeshBuilder(); b.xf = m4.rt([0, 0, 0], quat.id(), 0.75); b.part({ node: 0, mat: 0 }).at([0, -12, -60], null, (q) => q.box([900, 24, 620], 2)); b.part({ mat: 10 }).quad([-170, 0.15, 150], [90, 0.15, 165], [150, 0.15, -70], [-120, 0.15, -95]);
  b.at([0, 0, 0], quat.axis([0, 1, 0], BOTTLE.restYaw), (q) => { for (const x of [-66, 62]) { const o = []; for (let i = 0; i <= 16; i++) { const a = Math.PI + Math.PI * (i / 16) * 0.72 + 0.14 * Math.PI; o.push([-Math.cos(a) * -61, 72 + Math.sin(a) * 61]); } const pts = [[56, 0], [56, 42], ...o.filter((p) => p[1] < 42).sort((p, r) => r[0] - p[0]), [-56, 42], [-56, 0]].reverse(); q.part({ mat: 0 }).with([0, 0, 1, 0, 0, 1, 0, 0, -1, 0, 0, 0, x, 0, 0, 1], (e) => e.extrude(pts.reverse(), 11, 0.8)); } for (const z of [-34, 34]) q.at([0, 14, z], null, (e) => e.box([128, 9, 8], 0.8)); });
  b.part({ node: 1, mat: 13 }).with([0, -1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1], (q) => { q.lathe([[0, 159], [9.9, 159], [9.9, 177], [11.5, 178], [12, 190], [11, 192], [0, 192]].map(([r, y]) => [r, y]), 24); });
  b.xf = null; world.candles.forEach((c, i) => { b.part({ node: 2 + i, mat: 8 }).lathe([[c.wax * 0.98, -c.p[1] * 0.45], [c.wax, -6], [c.wax * 0.96, -2.6], [c.wax * 0.8, -1.8], [c.wax * 0.4, -3.2], [0, -3.4]], 28); b.part({ mat: 7 }).cylinder([0, -3.6, 0], [0.3, 0.6, 0], 0.5, 0.35, 6); b.part({ mat: 6 }).lathe([[c.wax * 2.6, -c.p[1]], [c.wax * 2.6, -c.p[1] + 1.4], [c.wax * 1.1, -c.p[1] + 4], [c.wax * 0.5, -c.p[1] * 0.8], [c.wax * 0.5, -c.p[1] * 0.55], [c.wax * 1.3, -c.p[1] * 0.47], [c.wax * 1.3, -c.p[1] * 0.42]], 28); });
  return b.build();
}

/** Capsule hands with a wrist and a cuff. Hand space: palm faces -Y, fingers along +X, thumb towards +Z for the right hand. One node per hand. */
export function simpleHand(side) {
  const b = new MeshBuilder(), s = side; b.xf = m4.rt([0, 0, 0], quat.id(), 0.75); b.part({ node: 0, mat: 9 }).at([38, 0, 0], null, (q) => q.sphere(1, 20, [34, 12, 23])); [[62, -17 * s, 36], [68, -5.5 * s, 41], [66, 6 * s, 38], [60, 17 * s, 30]].forEach(([x, z, l]) => b.sweep([[x, 0, z], [x + l * 0.42, -5, z], [x + l * 0.72, -15, z * 1.02], [x + l * 0.86, -28, z * 1.04], [x + l * 0.84, -38, z * 1.05]], (t) => 5.6 - 1.2 * t, { sides: 12 }).at([x + l * 0.84, -38, z * 1.05], null, (q) => q.sphere(4.5, 10)));
  b.sweep([[22, -4, -20 * s], [38, -12, -34 * s], [54, -20, -40 * s], [66, -24, -40 * s]], (t) => 7.4 - 1.8 * t, { sides: 12 }).at([66, -24, -40 * s], null, (q) => q.sphere(5.7, 10)); b.sweep([[-30, 2, 0], [0, 1, 0], [16, 0, 0]], (t) => 15 + 3 * t, { sides: 18 }); b.part({ mat: 12 }).sweep([[-160, 6, 0], [-60, 4, 0], [-18, 2, 0]], (t) => 27 - 5 * t, { sides: 20 }); return b.build();
}
export { smoothstep };
