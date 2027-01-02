// The moving parts of a ship, by name, and how a ship's state moves them. Modelling hangs geometry on these nodes; play only sets states.
//
// hull                         root, ship space
// wheel, rudder, capstan, bell pump:0 pump:1 (crank turns about Z), lantern:0, flag
// gun:<id>                     carriage: +X points out through the port, origin on the deck under the trunnions. lid:<id> port lid, hinged at the top of the port
// barrel:<id>                  child of gun, origin at the trunnions, +X along the bore
// mast:<name>                  lower mast from the deck up (pivot of a falling mast). topmast:<name> child, pivot at the lower masthead
// yard:<name>                  child of mast or topmast, origin where the yard crosses, Z along the yard. gaff, boom: origin at the jaws, -X aft along the spar
import { Nodes } from '../core/mesh.js';
import { quat, v3, DEG, lerp, clamp } from '../core/math.js';
import { DECK } from '../world/ship-spec.js';

export const GUN = { back: 1.15, trunnionY: 0.72, recoil: 1.35 };     // trunnions stand this far inside the port when run out; height above deck; full recoil (m)

export function shipNodes(spec) {
  const N = new Nodes(), f = spec.fittings, dk = (o) => DECK[o.deck](o.p[0]); N.add('hull');
  N.add('wheel', 'hull', [f.wheel.p[0], dk(f.wheel) + f.wheel.axisHeight, 0]); N.add('rudder', 'hull', [-16.75 * spec.lines.kx, 0, 0]); N.add('capstan', 'hull', [f.capstan.p[0], dk(f.capstan), 0]); N.add('bell', 'hull', [f.bell.p[0], dk(f.bell) + f.bell.p[1], 0]);
  f.pumps.forEach((p, i) => N.add('pump:' + i, 'hull', [p.p[0], dk(p) + 0.98, p.p[2]])); f.lanterns.forEach((l, i) => N.add('lantern:' + i, 'hull', l.p));
  for (const g of spec.guns) { const q = quat.axis([0, 1, 0], g.side > 0 ? -Math.PI / 2 : Math.PI / 2); N.add('gun:' + g.id, 'hull', [g.x, g.deck, g.z - g.side * GUN.back], q); N.add('barrel:' + g.id, 'gun:' + g.id, [0, GUN.trunnionY, 0]); N.add('lid:' + g.id, 'hull', [g.x, g.sill + g.portH, g.z + g.side * 0.16], q); }
  for (const m of spec.masts) { const r = quat.axis([0, 0, 1], m.rake * DEG); N.add('mast:' + m.name, 'hull', [m.x, m.deck, 0], r); N.add('topmast:' + m.name, 'mast:' + m.name, [0.34, m.lowerHead - 0.5 - m.deck, 0]); }
  for (const y of spec.yards) { const m = spec.masts.find((q) => q.name === y.mast), top = y.y > m.lowerHead + 0.5, base = top ? m.lowerHead - 0.5 : m.deck; N.add('yard:' + y.name, (top ? 'topmast:' : 'mast:') + y.mast, [top ? 0.22 : 0.52, y.y - base, 0]); }
  const sp = spec.sheets.find((s) => s.type === 'gaff'), mz = spec.masts[2], loc = (p) => quat.irot(quat.axis([0, 0, 1], mz.rake * DEG), v3.sub(p, [mz.x, mz.deck, 0])), aim = (a, b) => { const d = v3.sub(b, a); return quat.axis([0, 0, 1], Math.atan2(-d[1], -d[0]) + Math.PI * 0 - mz.rake * DEG); };
  N.add('gaff', 'mast:mizzen', loc(sp.throat), aim(sp.throat, sp.peak)); N.add('boom', 'mast:mizzen', loc(sp.tack), aim(sp.tack, sp.clew)); N.add('flag', 'gaff', [-(sp.gaff ?? 8) - 0.1, 0.1, 0]); return N;
}

