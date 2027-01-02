// The one live world. Plain data that every system reads; only its owner writes each part (see DESIGN.md, "World").
import { quat, v3, m4, rng, fbm1, clamp, lerp } from '../core/math.js';
import { BOTTLE, MM, waterLevel } from './bottle.js';
import { SHIPS } from './ship-spec.js';
import { shipState } from '../models/ship-nodes.js';

const CANDELA = (1000 * MM) ** 2;             // 1 cd in lux x units^2: distances in units are 375 times those in real metres
export const LIGHT = { FLAME: 0, LANTERN: 1, FLASH: 2, WINDOW: 3, SKY: 4 };

export class World {
  constructor({ seed = 1 } = {}) {
    this.seed = seed; this.rand = rng(seed); this.time = 0; this.frame = 0; this.handlers = {};
    this.view = 'hold';                       // 'hold' or 'deck': where the player is heading
    this.camInside = false;                   // is the camera inside the glass right now
    // Bottle: p, q = pose. yaw, pitch, roll make q (see quat.ypr). v, a = velocity and acceleration of its centre; w = angular velocity (world). held = 0 on its cradle .. 1 in the hands.
    this.bottle = { p: BOTTLE.rest.slice(), q: quat.ypr(BOTTLE.restYaw, 0, 0), yaw: BOTTLE.restYaw, pitch: 0, roll: 0, v: [0, 0, 0], a: [0, 0, 0], w: [0, 0, 0], held: 0 };
    // Sea frame: centred on the bottle, level with gravity, X along the bottle. impulses: [{x, z, r, push, foam, spray}] consumed by the sea each frame.
    this.sea = { p: BOTTLE.rest.slice(), q: quat.ypr(BOTTLE.restYaw, 0, 0), level: BOTTLE.restLevel, size: 192, storm: 0.7, wind: { angle: 0.5, speed: 20, gust: 0.3 }, impulses: [], height: () => 0, normal: () => [0, 1, 0], velocity: () => [0, 0, 0] };
    this.ships = SHIPS.map((spec, i) => Object.assign(shipState(spec, i), { p: [i ? 30 : -30, 0, i ? -12 : 9], q: quat.ypr(i ? 2.9 : -0.25, 0, 0) }));   // 0 = the player's, 1 = the enemy
    this.balls = [];                          // round shot in flight: {p, v (sea frame), r, from (ship), alive}
    // The player on deck. p = feet in ship space (y = height above the deck), yaw 0 = looking forward, + to port. station = null or 'gun:3', 'wheel', 'pump:0', 'rope:<name>' ...; act = what the hands do, t = progress 0..1
    this.player = { ship: 0, p: [-10.7, 0, 0.3], v: [0, 0, 0], yaw: 0, pitch: 0.02, eye: 1.66, station: null, act: null, t: 0 };
    this.camera = { p: [0, 0, 0], t: 0, inside: false };   // where the picture is taken from (world space); t = 0 at the desk, 1 on deck
    this.candles = [
      { p: [-103, 62, 75], wax: 6.4, height: 16.5, cd: 13, key: false, seed: 3 },
      { p: [-115.5, 59, -40], wax: 5.5, height: 14.5, cd: 11, key: false, seed: 5 },
      { p: [116, 98, -32], wax: 5.9, height: 17, cd: 15, key: true, seed: 9 },
    ].map((c) => ({ ...c, power: 1, tilt: [0, 0, 0] }));
    this.window = { dir: v3.norm([0.55, -0.42, 0.72]), color: [0.16, 0.26, 0.42] };
    this.flashes = [];                        // short-lived lights inside the bottle: {p (sea frame), color, cd, radius, life, age}
    this.lightning = { p: [0, 34, 0], power: 0 };
    this.ambientE = [0.9, 0.8, 0.75]; this.ambientI = [13, 15.5, 17];          // lux
    this.draught = [0, 0, 0];                 // air movement at the desk, bends flames
  }
  on(type, fn) { (this.handlers[type] ??= []).push(fn); return this; }
  /** Announce something that happened. Listed in DESIGN.md, "Events". */
  emit(type, data = {}) { for (const f of this.handlers[type] ?? []) f(data, this); for (const f of this.handlers['*'] ?? []) f(data, this, type); }
  /** Sea-frame point to world and back. */
  seaToWorld(p) { return v3.add(this.sea.p, quat.rot(this.sea.q, p)); }
  worldToSea(p) { return quat.irot(this.sea.q, v3.sub(p, this.sea.p)); }
  shipToSea(i, p) { const s = this.ships[i]; return v3.add(s.p, quat.rot(s.q, p)); }
  shipToWorld(i, p) { return this.seaToWorld(this.shipToSea(i, p)); }

