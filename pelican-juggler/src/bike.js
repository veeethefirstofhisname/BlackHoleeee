import * as THREE from 'three';
import {
  V, TAU, lerp, clamp, smooth, rng, curve, taper, mesh, rod, merge, gridGeo, mergeStatic, pixels, tex, grainCanvas, normalFromHeight, canvas, fbm3,
} from './util.js';
import { createFish } from './fish.js';

export const WHEEL_R = 0.52;
export const BB = V(-0.1, 0.44, 0);
export const CRANK_R = 0.17;
const REAR = V(-0.86, WHEEL_R, 0), FRONT = V(0.94, WHEEL_R, 0);
export const BELL_POS = V(0.36, 1.405, 0.2);
export const LAMP_POS = V(1.235, 1.075, 0);
export const BASKET_POS = V(0.96, 1.2, 0);

export function pedalPos(i, crank, out = V()) {
  const a = -(crank + (i ? Math.PI : 0));
  return out.set(BB.x + Math.cos(a) * CRANK_R, BB.y + Math.sin(a) * CRANK_R, i ? -0.21 : 0.21);
}

export function createBike() {
  const root = new THREE.Group();
  const nrm = normalFromHeight(grainCanvas(256, 46, 4, 2), 1.6);

  const paintMat = new THREE.MeshPhysicalMaterial({ color: 0x0e7c7b, metalness: 0.45, roughness: 0.34, clearcoat: 1, clearcoatRoughness: 0.06 });
  const cream = new THREE.MeshPhysicalMaterial({ color: 0xefe3c4, roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.08 });
  const chrome = new THREE.MeshPhysicalMaterial({ color: 0xe8e8ea, metalness: 1, roughness: 0.14 });
  const steel = new THREE.MeshStandardMaterial({ color: 0x8f9095, metalness: 1, roughness: 0.38 });
  const darkSteel = new THREE.MeshStandardMaterial({ color: 0x45464a, metalness: 0.9, roughness: 0.45 });
  const brass = new THREE.MeshPhysicalMaterial({ color: 0xd4a24a, metalness: 1, roughness: 0.2, clearcoat: 0.5 });
  const rubber = new THREE.MeshStandardMaterial({ color: 0x17181a, roughness: 0.86, normalMap: nrm, normalScale: new THREE.Vector2(0.6, 0.6) });
  const whitewall = new THREE.MeshPhysicalMaterial({ color: 0xf2ead6, roughness: 0.6, clearcoat: 0.2, normalMap: nrm, normalScale: new THREE.Vector2(0.2, 0.2) });
  const leatherH = grainCanvas(256, 60, 4, 2.6);
  const leatherN = normalFromHeight(leatherH, 2);
  leatherN.repeat.set(3, 2);
  const leather = new THREE.MeshPhysicalMaterial({ color: 0x6b3a1d, roughness: 0.48, normalMap: leatherN, clearcoat: 0.35, clearcoatRoughness: 0.4, sheen: 0.4, sheenColor: new THREE.Color(0xc9855a) });
  const red = new THREE.MeshPhysicalMaterial({ color: 0xb0121c, roughness: 0.15, clearcoat: 1, emissive: 0x3a0204 });

  const add = (geo, mat, opts) => { const m = mesh(geo, mat, opts); root.add(m); return m; };
  const tube = (pts, r, mat = paintMat, nu = 40) => add(taper(curve(pts.map((p) => p.toArray ? p.toArray() : p)), r, { nu, nr: 14 }), mat);
  const lug = (at, dirTo, r, len = 0.045, mat = brass) => {
    const d = V().subVectors(dirTo, at).normalize();
    const g = new THREE.CylinderGeometry(r, r, len, 16, 1, true);
    const m = add(g, mat);
    m.position.copy(at).addScaledVector(d, len * 0.7);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d);
    for (const s of [-1, 1]) {
      const t = add(new THREE.TorusGeometry(r, 0.0035, 6, 20), mat);
      t.position.copy(m.position).addScaledVector(d, s * len * 0.5);
      t.quaternion.setFromUnitVectors(V(0, 0, 1), d);
    }
  };

  /* ---------------- frame */
  const SEAT = V(-0.34, 0.97, 0), HB = V(0.6, 0.93, 0), HT = V(0.52, 1.16, 0);
  tube([BB, V(-0.22, 0.7, 0), SEAT], 0.029);
  tube([SEAT, V(0.08, 1.075, 0), HT.clone().add(V(-0.02, -0.03, 0))], 0.026);
  tube([SEAT.clone().add(V(0.04, -0.14, 0)), V(0.14, 0.92, 0), HB.clone().add(V(-0.02, 0.07, 0))], 0.019);
  tube([BB, V(0.26, 0.6, 0), HB], 0.033);
  tube([HB, HT], 0.043);
  for (const z of [-1, 1]) {
    tube([BB.clone().add(V(0, 0, 0.045 * z)), V(-0.48, 0.45, 0.07 * z), V(REAR.x, REAR.y, 0.07 * z)], 0.018);
    tube([SEAT.clone().add(V(0, -0.02, 0.025 * z)), V(-0.6, 0.77, 0.065 * z), V(REAR.x, REAR.y, 0.07 * z)], 0.015);
    // fork blades
    tube([HB.clone().add(V(0.015, -0.05, 0.03 * z)), V(0.72, 0.76, 0.075 * z), V(0.85, 0.6, 0.075 * z), V(FRONT.x, FRONT.y, 0.07 * z)], 0.019);
  }
  tube([HB.clone().add(V(0.012, -0.05, -0.055)), HB.clone().add(V(0.012, -0.05, 0.055))], 0.027);
  lug(HB, HT, 0.05); lug(HT, HB, 0.05);
  lug(BB, SEAT, 0.035); lug(BB, V(0.26, 0.6, 0), 0.04);
  lug(SEAT, BB, 0.035); lug(SEAT, V(0.08, 1.075, 0), 0.032);
  // cream head-tube band and badge
  add(new THREE.CylinderGeometry(0.046, 0.046, 0.085, 24, 1, true), cream).position.copy(HB).lerp(HT, 0.5);
  root.children.at(-1).quaternion.setFromUnitVectors(V(0, 1, 0), V().subVectors(HT, HB).normalize());
  const badge = add(new THREE.CylinderGeometry(0.026, 0.026, 0.008, 24), brass);
  badge.position.copy(HB).lerp(HT, 0.5).add(V(0.046, 0.016, 0));
  badge.rotation.z = -1.22;
  // bottom bracket shell
  const bbs = add(new THREE.CylinderGeometry(0.052, 0.052, 0.14, 24), chrome);
  bbs.position.copy(BB); bbs.rotation.x = Math.PI / 2;

  /* ---------------- fenders */
  const fender = (axle, a0, a1) => {
    const g = gridGeo(64, 12, (u, v, out) => {
      const a = lerp(a0, a1, u), s = v - 0.5;
      const rad = WHEEL_R + 0.052 - s * s * 0.13 + (Math.abs(s) > 0.44 ? 0.006 : 0);
      out.set(axle.x + Math.cos(a) * rad, axle.y + Math.sin(a) * rad, s * 0.155);
    });
    add(g, cream).material.side = THREE.DoubleSide;
    for (const s of [-0.5, 0.5]) {
      const pts = [];
      for (let i = 0; i <= 32; i++) {
        const a = lerp(a0, a1, i / 32), rad = WHEEL_R + 0.052 - 0.25 * 0.13 + 0.006;
        pts.push(V(axle.x + Math.cos(a) * rad, axle.y + Math.sin(a) * rad, s * 0.155));
      }
      add(taper(new THREE.CatmullRomCurve3(pts), 0.0055, { nu: 64, nr: 6 }), chrome);
    }
    const pin = [];
    for (let i = 0; i <= 32; i++) {
      const a = lerp(a0, a1, i / 32), rad = WHEEL_R + 0.0535;
      pin.push(V(axle.x + Math.cos(a) * rad, axle.y + Math.sin(a) * rad, 0));
    }
    add(taper(new THREE.CatmullRomCurve3(pin), 0.0038, { nu: 64, nr: 5 }), paintMat, { cast: false });
  };
  fender(REAR, 0.32, 3.2);
  fender(FRONT, 0.2, 2.45);
  for (const z of [-0.08, 0.08]) {
    for (const [ax, ang] of [[REAR, 2.7], [REAR, 1.7], [FRONT, 0.55]]) {
      add(taper(curve([[ax.x, ax.y, z], [ax.x + Math.cos(ang) * (WHEEL_R + 0.04), ax.y + Math.sin(ang) * (WHEEL_R + 0.04), z]]), 0.0055, { nu: 2, nr: 6 }), chrome);
    }
  }
  // tail reflector
  const tl = add(new THREE.SphereGeometry(0.032, 16, 12), red);
  tl.position.set(REAR.x + Math.cos(2.9) * 0.6, REAR.y + Math.sin(2.9) * 0.6, 0); tl.scale.set(0.7, 1, 1);

  /* ---------------- wheels */
  const makeWheel = (axle, isRear) => {
    const w = new THREE.Group();
    w.position.copy(axle);
    root.add(w);
    const R = WHEEL_R;
    w.add(mesh(new THREE.TorusGeometry(R - 0.042, 0.042, 20, 140), rubber));
    // moulded tread ridge
    for (const [rr, tr] of [[R - 0.003, 0.006], [R - 0.012, 0.004]]) w.add(mesh(new THREE.TorusGeometry(rr, tr, 6, 140), rubber, { cast: false }));
    for (const s of [-1, 1]) {
      const ww = mesh(new THREE.RingGeometry(R - 0.076, R - 0.028, 140, 1), whitewall, { pos: [0, 0, 0.0425 * s] });
      if (s < 0) ww.rotation.y = Math.PI;
      w.add(ww);
      w.add(mesh(new THREE.TorusGeometry(R - 0.052, 0.0025, 6, 140), rubber, { pos: [0, 0, 0.0428 * s], cast: false }));
      w.add(mesh(new THREE.TorusGeometry(R - 0.082, 0.009, 10, 140), chrome, { pos: [0, 0, 0.022 * s] }));
    }
    w.add(mesh(new THREE.TorusGeometry(R - 0.097, 0.013, 10, 140), chrome));
    const spokes = [];
    const N = 36;
    for (let i = 0; i < N; i++) {
      const a = (i / N) * TAU, side = i % 2 ? 1 : -1, cross = (i % 4 < 2 ? 1 : -1) * 0.85;
      const h = V(Math.cos(a + cross) * 0.045, Math.sin(a + cross) * 0.045, 0.05 * side);
      const rim = V(Math.cos(a) * (R - 0.1), Math.sin(a) * (R - 0.1), 0.006 * side);
      const m = rod(h, rim, 0.0036, null, 5);
      m.updateMatrix();
      m.geometry.applyMatrix4(m.matrix);
      spokes.push(m.geometry);
      const nip = rod(rim.clone().lerp(h, 0.09), rim, 0.0065, null, 6);
      nip.updateMatrix(); nip.geometry.applyMatrix4(nip.matrix);
      spokes.push(nip.geometry);
    }
    w.add(mesh(merge(spokes), chrome));
    const hub = new THREE.CylinderGeometry(0.03, 0.03, 0.12, 24);
    hub.rotateX(Math.PI / 2);
    w.add(mesh(hub, chrome));
    for (const s of [-1, 1]) {
      const fl = new THREE.CylinderGeometry(0.05, 0.05, 0.009, 32);
      fl.rotateX(Math.PI / 2);
      w.add(mesh(fl, chrome, { pos: [0, 0, 0.05 * s] }));
      const nut = new THREE.CylinderGeometry(0.02, 0.02, 0.03, 6);
      nut.rotateX(Math.PI / 2);
      w.add(mesh(nut, brass, { pos: [0, 0, 0.09 * s] }));
    }
    // valve stem and a little brass spoke charm, so the spin reads
    w.add(mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.06, 8), brass, { pos: [0, R - 0.12, 0] }));
    w.add(mesh(new THREE.SphereGeometry(0.019, 12, 10), brass, { pos: [0.3, -0.06, 0.03] }));
    if (isRear) {
      const cog = gear(0.055, 14, 0.012);
      w.add(mesh(cog, steel, { pos: [0, 0, 0.085] }));
    }
    return w;
  };
  function gear(r, teeth, depth) {
    const s = new THREE.Shape();
    for (let i = 0; i <= teeth * 4; i++) {
      const a = (i / (teeth * 4)) * TAU;
      const rr = r + (i % 4 < 2 ? 0.009 : -0.004);
      i ? s.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : s.moveTo(rr, 0);
    }
    if (r > 0.1) {
      for (let k = 0; k < 5; k++) {
        const h = new THREE.Path();
        const a0 = (k / 5) * TAU + 0.18, a1 = ((k + 1) / 5) * TAU - 0.18;
        h.absarc(0, 0, r * 0.72, a0, a1, false);
        h.absarc(0, 0, r * 0.34, a1 - 0.08, a0 + 0.08, true);
        h.closePath();
        s.holes.push(h);
      }
    }
    return new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelSize: 0.0015, bevelThickness: 0.0015, bevelSegments: 1, curveSegments: 16 });
  }
  const wheels = [makeWheel(REAR, true), makeWheel(FRONT, false)];

  /* ---------------- drivetrain */
  const ring = new THREE.Group();
  ring.position.copy(BB);
  root.add(ring);
  ring.add(mesh(gear(0.14, 36, 0.011), chrome, { pos: [0, 0, 0.079] }));
  const hubcap = new THREE.CylinderGeometry(0.035, 0.035, 0.03, 24);
  hubcap.rotateX(Math.PI / 2);
  ring.add(mesh(hubcap, brass, { pos: [0, 0, 0.1] }));

  const cranks = [0, 1].map((i) => {
    const s = i ? -1 : 1;
    const g = new THREE.Group();
    g.position.copy(BB);
    root.add(g);
    g.add(mesh(taper(curve([[0, 0, 0.11 * s], [CRANK_R * 0.5, 0, 0.13 * s], [CRANK_R, 0, 0.135 * s]]), (u) => lerp(0.023, 0.015, u), { nu: 12, nr: 10 }), chrome));
    g.add(rod(V(CRANK_R, 0, 0.13 * s), V(CRANK_R, 0, 0.2 * s), 0.01, steel));
    return g;
  });
  const pedals = [0, 1].map(() => {
    const g = new THREE.Group();
    root.add(g);
    g.add(mesh(new THREE.BoxGeometry(0.15, 0.022, 0.1), darkSteel, { pos: [0, -0.008, 0] }));
    for (const x of [-0.055, 0.055]) g.add(mesh(new THREE.BoxGeometry(0.034, 0.036, 0.115), rubber, { pos: [x, -0.006, 0] }));
    for (const z of [-0.06, 0.06]) g.add(mesh(new THREE.BoxGeometry(0.11, 0.018, 0.008), chrome, { pos: [0, -0.008, z] }));
    for (const z of [-0.0625, 0.0625]) g.add(mesh(new THREE.BoxGeometry(0.05, 0.011, 0.003), new THREE.MeshStandardMaterial({ color: 0xffa023, emissive: 0x5a2c00, roughness: 0.25 }), { pos: [0, -0.009, z] }));
    return g;
  });

  // roller chain around both sprockets
  const beltPts = (() => {
    const R1 = 0.14, R2 = 0.055;
    const c1 = new THREE.Vector2(BB.x, BB.y), c2 = new THREE.Vector2(REAR.x, REAR.y);
    const d = c2.clone().sub(c1), L = d.length(), base = Math.atan2(d.y, d.x);
    const off = Math.acos((R1 - R2) / L);
    const pts = [];
    const arc = (c, r, a0, a1, n) => { for (let i = 0; i <= n; i++) { const a = lerp(a0, a1, i / n); pts.push(new THREE.Vector2(c.x + Math.cos(a) * r, c.y + Math.sin(a) * r)); } };
    arc(c1, R1, base + off, base + TAU - off, 40);
    arc(c2, R2, base - off, base + off, 20);
    pts.push(pts[0].clone());
    return pts;
  })();
  const lens = [0];
  for (let i = 1; i < beltPts.length; i++) lens.push(lens[i - 1] + beltPts[i].distanceTo(beltPts[i - 1]));
  const total = lens.at(-1);
  const pitch = 0.0245, nLinks = Math.round(total / pitch);
  const linkGeo = (() => {
    const parts = [];
    for (const z of [-0.007, 0.007]) parts.push(new THREE.BoxGeometry(0.028, 0.012, 0.0028).translate(0, 0, z));
    parts.push(new THREE.CylinderGeometry(0.0062, 0.0062, 0.018, 8).rotateX(Math.PI / 2).translate(0.011, 0, 0));
    return merge(parts);
  })();
  const chain = new THREE.InstancedMesh(linkGeo, darkSteel, nLinks);
  chain.castShadow = true; chain.frustumCulled = false;
  root.add(chain);
  const mm = new THREE.Matrix4(), qq = new THREE.Quaternion(), one = V(1, 1, 1), pp = V(), zAx = V(0, 0, 1);
  const layChain = (s) => {
    let seg = 1;
    const items = [];
    for (let i = 0; i < nLinks; i++) items.push(((i / nLinks) * total + s) % total);
    for (let i = 0; i < nLinks; i++) {
      const l = (items[i] + total) % total;
      seg = 1;
      while (seg < lens.length - 1 && lens[seg] < l) seg++;
      const a = beltPts[seg - 1], b = beltPts[seg];
      const f = (l - lens[seg - 1]) / Math.max(1e-6, lens[seg] - lens[seg - 1]);
      pp.set(lerp(a.x, b.x, f), lerp(a.y, b.y, f), 0.085);
      qq.setFromAxisAngle(zAx, Math.atan2(b.y - a.y, b.x - a.x));
      chain.setMatrixAt(i, mm.compose(pp, qq, one));
    }
    chain.instanceMatrix.needsUpdate = true;
  };
  // chain guard
  const guard = gridGeo(40, 4, (u, v, out) => {
    const a = lerp(0.15, 2.4, u), rad = lerp(0.158, 0.19, v);
    out.set(BB.x + Math.cos(a) * rad, BB.y + Math.sin(a) * rad, 0.105 + Math.sin(v * Math.PI) * 0.008);
  });
  add(guard, cream);

  /* ---------------- saddle */
  tube([SEAT, V(-0.375, 1.06, 0)], 0.019, chrome, 4);
  const saddle = gridGeo(36, 30, (u, v, out) => {
    const x = lerp(-0.63, -0.21, u);
    const wid = lerp(0.14, 0.028, smooth(0.15, 0.82, u)) * Math.min(1, Math.sqrt(Math.sin(Math.PI * clamp(u * 0.96 + 0.02)) * 3));
    const a = v * TAU;
    const top = Math.sin(a) >= 0;
    const y = 1.105 + Math.sin(a) * (top ? 0.036 : 0.012) - Math.sin(u * Math.PI) * 0.014 + (u > 0.85 ? (u - 0.85) * 0.1 : 0) - Math.pow(Math.abs(Math.cos(a)), 6) * 0.03;
    out.set(x, y, Math.cos(a) * wid);
  }, { wrapV: true, flip: true });
  add(saddle, leather);
  for (let i = 0; i < 9; i++) {
    const a = lerp(-1.35, 1.35, i / 8);
    add(new THREE.SphereGeometry(0.0095, 10, 8), brass).position.set(-0.6 - Math.cos(a) * 0.022, 1.105, Math.sin(a) * 0.11);
  }
  for (const z of [-0.075, 0.075]) {
    const pts = [];
    for (let i = 0; i <= 80; i++) {
      const t = i / 80;
      pts.push(V(-0.53 + Math.cos(t * TAU * 4.5) * 0.028, 1.0 + t * 0.085, z + Math.sin(t * TAU * 4.5) * 0.028));
    }
    add(taper(new THREE.CatmullRomCurve3(pts), 0.0058, { nu: 160, nr: 6 }), chrome);
    tube([V(-0.53, 1.0, z), V(-0.37, 1.04, 0)], 0.008, chrome, 4);
  }

  /* ---------------- handlebar, grips, brakes, cables */
  tube([HT, V(0.505, 1.25, 0), V(0.49, 1.33, 0), V(0.53, 1.37, 0)], 0.02, chrome, 16);
  for (const z of [-1, 1]) {
    tube([V(0.53, 1.37, 0), V(0.52, 1.385, 0.12 * z), V(0.43, 1.39, 0.23 * z), V(0.3, 1.355, 0.3 * z), V(0.21, 1.335, 0.32 * z)], 0.0145, chrome, 36);
    tube([V(0.31, 1.358, 0.297 * z), V(0.25, 1.343, 0.313 * z), V(0.17, 1.329, 0.325 * z)], 0.026, leather, 10);
    for (const x of [0.315, 0.17]) {
      const t = add(new THREE.TorusGeometry(0.027, 0.0045, 8, 20), brass);
      t.position.set(x, x > 0.2 ? 1.359 : 1.329, (x > 0.2 ? 0.296 : 0.325) * z);
      t.rotation.y = Math.PI / 2 - 0.2 * z;
    }
    tube([V(0.39, 1.385, 0.255 * z), V(0.36, 1.34, 0.29 * z), V(0.25, 1.3, 0.32 * z), V(0.19, 1.298, 0.33 * z)], 0.0075, chrome, 20);
  }
  const cable = new THREE.MeshStandardMaterial({ color: 0x202124, roughness: 0.45 });
  tube([V(0.39, 1.385, 0.255), V(0.56, 1.46, 0.16), V(0.69, 1.28, 0.09), V(0.68, 1.03, 0.085), V(0.76, 0.92, 0.09)], 0.0055, cable, 40);
  tube([V(0.39, 1.385, -0.255), V(0.55, 1.42, -0.12), V(0.45, 1.14, -0.05), V(0.08, 1.11, -0.03), V(-0.36, 1.02, -0.03), V(-0.6, 0.93, -0.06)], 0.0055, cable, 48);
  for (const [ax, a] of [[FRONT, 2.05], [REAR, 0.95]]) {
    const at = V(ax.x + Math.cos(a) * 0.44, ax.y + Math.sin(a) * 0.44, 0);
    for (const z of [-0.06, 0.06]) add(new THREE.BoxGeometry(0.075, 0.022, 0.018), darkSteel).position.set(at.x, at.y, z);
    for (const z of [-0.09, 0.09]) add(taper(curve([[at.x, at.y, z * 0.75], [at.x + 0.02, at.y + 0.1, z], [at.x + 0.01, at.y + 0.19, 0]]), 0.008, { nu: 10, nr: 7 }), chrome);
  }

  /* ---------------- bell */
  const bell = new THREE.Group();
  bell.position.copy(BELL_POS);
  root.add(bell);
  const dome = new THREE.LatheGeometry([[0.0001, 0.05], [0.022, 0.047], [0.04, 0.035], [0.05, 0.018], [0.054, 0.002], [0.058, -0.004], [0.052, -0.006]].map((p) => new THREE.Vector2(...p)), 40);
  bell.add(mesh(dome, new THREE.MeshPhysicalMaterial({ color: 0xe8b552, metalness: 1, roughness: 0.12, clearcoat: 1, side: THREE.DoubleSide })));
  bell.add(mesh(new THREE.SphereGeometry(0.011, 12, 10), chrome, { pos: [0, 0.055, 0] }));
  for (const rr of [0.033, 0.045]) bell.add(mesh(new THREE.TorusGeometry(rr, 0.0018, 6, 40).rotateX(Math.PI / 2), brass, { pos: [0, rr > 0.04 ? 0.027 : 0.041, 0], cast: false }));
  bell.add(mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.05, 10), steel, { pos: [0, -0.025, 0] }));
  const lever = new THREE.Group();
  lever.add(mesh(new THREE.BoxGeometry(0.012, 0.008, 0.075), chrome, { pos: [0, 0, 0.04] }));
  lever.add(mesh(new THREE.SphereGeometry(0.014, 10, 8), chrome, { pos: [0, 0, 0.078] }));
  lever.position.set(0, -0.006, 0.02);
  bell.add(lever);

  /* ---------------- headlamp */
  const lamp = new THREE.Group();
  lamp.position.copy(LAMP_POS);
  lamp.rotation.z = -0.07;
  root.add(lamp);
  const shell = new THREE.LatheGeometry([[0.0001, -0.09], [0.025, -0.082], [0.05, -0.058], [0.068, -0.022], [0.076, 0.02], [0.08, 0.035], [0.074, 0.04]].map((p) => new THREE.Vector2(...p)), 40);
  shell.rotateZ(-Math.PI / 2);
  lamp.add(mesh(shell, chrome));
  const lensMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(1, 0.9, 0.62) });
  lamp.add(mesh(new THREE.CircleGeometry(0.066, 40), lensMat, { pos: [0.031, 0, 0], rot: [0, Math.PI / 2, 0], cast: false }));
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x223038, roughness: 0.03, clearcoat: 1, transparent: true, opacity: 0.28, depthWrite: false, envMapIntensity: 2 });
  lamp.add(mesh(new THREE.SphereGeometry(0.096, 32, 8, 0, TAU, 0, 0.76).rotateZ(-Math.PI / 2), glass, { pos: [-0.029, 0, 0], cast: false }));
  lamp.add(mesh(new THREE.TorusGeometry(0.074, 0.008, 10, 40).rotateY(Math.PI / 2), brass, { pos: [0.038, 0, 0] }));
  lamp.add(mesh(new THREE.BoxGeometry(0.03, 0.02, 0.03), chrome, { pos: [0, 0.082, 0] }));
  tube([V(1.19, 1.0, 0), V(1.0, 0.98, 0), V(0.66, 0.98, 0)], 0.01, chrome, 10);
  const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(), color: 0xffd79a, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  glow.position.copy(LAMP_POS).add(V(0.07, 0, 0.02));
  glow.scale.set(0.5, 0.5, 1);
  root.add(glow);

  /* ---------------- wicker basket */
  root.add(buildBasket(leather, brass));
  for (const z of [-0.14, 0.14]) {
    tube([V(0.8, 1.045, z), V(1.1, 1.045, z)], 0.008, chrome, 4);
    tube([V(1.08, 1.045, z), V(FRONT.x, FRONT.y, z * 0.62)], 0.009, chrome, 4);
  }
  tube([V(0.8, 1.045, 0.14), V(0.57, 1.08, 0.03)], 0.008, chrome, 4);

  // the day's catch, peeking out of the basket
  const catches = [0, 1, 2].map((i) => {
    const f = createFish();
    f.scale.setScalar(0.72);
    f.position.set(0.88 + i * 0.075, 1.29 - i * 0.012, -0.1 + i * 0.095);
    f.rotation.set(0.2 * (i - 1), 0.5 * (i - 1), 1.35 + i * 0.14);
    root.add(f);
    return f;
  });
  const crinkle = new THREE.MeshStandardMaterial({ color: 0xd8cdb2, roughness: 0.9, flatShading: true });
  const paper = new THREE.IcosahedronGeometry(0.13, 3);
  const pa = paper.attributes.position;
  for (let i = 0; i < pa.count; i++) {
    const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i);
    const k = 0.8 + fbm3(x * 22, y * 22, z * 22, 3) * 0.45;
    pa.setXYZ(i, x * k * 1.25, y * k * 0.35, z * k * 1.3);
  }
  paper.computeVertexNormals();
  add(paper, crinkle).position.set(0.96, 1.22, 0);

  bell.userData.dynamic = lever.userData.dynamic = true;
  for (const o of [...wheels, ring, ...cranks, ...pedals, ...catches]) o.userData.dynamic = true;
  for (const o of [...wheels, ring, ...cranks, ...pedals, ...catches, bell, lever]) mergeStatic(o);
  mergeStatic(root);

  let ringT = -1;
  function update(s) {
    wheels.forEach((w) => { w.rotation.z = -s.wheel; });
    ring.rotation.z = -s.crank;
    cranks.forEach((c, i) => { c.rotation.z = -(s.crank + (i ? Math.PI : 0)); });
    pedals.forEach((p, i) => {
      pedalPos(i, s.crank, p.position);
      p.rotation.z = Math.sin(s.crank + (i ? Math.PI : 0) + 0.6) * 0.22 - 0.06;
    });
    layChain(-s.crank * 0.14);
    if (ringT >= 0) {
      ringT += s.dt;
      const env = Math.exp(-ringT * 3.2);
      bell.rotation.z = Math.sin(ringT * 90) * 0.06 * env;
      bell.rotation.x = Math.cos(ringT * 74) * 0.05 * env;
      lever.rotation.y = -Math.max(0, Math.sin(Math.min(ringT, 0.36) * 17.4)) * 0.9;
      if (ringT > 1.6) ringT = -1;
    }
  }

  return {
    root, update, glow, lensMat, catches,
    ring() { ringT = 0; },
    setColors(frame, trim) { paintMat.color.copy(frame); cream.color.copy(trim); },
  };
}

