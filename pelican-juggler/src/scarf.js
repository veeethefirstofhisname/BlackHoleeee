import * as THREE from 'three';
import { V, TAU, lerp, clamp, mesh, gridGeo, pixels, tex, normalFromHeight, canvas, rng, noise3 } from './util.js';

/* Crimson silk: a wrap around the neck plus two tails simulated as cloth. */
function silkTexture() {
  const [c, g] = canvas(128, 512);
  g.fillStyle = '#a80f2a'; g.fillRect(0, 0, 128, 512);
  const r = rng(31);
  for (let i = 0; i < 1400; i++) {
    g.strokeStyle = r() < 0.5 ? 'rgba(255,120,130,0.09)' : 'rgba(50,0,10,0.12)';
    const x = r() * 128, y = r() * 512;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + r.range(-2, 2), y + r.range(10, 70)); g.stroke();
  }
  // woven gold borders
  g.fillStyle = '#e2b04d';
  g.fillRect(9, 0, 4, 512); g.fillRect(115, 0, 4, 512);
  g.fillStyle = 'rgba(226,176,77,0.7)';
  g.fillRect(18, 0, 1.6, 512); g.fillRect(108, 0, 1.6, 512);
  for (const y of [470, 482, 494]) g.fillRect(9, y, 110, 4);
  for (let y = 40; y < 450; y += 46) {
    for (let x = 42; x <= 86; x += 44) {
      g.save(); g.translate(x, y + (x > 60 ? 23 : 0)); g.rotate(Math.PI / 4); g.fillRect(-3, -3, 6, 6); g.restore();
    }
  }
  return tex(c);
}

