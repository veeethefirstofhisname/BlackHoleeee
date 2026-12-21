import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, rng, mesh, mergeStatic, merge, paint, canvas, tex, taper, curve, pixels, fbm3 } from '../util.js';
import {
  sky, terrain, scrollTerrain, groundMaps, road, pnoise, tree, forest, barkMaterial, foliageTexture, foliageMaterial, softLeaf,
  scatter, tuftGeo, grassMat, rockGeo, fenceGeo, vertexMat, range, wanderer, moveWanderers, leafPath, clock,
} from './common.js';

const SUN = [-0.2, 0.06];

export function leafSprite() {
  const [c, g] = canvas(128, 128);
  g.translate(64, 64);
  leafPath(g, 54);
  const gr = g.createRadialGradient(0, 0, 4, 0, 0, 62);
  gr.addColorStop(0, '#fff'); gr.addColorStop(1, '#b9b9b9');
  g.fillStyle = gr; g.fill();
  g.strokeStyle = 'rgba(80,40,10,0.6)'; g.lineWidth = 2.4;
  g.beginPath();
  g.moveTo(-62, 0); g.lineTo(52, 0);
  for (const [x, y] of [[-20, 34], [6, 40], [24, 24]]) for (const s of [-1, 1]) { g.moveTo(x - 20, 0); g.lineTo(x, y * s); }
  g.stroke();
  return tex(c);
}

function pumpkin() {
  const g = new THREE.SphereGeometry(1, 48, 24);
  const p = g.attributes.position, col = new Float32Array(p.count * 3);
  const c = new THREE.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const a = Math.atan2(z, x), rib = Math.pow(Math.abs(Math.sin(a * 6)), 0.35);
    const k = lerp(0.86, 1, rib);
    p.setXYZ(i, x * k, y * 0.72 * (1 - Math.pow(Math.abs(y), 6) * 0.22), z * k);
    c.set(0xd96510).multiplyScalar(lerp(0.6, 1.08, rib));
    col.set([c.r, c.g, c.b], i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.computeVertexNormals();
  g.translate(0, 0.68, 0);
  const stem = taper(curve([[0, 1.3, 0], [0.04, 1.55, 0], [0.2, 1.68, 0.02]]), (u) => lerp(0.14, 0.08, u), { nu: 10, nr: 7 });
  paint(stem, 0x6b6a2c);
  return merge([g, stem]);
}

function barn() {
  const g = new THREE.Group();
  const [c, x] = canvas(128, 128);
  x.fillStyle = '#9c2f22'; x.fillRect(0, 0, 128, 128);
  for (let i = 0; i < 128; i += 11) { x.fillStyle = 'rgba(0,0,0,0.35)'; x.fillRect(i, 0, 1.5, 128); x.fillStyle = `rgba(255,190,150,${Math.random() * 0.14})`; x.fillRect(i + 2, 0, 8, 128); }
  const red = new THREE.MeshStandardMaterial({ map: tex(c), roughness: 0.85 });
  const trim = new THREE.MeshStandardMaterial({ color: 0xece0c8, roughness: 0.8 });
  const roof = new THREE.MeshStandardMaterial({ color: 0x3d3a3d, roughness: 0.6, metalness: 0.3 });
  g.add(mesh(new THREE.BoxGeometry(4.2, 2.4, 3), red, { pos: [0, 1.2, 0], cast: false }));
  const s = new THREE.Shape([[-2.1, 0], [2.1, 0], [1.45, 1.05], [0, 1.65], [-1.45, 1.05]].map((p) => new THREE.Vector2(...p)));
  g.add(mesh(new THREE.ExtrudeGeometry(s, { depth: 3, bevelEnabled: false }), red, { pos: [0, 2.4, -1.5], cast: false }));
  for (const [x0, y0, x1, y1] of [[-2.2, 2.35, -1.45, 3.52], [-1.45, 3.52, 0, 4.12], [0, 4.12, 1.45, 3.52], [1.45, 3.52, 2.2, 2.35]]) {
    const len = Math.hypot(x1 - x0, y1 - y0);
    const slab = mesh(new THREE.BoxGeometry(len + 0.1, 0.12, 3.3), roof, { pos: [(x0 + x1) / 2, (y0 + y1) / 2, 0], cast: false });
    slab.rotation.z = Math.atan2(y1 - y0, x1 - x0);
    g.add(slab);
  }
  const bar = (w, h, px, py, rz = 0) => { const m = mesh(new THREE.BoxGeometry(w, h, 0.06), trim, { pos: [px, py, 1.53], cast: false }); m.rotation.z = rz; g.add(m); };
  bar(1.5, 0.09, 0, 1.6); bar(0.09, 1.6, -0.72, 0.8); bar(0.09, 1.6, 0.72, 0.8); bar(0.07, 2.1, 0, 0.8, 0.73); bar(0.07, 2.1, 0, 0.8, -0.73);
  bar(0.7, 0.07, 0, 3.3); bar(0.7, 0.07, 0, 2.75); bar(0.07, 0.62, -0.32, 3.02); bar(0.07, 0.62, 0.32, 3.02);
  const lit = new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 1.6, 0.5) });
  g.add(mesh(new THREE.PlaneGeometry(0.55, 0.48), lit, { pos: [0, 3.02, 1.525], cast: false }));
  for (const x1 of [-1.45, 1.45]) { g.add(mesh(new THREE.PlaneGeometry(0.4, 0.4), lit, { pos: [x1, 1.25, 1.52], cast: false })); bar(0.04, 0.42, x1, 1.25); bar(0.42, 0.04, x1, 1.25); }
  // silo
  const metal = new THREE.MeshStandardMaterial({ color: 0xa9a29a, metalness: 0.6, roughness: 0.45 });
  g.add(mesh(new THREE.CylinderGeometry(0.62, 0.62, 3.4, 24), metal, { pos: [3.05, 1.7, -0.4], cast: false }));
  g.add(mesh(new THREE.SphereGeometry(0.64, 24, 10, 0, TAU, 0, Math.PI / 2), metal, { pos: [3.05, 3.4, -0.4], cast: false }));
  for (let i = 0; i < 7; i++) g.add(mesh(new THREE.TorusGeometry(0.63, 0.018, 6, 32).rotateX(Math.PI / 2), roof, { pos: [3.05, 0.35 + i * 0.5, -0.4], cast: false }));
  return mergeStatic(g);
}