  /** Things that simply follow from the rest: sea frame, water level, flicker. Runs once per step, before the systems. */
  step(dt) {
    this.time += dt; this.frame++; const b = this.bottle, t = this.time;
    b.q = quat.ypr(b.yaw, b.pitch, b.roll); this.sea.p = b.p.slice(); this.sea.q = quat.ypr(b.yaw, 0, 0); this.sea.level = waterLevel(b.pitch);
    for (const c of this.candles) { // slow breathing, faster shiver, rare dips
      const a = fbm1(t * 1.3, 3, c.seed), f = fbm1(t * 9, 3, c.seed + 40), dip = Math.max(0, fbm1(t * 0.35, 2, c.seed + 80) - 0.45); c.power = clamp(1 + 0.05 * a + 0.05 * f - 0.5 * dip, 0.5, 1.15);
      const w = [0.9 * fbm1(t * 1.7, 3, c.seed + 11), 0, 0.9 * fbm1(t * 1.5, 3, c.seed + 23)]; c.tilt = v3.damp(c.tilt, [w[0] * 1.8 + this.draught[0], 0, w[2] * 1.8 + this.draught[2]], 9, dt);
    }
    this.flashes = this.flashes.filter((f) => (f.age += dt) < f.life);
  }

  flames() { return this.candles.map((c) => ({ pos: c.p, height: c.height * (0.9 + 0.1 * c.power), tilt: c.tilt, radius: c.height * 0.17, color: [1, 0.62, 0.27], power: c.power })); }
  lights() {
    const L = this.candles.map((c) => ({ kind: LIGHT.FLAME, pos: v3.add(c.p, [c.tilt[0] * 0.5, c.height * 0.5, c.tilt[2] * 0.5]), color: [1, 0.545, 0.205].map((x) => x * c.cd * 1.55 * CANDELA * c.power), radius: c.height * 0.16, axis: v3.norm([c.tilt[0], c.height, c.tilt[2]]), halfLen: c.height * 0.3, shadowSize: c.height * 0.55, castE: true, castI: true, key: c.key, range: 3000 }));
    L.push({ kind: LIGHT.WINDOW, pos: v3.mad(this.bottle.p, this.window.dir, -700), axis: this.window.dir, color: this.window.color, radius: 120 });
    for (const s of this.ships) for (const l of s.spec.fittings.lanterns) { const k = s.lantern ?? 1; if (k > 0) L.push({ kind: LIGHT.LANTERN, pos: this.shipToWorld(s.id, v3.add(l.p, [0, -0.1, 0])), color: [1, 0.55, 0.2].map((c) => c * 900 * k), radius: 0.16, range: 45, inside: true }); }
    for (const f of this.flashes) { const k = Math.pow(1 - f.age / f.life, f.fall ?? 2); L.push({ kind: LIGHT.FLASH, pos: this.seaToWorld(f.p), color: f.color.map((c) => c * f.lux * k), radius: f.radius ?? 1, range: f.range ?? 120, inside: true }); }
    if (this.lightning.power > 0.01) L.push({ kind: LIGHT.SKY, pos: this.seaToWorld(this.lightning.p), color: [0.75, 0.86, 1].map((c) => c * this.lightning.power * 60000), radius: 12, range: 400, inside: true });
    return L;
  }
}
export { lerp, m4 };