/** Fresh state of one ship: everything play may change and the pictures may read. */
export function shipState(spec, i) {
  const s = { spec, id: i, p: [0, 0, 0], q: quat.id(), v: [0, 0, 0], w: [0, 0, 0],   // sea frame: position of ship space's origin, orientation (bow along +X), velocity (m/s), angular velocity (rad/s)
    helm: 0, wheelAngle: 0, rudder: 0, capstan: 0, bell: 0,                         // helm wanted -1..1; wheel (rad); rudder (rad, + turns the ship to starboard)
    wet: 1, fire: 0, flooded: 0, water: [0, 0, 0, 0], sunk: 0, alive: true,          // water = m3 in four compartments, bow to stern; flooded 0..1 = share of what sinks her
    holes: [],                                                                       // {p (ship space), n, r, seed, t, under, plug 0..1}
    pumps: [{ angle: 0, rate: 0 }, { angle: 0, rate: 0 }],                           // crank angle (rad), flow 0..1
    guns: spec.guns.map((g) => ({ ...g, stage: 'loaded', runout: 1, recoil: 0, trav: 0, elev: 0, lid: 1, fired: -99, heat: 0 })),  // runout 1 = muzzle out; recoil metres; trav, elev rad
    masts: Object.fromEntries(spec.masts.map((m) => [m.name, { hp: 100, top: { state: 'up', fall: 0, dir: 0 }, low: { state: 'up', fall: 0, dir: 0 }, stump: 0 }])),   // state up / falling / down / gone; fall = angle from upright (rad); dir = compass of the fall in ship space (rad, 0 forward, + to port)
    yards: Object.fromEntries(spec.yards.map((y) => [y.name, { brace: 0, hoist: 1, set: y.sail?.set ?? 0, fill: 1, luff: 0, torn: spec.sailWear > 0.6 ? 0.25 : 0, holes: [] }])),   // brace rad (+ = starboard end aft); hoist 0..1; set 0..1; fill -1..1 how the wind bellies the sail; luff 0..1 shaking; holes {u, v, r}
    sheets: Object.fromEntries(spec.sheets.map((y) => [y.name, { angle: 0, set: y.set, fill: 1, luff: 0, torn: spec.sailWear > 0.6 ? 0.3 : 0, holes: [] }])),          // angle of boom or clew from the centre line, + to port
  }; s.nodes = shipNodes(spec); return s;
}

/** Turn states into node positions. Runs every frame before drawing, and whenever play needs a part's true place. */
export function poseShip(s) {
  const N = s.nodes, n = (k) => N.get(k), X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1];
  n('wheel').q = quat.axis(X, s.wheelAngle); n('rudder').q = quat.axis(Y, s.rudder); n('capstan').q = quat.axis(Y, s.capstan); n('bell').q = quat.axis(Z, s.bell); s.pumps.forEach((p, i) => { n('pump:' + i).q = quat.axis(Z, p.angle); });
  for (const g of s.guns) { const c = n('gun:' + g.id), out = (1 - g.runout) * GUN.recoil + g.recoil; c.q = quat.mul(c.rest.q, quat.axis(Y, g.trav)); c.p = [c.rest.p[0], c.rest.p[1], c.rest.p[2] - g.side * out]; n('barrel:' + g.id).q = quat.axis(Z, g.elev); n('lid:' + g.id).q = quat.mul(n('lid:' + g.id).rest.q, quat.axis(Z, g.lid * 1.75 - 0.08)); }
  for (const m of s.spec.masts) { const t = s.masts[m.name], lean = (part, rest) => quat.mul(quat.axis([-Math.sin(part.dir), 0, -Math.cos(part.dir)], part.fall), rest); n('mast:' + m.name).q = lean(t.low, n('mast:' + m.name).rest.q); n('topmast:' + m.name).q = lean(t.top, n('topmast:' + m.name).rest.q); n('mast:' + m.name).hidden = t.low.state === 'gone'; n('topmast:' + m.name).hidden = t.top.state === 'gone'; }
  for (const y of s.spec.yards) { const t = s.yards[y.name], k = n('yard:' + y.name); k.q = quat.axis(Y, t.brace); k.p = [k.rest.p[0], k.rest.p[1] - (1 - t.hoist) * (y.y - y.low), 0]; }
  const sp = s.sheets.spanker.angle; n('gaff').q = quat.mul(quat.axis(Y, sp * 0.8), n('gaff').rest.q); n('boom').q = quat.mul(quat.axis(Y, sp), n('boom').rest.q);
}
export { lerp, clamp };