function scarecrow() {
  const g = new THREE.Group();
  const wood = new THREE.MeshStandardMaterial({ color: 0x6b4a2e, roughness: 0.9 });
  const shirt = new THREE.MeshStandardMaterial({ color: 0x3c5d7a, roughness: 0.95 });
  const straw = new THREE.MeshStandardMaterial({ color: 0xd8ae4e, roughness: 0.9 });
  const sack = new THREE.MeshStandardMaterial({ color: 0xc7a474, roughness: 1 });
  g.add(mesh(new THREE.CylinderGeometry(0.035, 0.045, 1.5, 8), wood, { pos: [0, 0.75, 0], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.1, 0.19, 0.6, 12), shirt, { pos: [0, 1.15, 0], cast: false }));
  for (const s of [-1, 1]) {
    const arm = mesh(new THREE.CylinderGeometry(0.05, 0.08, 0.55, 10), shirt, { pos: [s * 0.32, 1.33, 0], cast: false });
    arm.rotation.z = s * 1.45;
    g.add(arm);
    for (let i = 0; i < 14; i++) {
      const b = mesh(new THREE.CylinderGeometry(0.004, 0.006, 0.17, 4), straw, { pos: [s * (0.63 + Math.random() * 0.05), 1.36 + (Math.random() - 0.5) * 0.06, (Math.random() - 0.5) * 0.08], cast: false });
      b.rotation.z = s * (1.3 + (Math.random() - 0.5));
      g.add(b);
    }
  }
  g.add(mesh(new THREE.SphereGeometry(0.15, 18, 14), sack, { pos: [0, 1.6, 0], cast: false }));
  for (const x of [-0.05, 0.05]) g.add(mesh(new THREE.SphereGeometry(0.018, 8, 8), wood, { pos: [x, 1.63, 0.14], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.025, 24), straw, { pos: [0, 1.72, 0], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.11, 0.15, 0.17, 20), straw, { pos: [0, 1.81, 0], cast: false }));
  return mergeStatic(g);
}

