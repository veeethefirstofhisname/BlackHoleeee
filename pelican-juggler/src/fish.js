import * as THREE from 'three';
import { V, TAU, lerp, smooth, prof, gridGeo, mesh, canvas, tex, rng, normalFromHeight } from './util.js';

let shared = null;
function assets() {
  if (shared) return shared;
  const [c, g] = canvas(512, 256);
  // v = 0 is the back, v = 0.5 the belly
  const grd = g.createLinearGradient(0, 0, 0, 256);
  [[0, '#1d3f4e'], [0.14, '#4f8592'], [0.28, '#c4d8da'], [0.5, '#f3f4ee'], [0.72, '#c4d8da'], [0.86, '#4f8592'], [1, '#1d3f4e']]
    .forEach(([s, col]) => grd.addColorStop(s, col));
  g.fillStyle = grd; g.fillRect(0, 0, 512, 256);
  const [hc, h] = canvas(512, 256);
  h.fillStyle = '#888'; h.fillRect(0, 0, 512, 256);
  for (let y = 0; y < 256; y += 8) {
    for (let x = (y / 8) % 2 ? 90 : 96; x < 480; x += 12) {
      g.strokeStyle = 'rgba(30,60,70,0.28)';
      g.beginPath(); g.arc(x, y, 6.5, -1.25, 1.25); g.stroke();
      g.strokeStyle = 'rgba(255,255,255,0.3)';
      g.beginPath(); g.arc(x - 1.5, y, 6, -1.1, 1.1); g.stroke();
      h.strokeStyle = '#fff'; h.lineWidth = 2;
      h.beginPath(); h.arc(x, y, 6, -1.25, 1.25); h.stroke();
    }
  }
  const r = rng(8);
  for (let i = 0; i < 90; i++) { g.fillStyle = 'rgba(10,30,40,0.35)'; g.beginPath(); g.arc(r.range(80, 440), r.pick([1, -1]) * r.range(0, 34) + (r() < 0.5 ? 6 : 250), r.range(1.5, 4), 0, TAU); g.fill(); }
  // gill cover
  g.strokeStyle = 'rgba(40,50,55,0.6)'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(84, 0); g.quadraticCurveTo(122, 128, 84, 256); g.stroke();
  const skin = new THREE.MeshPhysicalMaterial({
    map: tex(c), normalMap: normalFromHeight(hc, 2), metalness: 0.62, roughness: 0.24, clearcoat: 1, clearcoatRoughness: 0.08,
    iridescence: 0.8, iridescenceIOR: 1.4,
  });
  const fin = new THREE.MeshPhysicalMaterial({ color: 0x9fb8b4, roughness: 0.35, transparent: true, opacity: 0.82, side: THREE.DoubleSide, metalness: 0.3 });

  // nose at +x
  const L = 0.34;
  const body = gridGeo(40, 24, (u, v, out) => {
    const x = L * (0.5 - u);
    const ry = prof([0.004, 0.037, 0.053, 0.05, 0.033, 0.013, 0.012], u);
    const rz = prof([0.004, 0.022, 0.03, 0.027, 0.017, 0.006, 0.004], u);
    const a = v * TAU;
    out.set(x, Math.cos(a) * ry, Math.sin(a) * rz);
  }, { wrapV: true });
  const finShape = (pts) => {
    const s = new THREE.Shape(pts.map((p) => new THREE.Vector2(...p)));
    return new THREE.ShapeGeometry(s);
  };
  const tail = finShape([[0, 0.012], [-0.085, 0.065], [-0.062, 0.015], [-0.052, 0], [-0.062, -0.015], [-0.085, -0.065], [0, -0.012]]);
  const dorsal = finShape([[0.05, 0.046], [0.01, 0.092], [-0.035, 0.044]]);
  const anal = finShape([[-0.05, -0.036], [-0.095, -0.062], [-0.105, -0.026]]);
  const pect = finShape([[0, 0], [-0.062, -0.02], [-0.045, 0.014]]);
  shared = { skin, fin, body, tail, dorsal, anal, pect, L };
  return shared;
}

export function createFish() {
  const a = assets();
  const g = new THREE.Group();
  g.add(mesh(a.body, a.skin));
  const tail = new THREE.Group();
  tail.position.x = -a.L * 0.47;
  tail.add(mesh(a.tail, a.fin, { cast: false }));
  g.add(tail);
  g.add(mesh(a.dorsal, a.fin, { cast: false }), mesh(a.anal, a.fin, { cast: false }));
  for (const s of [1, -1]) {
    g.add(mesh(a.pect, a.fin, { cast: false, pos: [0.075, -0.022, 0.03 * s], rot: [0, -0.5 * s, 0] }));
    const eye = mesh(new THREE.SphereGeometry(0.0115, 12, 10), new THREE.MeshPhysicalMaterial({ color: 0xe9d58a, roughness: 0.1, clearcoat: 1 }), { pos: [0.12, 0.012, 0.0215 * s], cast: false });
    eye.add(mesh(new THREE.SphereGeometry(0.0065, 10, 8), new THREE.MeshPhysicalMaterial({ color: 0x050505, roughness: 0.05, clearcoat: 1 }), { pos: [0, 0, 0.007 * s], cast: false }));
    g.add(eye);
  }
  g.userData.tail = tail;
  return g;
}
