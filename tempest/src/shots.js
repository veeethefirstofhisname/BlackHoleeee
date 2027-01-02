// Camera set-ups that repeat the locked reference pictures (docs/refs), for side-by-side comparison. Used by tools/shot.mjs and ?shot=name.
// Each: ref = reference file, set(world, rig) = puts the world in the right state and points the camera.
import { HERO } from './world/camera.js';
import { quat, v3 } from './core/math.js';

const fixed = (eye, target, mm, o = {}) => (rig) => { rig.still = true; rig.override = () => ({ eye, target, up: [0, 1, 0], mm, ...o }); };
/** Camera fixed to ship i: eye and target in ship space. level = how much of the roll is taken out. */
const onShip = (i, eye, target, mm, o = {}) => (rig) => { rig.still = true; rig.override = (w) => { const q = quat.mul(w.sea.q, w.ships[i].q); return { eye: w.shipToWorld(i, eye), target: w.shipToWorld(i, target), up: v3.norm(v3.lerp(quat.rot(q, [0, 1, 0]), [0, 1, 0], o.level ?? 0.35)), mm, inside: 1, ...o }; }; };
const hold = (w, { pitch = 0, roll = 0, yaw = w.bottle.yaw, p = [0, 69, 15] } = {}) => Object.assign(w.bottle, { held: 1, pitch, roll, yaw, p });

export const SHOTS = {
  hero: { ref: '01-hero-bottle', set: (w, r) => fixed(HERO.eye, HERO.target, 50)(r) },
  grip: { ref: '02-hands-grip', set: (w, r) => { w.bottle.held = 1; fixed([6, 160.5, 398], [10.5, 39, 0], 50)(r); } },
  shake: { ref: '03-hands-shake', set: (w, r) => { hold(w, { p: [7.5, 69, 45], yaw: -0.22 }); w.sea.storm = 1.3; fixed([6, 154, 405], [22.5, 55.5, 0], 50)(r); } },
  flip: { ref: '04-hands-flip', set: (w, r) => { hold(w, { pitch: -Math.PI / 2, p: [-7.5, 112, 45] }); fixed([6, 160, 525], [22.5, 82, 0], 50)(r); } },
  glass: { ref: '05-glass-macro', set: (w, r) => fixed([-22, 96, 225], [0, 61, 0], 62)(r) },
  wall: { ref: '06-inside-the-glass', set: (w, r) => fixed([-4, 69, 41.6], [3, 56, -30], 24)(r) },
  helm: { ref: '07-deck-helm', set: (w, r) => onShip(0, [-10.95, 5.25, 0.45], [0, 5.0, -0.5], 24)(r) },
  up: { ref: '08-deck-fingers-above', set: (w, r) => { hold(w); onShip(0, [-6.2, 3.0, 0], [-1.5, 9.5, 0], 20)(r); } },
  gun: { ref: '09-gun', set: (w, r) => onShip(0, [1.0, 3.25, -0.4], [4.6, 2.2, -4.2], 28)(r) },
  broadside: { ref: '10-broadside', set: (w, r) => onShip(0, [-4.6, 3.0, 2.0], [2.0, 2.4, 5.0], 28)(r) },
  wave: { ref: '11-wave-on-deck', set: (w, r) => { w.sea.storm = 1.4; onShip(0, [-10.95, 5.25, 0.45], [0, 5.0, -0.5], 24)(r); } },
  mast: { ref: '12-mast-down', set: (w, r) => onShip(0, [-10.95, 5.25, 0.45], [0, 5.0, -0.5], 24)(r) },
  pump: { ref: '13-pump', set: (w, r) => onShip(0, [-5.4, 3.15, 0.5], [0, 1.9, 0.6], 28)(r) },
  player: { ref: '14-player-ship', set: (w, r) => onShip(0, [30, 6, 22], [3, 7.5, 0], 50, { level: 1 })(r) },
  enemy: { ref: '15-enemy-ship', set: (w, r) => onShip(1, [-32, 6, -22], [-2, 8, 0], 50, { level: 1 })(r) },
  sea: { ref: '16-wave', set: (w, r) => { w.sea.storm = 1.2; fixed([-10, 46.5, 26], [14, 45.5, -16], 50, { inside: 1 })(r); } },
  rigging: { ref: '17-rigging', set: (w, r) => onShip(0, [-1.2, 3.4, 1.2], [-4.5, 3.3, 4.4], 50)(r) },
  hole: { ref: '18-shot-hole', set: (w, r) => onShip(0, [1, 1.6, 9.0], [0, 1.0, 4.2], 50)(r) },
  desk: { ref: '19-desk-close-up', set: (w, r) => fixed([-150, 69, 225], [-90, 22, 60], 85)(r) },
};