export function createAutumn() {
  const group = new THREE.Group();
  const r = rng(3003);
  group.add(sky({ top: 0x2e2c56, mid: 0x9a4a52, hor: 0xffa347, sun: SUN, sunColor: 0xff8a2a, cloud: 0.55, cirrus: 0.55, cloudLit: 0xffa766, cloudDark: 0x5d3552, disk: 9 }));

  const height = (x, z) => {
    const near = smooth(-9, -22, z) * (pnoise(x, z, 0.05) - 0.4) * 5;
    const far = smooth(-26, -52, z) * (pnoise(x, z, 0.03) - 0.22) * 8;
    return Math.max(near, -0.3) + Math.max(0, far);
  };
  const maps = groundMaps('leaf');
  const c1 = new THREE.Color(0x6e5a24), c2 = new THREE.Color(0xb98a2c), c3 = new THREE.Color(0x8c3f18), c4 = new THREE.Color(0x565c22);
  const ground = terrain({
    z0: -70, height,
    color: (x, y, z, c) => {
      c.copy(c1).lerp(c2, clamp((pnoise(x, z, 0.13) - 0.4) * 3.2)).lerp(c3, clamp((pnoise(x + 9, z, 0.4) - 0.55) * 3.5)).lerp(c4, clamp((pnoise(x + 33, z, 0.22) - 0.55) * 3));
    },
    mat: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, ...maps }),
  });
  group.add(ground);
  const tarmac = road('autumn');
  group.add(tarmac.mesh);

  const ridges = [
    range({ z: -98, depth: 26, amp: 10.5, freq: 0.04, seed: 5, ridged: false, colorFn: (x, y, z, c) => c.set(0x5b3552).lerp(new THREE.Color(0x8a4a4e), clamp(y / 9)) }),
    range({ z: -70, depth: 20, amp: 6, freq: 0.06, seed: 12, ridged: false, colorFn: (x, y, z, c) => c.set(0x55291f).lerp(new THREE.Color(0x9a4a1f), clamp(pnoise(x, z, 0.5) * 2.4 - 0.7)) }),
  ];
  group.add(...ridges);

  // a forest of crowns over the distant ridge
  const crown = new THREE.IcosahedronGeometry(1, 2);
  {
    const p = crown.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 0.72 + fbm3(x * 3, y * 3, z * 3, 3) * 0.6;
      p.setXYZ(i, x * k, y * k * 1.25, z * k);
    }
    crown.computeVertexNormals();
  }
  const tones = [0xb5421a, 0xd9781f, 0x8d2616, 0xc99a24, 0x4a4a1e].map((v) => new THREE.Color(v));
  scatter(group, crown, new THREE.MeshStandardMaterial({ roughness: 0.95 }), 620, (i, rr) => {
    const z = -rr.range(24, 58);
    const x = rr.range(-60, 60);
    return { x, z, y: height(x, z) + 0.3, s: rr.range(0.35, 0.8), ry: rr() * TAU, color: rr.pick(tones) };
  }, { span: 120, seed: 31 });

  const protos = [
    tree(71, { colors: ['#d8391c', '#ef5b1f', '#b32416'], trunk: 1.1, size: 0.44, cards: 8 }),
    tree(83, { colors: ['#f08a1d', '#ffab2e', '#dd6414'], trunk: 0.95, size: 0.46, cards: 8, spread: 0.9 }),
    tree(97, { colors: ['#f5b826', '#e8891a', '#c9471a'], trunk: 1.2, size: 0.42, cards: 7 }),
  ];
  const maple = foliageTexture('maple');
  const spots = [];
  for (let i = 0; i < 30; i++) {
    const near = i < 8;
    const z = near ? -r.range(6, 9) : -r.range(10.5, 26);
    const x = near ? -20 + i * 5.6 + r.range(-1.2, 1.2) : r.range(-40, 40);
    spots.push({ proto: i % 3, x, z, y: height(x, z) - 0.04, s: near ? r.range(0.8, 1.1) : r.range(0.75, 1.25), ry: r() * TAU });
  }
  const bark = () => barkMaterial(0x513526);
  const leafM = () => softLeaf(foliageMaterial(maple, { emissive: 0x3a0f02, emissiveIntensity: 0.55 }));
  forest(group, protos, spots.slice(0, 8), bark, leafM, { span: 44.8 });
  forest(group, protos, spots.slice(8), bark, leafM, { span: 90 });

  // fallen leaves
  const sprite = leafSprite();
  const flat = new THREE.PlaneGeometry(1, 1, 3, 3);
  {
    const p = flat.attributes.position;
    for (let i = 0; i < p.count; i++) p.setZ(i, (p.getX(i) ** 2 + p.getY(i) ** 2) * 0.35);
    flat.computeVertexNormals();
  }
  flat.rotateX(-Math.PI / 2);
  const leafCols = [0xc4471a, 0xe58a1f, 0xa32a15, 0xdfa628, 0x8a4418, 0x6d3a14].map((v) => new THREE.Color(v));
  const litter = () => new THREE.MeshStandardMaterial({ map: sprite, alphaTest: 0.45, alphaToCoverage: true, side: THREE.DoubleSide, roughness: 0.8 });
  scatter(group, flat, litter(), 3200, (i, rr) => {
    const z = -lerp(0.8, 9, rr() ** 1.5), x = rr.range(-22, 22);
    return { x, z, y: height(x, z) + rr.range(0.008, 0.05), s: rr.range(0.08, 0.15), ry: rr() * TAU, rx: rr.range(-0.3, 0.3), rz: rr.range(-0.3, 0.3), color: rr.pick(leafCols) };
  }, { seed: 33 });
  scatter(group, flat, litter(), 420, (i, rr) => ({ z: rr.range(0.82, 3.6), y: rr.range(0.012, 0.04), s: rr.range(0.08, 0.14), ry: rr() * TAU, color: rr.pick(leafCols) }), { seed: 34, span: 28 });

  const tuft = tuftGeo(8, { h: 0.22, root: 0x5a4416, tip: 0xe5b550 });
  const place = (z0, z1, s0, s1) => (i, rr) => {
    const z = -lerp(z0, z1, rr() ** 1.3), x = rr.range(-22.4, 22.4);
    return { x, z, y: height(x, z) - 0.01, s: rr.range(s0, s1), ry: rr() * TAU };
  };
  scatter(group, tuft, grassMat(), 1700, place(1, 10, 0.5, 1.15), { sway: 0.55, seed: 35 });
  scatter(group, tuft, grassMat(), 220, (i, rr) => ({ z: rr.range(1.05, 3.4), s: rr.range(0.4, 0.75), ry: rr() * TAU }), { sway: 0.5, seed: 36, span: 28 });
  scatter(group, fenceGeo('rail'), vertexMat(0.9), 28, (i) => ({ x: -22.4 + i * 1.6, z: -3.1 }), { span: 44.8 });

  const pk = pumpkin();
  scatter(group, pk, vertexMat(0.45), 38, (i, rr) => {
    const c = Math.floor(i / 5);
    const x = -21 + c * 5.5 + rr.range(-0.7, 0.7), z = -(1.5 + (c % 3) * 0.7) + rr.range(-0.3, 0.3);
    return { x, z, y: height(x, z) - 0.01, s: rr.range(0.08, 0.2), ry: rr() * TAU };
  }, { seed: 37, span: 44 });
  const straw = tex(pixels(128, 128, (u, v) => {
    const k = fbm3(u * 6, v * 70, 1, 3);
    return [190 + k * 90, 150 + k * 90, 60 + k * 60];
  }), { repeat: true });
  const bale = new THREE.CylinderGeometry(0.42, 0.42, 0.55, 32, 1).rotateX(Math.PI / 2).translate(0, 0.42, 0);
  const [ec, eg] = canvas(256, 256);
  eg.fillStyle = '#b98f3c'; eg.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 2600; i++) {
    // rolled straw: short strokes following a spiral
    const t = r(), ang = t * 62 + r.range(-0.2, 0.2), rad = t * 124 + r.range(-3, 3);
    eg.strokeStyle = r.pick(['#f1d27c', '#8a6420', '#d9ac4c', '#6e4e16']); eg.lineWidth = r.range(1, 2.4);
    eg.beginPath(); eg.arc(128, 128, Math.max(1, rad), ang, ang + 0.2); eg.stroke();
  }
  const hay = new THREE.MeshStandardMaterial({ map: straw, color: 0xc9a352, roughness: 0.95 });
  const hayEnd = new THREE.MeshStandardMaterial({ map: tex(ec), color: 0xd0b070, roughness: 0.95 });
  scatter(group, bale, hay, 9, (i, rr) => {
    const x = -20 + i * 4.9 + rr.range(-1, 1), z = -rr.range(5.6, 8.8);
    return { x, z, y: height(x, z), s: rr.range(0.85, 1.1), ry: rr.range(0.85, 1.35) };
  }, { seed: 38, span: 44.1 });
  const baleMesh = group.children.at(-1);
  hayEnd.onBeforeCompile = baleMesh.material.onBeforeCompile;
  hayEnd.customProgramCacheKey = baleMesh.material.customProgramCacheKey;
  baleMesh.material = [baleMesh.material, hayEnd, hayEnd];
  const stem = new THREE.CylinderGeometry(0.25, 0.32, 1, 10).translate(0, 0.5, 0);
  const cap = new THREE.SphereGeometry(0.72, 20, 10, 0, TAU, 0, Math.PI / 2).scale(1, 0.75, 1).translate(0, 0.85, 0);
  const dots = [];
  for (let i = 0; i < 9; i++) {
    const a = i * 2.4, e = 0.35 + (i % 3) * 0.33;
    dots.push(paint(new THREE.SphereGeometry(0.085, 8, 6).translate(Math.cos(a) * Math.sin(e) * 0.71, 0.85 + Math.cos(e) * 0.54, Math.sin(a) * Math.sin(e) * 0.71), 0xf6f0e0));
  }
  scatter(group, merge([paint(stem, 0xe9dfc8), paint(cap, 0xb92c17), ...dots]), vertexMat(0.5), 40, (i, rr) => {
    const c = Math.floor(i / 4);
    const front = c % 4 === 3;
    const x = -21 + c * 4.4 + rr.range(-0.3, 0.3), z = front ? rr.range(1.1, 1.9) : -rr.range(1.1, 2.7) ;
    return { x, z, y: 0, s: rr.range(0.045, 0.1), rz: rr.range(-0.2, 0.2) };
  }, { seed: 39, span: 44 });
  scatter(group, rockGeo(4), new THREE.MeshStandardMaterial({ color: 0x6b5d52, roughness: 0.9 }), 40, (i, rr) => ({ z: -rr.range(1, 6), y: 0.01, s: rr.range(0.04, 0.16), ry: rr() * TAU }), { seed: 40 });

  const wander = [];
  const b = barn(); group.add(b); wanderer(wander, b, 4, -27, 96); b.position.y = 0; b.scale.setScalar(0.92); b.rotation.y = 0.4;
  const sc = scarecrow(); group.add(sc); wanderer(wander, sc, 17, -4.2, 44.8, (o, t) => { o.rotation.z = Math.sin(t * 1.3) * 0.02; });

  // geese in V formation
  const goose = new THREE.MeshBasicMaterial({ color: 0x2b1a22, side: THREE.DoubleSide });
  const wg = new THREE.BufferGeometry().setFromPoints([V(0, 0, 0.09), V(0.55, 0.02, -0.08), V(0, 0, -0.08)]);
  const flock = new THREE.Group();
  group.add(flock);
  const geese = Array.from({ length: 11 }, (_, i) => {
    const q = new THREE.Group();
    q.add(new THREE.Mesh(new THREE.CapsuleGeometry(0.06, 0.34, 4, 8).rotateX(Math.PI / 2), goose));
    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.03, 0.28, 6).rotateX(Math.PI / 2), goose);
    neck.position.z = 0.32;
    q.add(neck);
    const l = new THREE.Mesh(wg, goose), rr = new THREE.Mesh(wg, goose);
    rr.scale.x = -1;
    q.add(l, rr);
    const k = Math.ceil(i / 2), s = i % 2 ? 1 : -1;
    q.position.set(-k * 0.95, s * k * 0.28, s * k * 0.5);
    q.rotation.y = Math.PI / 2;
    flock.add(q);
    return { l, rr, p: i * 0.6 };
  });

  // drifting valley mist
  const mistTex = tex(pixels(512, 128, (u, v) => {
    const n = fbm3(Math.cos(u * TAU) * 3, Math.sin(u * TAU) * 3, v * 3, 5);
    const k = clamp((n - 0.36) * 2.4) * Math.pow(Math.sin(v * Math.PI), 2) * 255;
    return [255, 255, 255, k];
  }), { repeat: true });
  const mists = [[-16, 1.1, 2.6, 0.3], [-36, 2.4, 4.5, 0.42], [-60, 3.2, 6, 0.5]].map(([z, y, h, o]) => {
    const map = mistTex.clone();
    map.repeat.set(2, 1);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(190, h), new THREE.MeshBasicMaterial({ map, color: 0xf2a878, transparent: true, opacity: o, depthWrite: false }));
    m.position.set(z * 0.325, y, z);
    group.add(m);
    return { m, map, w: 95 };
  });

  function update(dt, t, dist) {
    scrollTerrain(ground, dist);
    ridges.forEach((h) => scrollTerrain(h, dist));
    tarmac.scroll(dist);
    moveWanderers(wander, dist, t);
    flock.position.set(12 - ((t * 0.55 + 14) % 52), 6 + Math.sin(t * 0.3) * 0.3, -36);
    for (const g of geese) {
      const a = Math.sin(t * 5.2 - g.p) * 0.55;
      g.l.rotation.z = a; g.rr.rotation.z = -a;
    }
    mists.forEach((m, i) => { m.map.offset.x = (dist + t * (0.3 + i * 0.1)) / m.w; });
  }

  const sunDir = V(Math.sin(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1]), -Math.cos(SUN[0]) * Math.cos(SUN[1]));
  return {
    id: 'autumn', title: 'AMBER AUTUMN SUNSET', group, update,
    look: {
      sun: { color: 0xffb066, int: 3.0 }, hemi: { sky: 0xb08ab0, ground: 0x7a3f1c, int: 1.05 }, rim: { color: 0xff7a2a, int: 3.4 },
      fog: { color: 0xc8775a, density: 0.0105 }, exposure: 0.98, lamp: 0.4,
      env: { zenith: 0x4a3a6e, horizon: 0xffa850, ground: 0x6b3616, sun: 0xff9a3a, sunPow: 26 },
      accent: { frame: 0x0f5f64, trim: 0xf0d6a4, sheen: 0xff8a3a, spark: 0xffb45a },
      bloom: 0.72, flare: 0.8, sunDir,
    },
  };
}