export function createScarf(neckPath) {
  const map = silkTexture();
  const mat = new THREE.MeshPhysicalMaterial({
    map, side: THREE.DoubleSide, roughness: 0.36, metalness: 0.05,
    sheen: 1, sheenRoughness: 0.28, sheenColor: new THREE.Color(0xff8aa0),
    anisotropy: 0.5, clearcoat: 0.12,
  });

  /* ---------------- wrap */
  const wrap = new THREE.Group();
  const center = neckPath.getPoint(0.2), tan = neckPath.getTangent(0.2);
  const q = new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), tan);
  // one broad band of silk wound twice, gathered into soft folds
  for (const [lift, depth, turn] of [[-0.03, 0.03, 0], [0.038, 0.022, 2.4]]) {
    const band = gridGeo(96, 20, (u, v, out) => {
      const a = u * TAU;
      const fold = Math.sin(v * 15 + Math.sin(a * 3 + turn) * 1.6) * 0.0065 + Math.sin(v * 7 - a * 5 + turn) * 0.004;
      const grow = Math.sin(v * Math.PI) * depth + fold;
      out.set(
        Math.cos(a) * (0.166 + grow),
        lift + (v - 0.5) * 0.096 + Math.sin(a + turn) * 0.016 + Math.sin(a * 4 + turn) * 0.004,
        Math.sin(a) * (0.151 + grow),
      );
    }, { flip: true });
    const uv = band.attributes.uv;
    for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i), uv.getX(i));
    const m = mesh(band, mat);
    m.position.copy(center);
    m.quaternion.copy(q);
    wrap.add(m);
  }
  // knot, slightly toward the viewer
  const knotGeo = new THREE.SphereGeometry(0.062, 28, 20);
  const kp = knotGeo.attributes.position;
  for (let i = 0; i < kp.count; i++) {
    const x = kp.getX(i), y = kp.getY(i), z = kp.getZ(i);
    const k = 1 + (noise3(x * 34 + 3, y * 34, z * 34) - 0.5) * 0.55;
    kp.setXYZ(i, x * k, y * k * 0.82, z * k);
  }
  knotGeo.computeVertexNormals();
  const knotPos = V(center.x - 0.075, center.y - 0.005, center.z + 0.135);
  wrap.add(mesh(knotGeo, mat, { pos: knotPos.toArray() }));

  /* ---------------- tails */
  const tails = new THREE.Group();
  tails.userData.dynamic = true;
  const gold = new THREE.MeshStandardMaterial({ color: 0xd9a441, metalness: 0.5, roughness: 0.45 });

  const makeTail = (len, width, anchorOff, spread, seed) => {
    const NL = 30, NW = 6;
    const seg = len / NL;
    const P = [], O = [];
    for (let i = 0; i <= NL; i++) for (let j = 0; j <= NW; j++) {
      const p = V(knotPos.x - i * seg, knotPos.y, knotPos.z + (j / NW - 0.5) * 0.05);
      P.push(p); O.push(p.clone());
    }
    const id = (i, j) => i * (NW + 1) + j;
    const links = [];
    const widthAt = (i) => width * lerp(0.3, 1, clamp(i / 9));
    for (let i = 0; i <= NL; i++) for (let j = 0; j <= NW; j++) {
      if (i < NL) links.push([id(i, j), id(i + 1, j), seg, 1]);
      if (j < NW) links.push([id(i, j), id(i, j + 1), widthAt(i) / NW, 1]);
      if (i < NL && j < NW) {
        links.push([id(i, j), id(i + 1, j + 1), Math.hypot(seg, widthAt(i) / NW), 0.5]);
        links.push([id(i, j + 1), id(i + 1, j), Math.hypot(seg, widthAt(i) / NW), 0.5]);
      }
      if (i < NL - 1) links.push([id(i, j), id(i + 2, j), seg * 2, 0.16]);
      if (j < NW - 1) links.push([id(i, j), id(i, j + 2), (widthAt(i) / NW) * 2, 0.3]);
    }
    const geo = new THREE.BufferGeometry();
    const pos = new Float32Array(P.length * 3), uv = new Float32Array(P.length * 2);
    const idx = [];
    for (let i = 0; i <= NL; i++) for (let j = 0; j <= NW; j++) uv.set([j / NW, i / NL], id(i, j) * 2);
    for (let i = 0; i < NL; i++) for (let j = 0; j < NW; j++) idx.push(id(i, j), id(i + 1, j), id(i, j + 1), id(i + 1, j), id(i + 1, j + 1), id(i, j + 1));
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    geo.setIndex(idx);
    const m = mesh(geo, mat);
    m.frustumCulled = false;
    tails.add(m);
    // fringe
    const fringe = [];
    const fg = new THREE.CylinderGeometry(0.0022, 0.0011, 1, 4);
    fg.translate(0, 0.5, 0);
    for (let j = 0; j <= NW * 2; j++) {
      const f = mesh(fg, gold, { cast: false });
      tails.add(f); fringe.push(f);
    }
    return { NL, NW, P, O, links, geo, pos, id, anchorOff, spread, seed, fringe };
  };

  const list = [
    makeTail(1.12, 0.2, V(0, 0.02, 0.005), 0.25, 1),
    makeTail(0.86, 0.17, V(-0.01, -0.035, -0.02), -0.35, 7),
  ];

  // spheres the silk must not pass through
  const colliders = [
    [V(-0.27, 1.49, 0), 0.37], [V(0.02, 1.6, 0), 0.38], [V(-0.56, 1.42, 0), 0.29], [V(-0.8, 1.4, 0), 0.14], [V(0.24, 1.86, 0), 0.16],
  ];

  const a = V(), d = V(), anchor = V(), up = V(0, 1, 0);
  let acc = 0, time = 0, started = false;
  const H = 1 / 90;

  function step(bob, wind) {
    time += H;
    for (const t of list) {
      const { NL, NW, P, O } = t;
      for (let i = 0; i <= NL; i++) for (let j = 0; j <= NW; j++) {
        const p = P[t.id(i, j)], o = O[t.id(i, j)];
        const k = i / NL;
        const gust = noise3(p.x * 2.2 + time * 3.1 + t.seed, p.y * 2.5, p.z * 2.5) - 0.5;
        const flap = Math.sin(time * 13 - i * 0.55 + t.seed + j * 0.25);
        const vx = (p.x - o.x) * 0.965, vy = (p.y - o.y) * 0.965, vz = (p.z - o.z) * 0.965;
        o.copy(p);
        p.x += vx - (12 + gust * 9) * wind * H * H;
        p.y += vy + (-3.2 + (flap * 9 + gust * 22) * k + 3.4 * wind) * H * H;
        p.z += vz + (t.spread * 3.2 + Math.cos(time * 8.3 - i * 0.4 + t.seed) * 6 * k + gust * 8 * k) * H * H;
      }
      // pin the first row to the knot
      anchor.copy(knotPos).add(t.anchorOff);
      anchor.y += bob * 0.5;
      for (let j = 0; j <= NW; j++) {
        P[t.id(0, j)].set(anchor.x, anchor.y + (j / NW - 0.5) * 0.02, anchor.z + (j / NW - 0.5) * 0.05);
      }
      for (let it = 0; it < 7; it++) {
        for (const [i1, i2, rest, stiff] of t.links) {
          const p1 = P[i1], p2 = P[i2];
          d.subVectors(p2, p1);
          const L = d.length() || 1e-5;
          const f = ((L - rest) / L) * 0.5 * stiff;
          const pin1 = i1 <= NW, pin2 = i2 <= NW;
          if (!pin1) p1.addScaledVector(d, pin2 ? f * 2 : f);
          if (!pin2) p2.addScaledVector(d, pin1 ? -f * 2 : -f);
        }
        if (it % 3 === 2) {
          for (let i = NW + 1; i < P.length; i++) {
            const p = P[i];
            for (const [c, r] of colliders) {
              const dx = p.x - c.x, dy = p.y - c.y - bob, dz = p.z - c.z;
              const q2 = dx * dx + dy * dy + dz * dz;
              if (q2 < r * r) {
                const s = r / Math.sqrt(q2) - 1;
                p.x += dx * s; p.y += dy * s; p.z += dz * s;
              }
            }
          }
        }
      }
    }
  }

  function update(dt, t, mat4, bob, wind = 1) {
    if (!started) { started = true; for (let i = 0; i < 150; i++) step(0, 1); }
    acc = Math.min(acc + dt, H * 6);
    while (acc >= H) { step(bob, wind); acc -= H; }
    for (const tl of list) {
      tl.P.forEach((p, i) => tl.pos.set([p.x, p.y, p.z], i * 3));
      tl.geo.attributes.position.needsUpdate = true;
      tl.geo.computeVertexNormals();
      tl.fringe.forEach((f, j) => {
        const s = j / 2, j0 = Math.floor(s), j1 = Math.min(tl.NW, j0 + 1), fr = s - j0;
        a.lerpVectors(tl.P[tl.id(tl.NL, j0)], tl.P[tl.id(tl.NL, j1)], fr);
        d.lerpVectors(tl.P[tl.id(tl.NL - 1, j0)], tl.P[tl.id(tl.NL - 1, j1)], fr);
        d.subVectors(a, d).normalize();
        d.y -= 0.25; d.normalize();
        f.position.copy(a);
        f.quaternion.setFromUnitVectors(up, d);
        f.scale.set(1, 0.075, 1);
      });
    }
  }

  return { wrap, tails, update, material: mat };
}