export function glowTexture(inner = 'rgba(255,255,255,1)', mid = 'rgba(255,255,255,0.22)') {
  const [c, g] = canvas(128, 128);
  const grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, inner); grd.addColorStop(0.22, mid); grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  return tex(c);
}

function buildBasket(leather, brass) {
  const g = new THREE.Group();
  const cx = BASKET_POS.x, y0 = 1.06, y1 = 1.315;
  const r = rng(14);
  const wickerH = pixels(128, 32, (u, v) => { const k = 150 + fbm3(u * 40, v * 5, 1, 3) * 140 - 30; return [k, k * 0.97, k * 0.9]; });
  const wm = tex(wickerH, { repeat: true });
  wm.repeat.set(14, 1);
  const tones = [0xb98547, 0xa06d34, 0xc99a5c, 0x8d5c2b].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.55, map: wm }));
  // point on a rounded-rectangle perimeter; t in 0..1, h in 0..1
  const at = (t, h, off, out = V()) => {
    const a = t * TAU;
    const ca = Math.cos(a), sa = Math.sin(a);
    const flare = lerp(0.82, 1.04, h) + Math.sin(h * Math.PI) * 0.03;
    const sx = Math.sign(ca) * Math.pow(Math.abs(ca), 0.55), sz = Math.sign(sa) * Math.pow(Math.abs(sa), 0.55);
    return out.set(cx + sx * (0.19 * flare + off), lerp(y0, y1, h), sz * (0.215 * flare + off));
  };
  const STAKES = 44, ROWS = 15;
  const byTone = tones.map(() => []);
  for (let k = 0; k < ROWS; k++) {
    const pts = [];
    for (let i = 0; i < STAKES * 4; i++) {
      const t = i / (STAKES * 4);
      pts.push(at(t, (k + 0.5) / ROWS, Math.cos(t * STAKES * Math.PI + k * Math.PI) * 0.0085));
    }
    const c = new THREE.CatmullRomCurve3(pts, true);
    byTone[Math.floor(r() * tones.length)].push(new THREE.TubeGeometry(c, STAKES * 5, 0.0095, 5, true));
  }
  for (let i = 0; i < STAKES; i++) {
    const t = (i + 0.5) / STAKES;
    byTone[1].push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([at(t, 0, 0), at(t, 0.5, 0), at(t, 1.02, 0)]), 8, 0.006, 5));
  }
  // braided rim and foot
  for (const [h, rad] of [[1.03, 0.015], [0, 0.012]]) {
    for (let s = 0; s < 3; s++) {
      const pts = [];
      for (let i = 0; i < 300; i++) {
        const t = i / 300, ph = t * TAU * 38 + (s / 3) * TAU;
        const p = at(t, h, Math.cos(ph) * rad * 0.7);
        p.y += Math.sin(ph) * rad * 0.7;
        pts.push(p);
      }
      byTone[(s + 2) % 4].push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 420, rad * 0.68, 5, true));
    }
  }
  byTone.forEach((list, i) => list.length && g.add(mesh(merge(list), tones[i])));
  const floor = gridGeo(1, 64, (u, v, out) => { at(v, 0.04, -0.008, out); if (!u) out.set(cx, y0 + 0.01, 0); });
  g.add(mesh(floor, new THREE.MeshStandardMaterial({ color: 0x4a2f16, roughness: 0.9, side: THREE.DoubleSide })));
  for (const t of [0.17, 0.33]) {
    const pts = [at(t, 1.07, 0.018), at(t, 0.75, 0.02), at(t, 0.35, 0.02), at(t, 0.05, 0.016)];
    g.add(mesh(taper(new THREE.CatmullRomCurve3(pts), 0.011, { nu: 16, nr: 6 }), leather));
    const b = mesh(new THREE.TorusGeometry(0.018, 0.0045, 6, 4), brass);
    at(t, 0.62, 0.032, b.position);
    b.rotation.set(0, t * TAU > Math.PI / 2 ? -0.5 : 0.5, Math.PI / 4);
    g.add(b);
  }
  return g;
}
