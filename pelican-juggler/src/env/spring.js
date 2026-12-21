import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, rng, mesh, mergeStatic, merge, paint, canvas, tex, taper, curve } from '../util.js';
import {
  sky, terrain, scrollTerrain, groundMaps, road, pnoise, tree, forest, barkMaterial, foliageTexture, foliageMaterial, softLeaf,
  scatter, tuftGeo, grassMat, rockGeo, fenceGeo, vertexMat, range, wanderer, moveWanderers, SKEW,
} from './common.js';

function flowerTexture(kind) {
  const [c, g] = canvas(128, 256);
  const r = rng(kind.length * 17);
  const stem = (x0, y1, x1) => {
    g.strokeStyle = '#4f7d2b'; g.lineWidth = 5; g.beginPath(); g.moveTo(x0, 256); g.quadraticCurveTo(x0 + r.range(-12, 12), 180, x1, y1); g.stroke();
    g.fillStyle = '#5c8f30'; g.beginPath(); g.ellipse((x0 + x1) / 2 + 9, 200, 17, 5, -0.6, 0, TAU); g.fill();
  };
  const petals = (x, y, n, len, wid, color, squash = 0.62) => {
    for (let i = 0; i < n; i++) {
      const a = (i / n) * TAU;
      g.save(); g.translate(x, y); g.scale(1, squash); g.rotate(a);
      g.fillStyle = color; g.beginPath(); g.ellipse(len * 0.55, 0, len * 0.55, wid, 0, 0, TAU); g.fill();
      g.strokeStyle = 'rgba(0,0,0,0.12)'; g.beginPath(); g.moveTo(4, 0); g.lineTo(len, 0); g.stroke();
      g.restore();
    }
  };
  const dot = (x, y, rad, color, sq = 0.65) => { g.fillStyle = color; g.beginPath(); g.ellipse(x, y, rad, rad * sq, 0, 0, TAU); g.fill(); };
  if (kind === 'daisy') {
    stem(64, 70, 60); petals(60, 70, 18, 46, 7, '#fbfaf4'); dot(60, 70, 14, '#f0b51f'); dot(57, 67, 6, '#ffd94a');
  } else if (kind === 'poppy') {
    stem(64, 78, 68); petals(68, 78, 5, 40, 27, '#e2311d', 0.7); petals(68, 76, 5, 24, 16, '#f4512c', 0.7); dot(68, 76, 11, '#241414');
  } else if (kind === 'buttercup') {
    for (const [x, y] of [[44, 110], [78, 76], [66, 140]]) { stem(64, y, x); petals(x, y, 5, 21, 13, '#ffd51e', 0.75); dot(x, y, 6, '#e59a10'); }
  } else if (kind === 'lavender') {
    for (const [x, top] of [[46, 40], [68, 18], [86, 56]]) {
      stem(64, top + 40, x);
      for (let y = top; y < top + 84; y += 9) for (const s of [-1, 0, 1]) dot(x + s * 6 + r.range(-2, 2), y + r.range(-3, 3), r.range(4, 6.5), r.pick(['#7d5fc4', '#9a7ee0', '#6a4bb0']), 0.9);
    }
  } else {
    stem(64, 84, 66); petals(66, 84, 11, 34, 9, '#3f67d8'); petals(66, 82, 7, 20, 7, '#6f92ef'); dot(66, 82, 8, '#2b2a6e');
  }
  return tex(c);
}

function crossQuad() {
  const a = new THREE.PlaneGeometry(0.5, 1); a.translate(0, 0.5, 0);
  const b = a.clone().rotateY(Math.PI / 2);
  for (const g of [a, b]) { const n = g.attributes.normal; for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, 0.85, 0.5); }
  return merge([a, b]);
}

function house() {
  const g = new THREE.Group();
  const wall = new THREE.MeshStandardMaterial({ color: 0xefe5d2, roughness: 0.9 });
  const roof = new THREE.MeshStandardMaterial({ color: 0xa5442f, roughness: 0.75 });
  const wood = new THREE.MeshStandardMaterial({ color: 0x5a3b28, roughness: 0.8 });
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x33506a, roughness: 0.08, metalness: 0.4 });
  const gable = (w, h, d, rise) => {
    g.add(mesh(new THREE.BoxGeometry(w, h, d), wall, { pos: [0, h / 2, 0], cast: false }));
    const s = new THREE.Shape([new THREE.Vector2(-w / 2, 0), new THREE.Vector2(w / 2, 0), new THREE.Vector2(0, rise)]);
    const tri = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false });
    g.add(mesh(tri, wall, { pos: [0, h, -d / 2], cast: false }));
    const len = Math.hypot(w / 2, rise) + 0.35;
    for (const sgn of [-1, 1]) {
      const slab = mesh(new THREE.BoxGeometry(len, 0.14, d + 0.4), roof, { cast: false });
      slab.position.set(sgn * w / 4 * 1.05, h + rise / 2 + 0.07, 0);
      slab.rotation.z = -sgn * Math.atan2(rise, w / 2);
      g.add(slab);
    }
  };
  gable(3.6, 1.9, 2.4, 1.4);
  g.add(mesh(new THREE.BoxGeometry(0.42, 1.2, 0.42), roof, { pos: [1, 3, 0], cast: false }));
  g.add(mesh(new THREE.BoxGeometry(0.6, 1.1, 0.06), wood, { pos: [0, 0.55, 1.23], cast: false }));
  for (const x of [-1.2, 1.2]) {
    g.add(mesh(new THREE.BoxGeometry(0.62, 0.66, 0.06), wood, { pos: [x, 1.12, 1.22], cast: false }));
    g.add(mesh(new THREE.BoxGeometry(0.5, 0.54, 0.06), glass, { pos: [x, 1.12, 1.24], cast: false }));
    g.add(mesh(new THREE.BoxGeometry(0.04, 0.54, 0.07), wall, { pos: [x, 1.12, 1.25], cast: false }));
    g.add(mesh(new THREE.BoxGeometry(0.66, 0.14, 0.2), wood, { pos: [x, 0.7, 1.32], cast: false }));
  }
  return mergeStatic(g);
}

function windmill() {
  const g = new THREE.Group();
  const stone = new THREE.MeshStandardMaterial({ color: 0xe3dccb, roughness: 0.9 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x5b4334, roughness: 0.8 });
  g.add(mesh(new THREE.CylinderGeometry(0.7, 1.15, 4.2, 16), stone, { pos: [0, 2.1, 0], cast: false }));
  g.add(mesh(new THREE.ConeGeometry(0.95, 1.1, 16), dark, { pos: [0, 4.75, 0], cast: false }));
  const rotor = new THREE.Group();
  rotor.position.set(0, 4.25, 1);
  for (let i = 0; i < 4; i++) {
    const arm = new THREE.Group();
    arm.rotation.z = (i / 4) * TAU;
    arm.add(mesh(new THREE.BoxGeometry(0.08, 3, 0.06), dark, { pos: [0, 1.5, 0], cast: false }));
    for (let k = 0; k < 9; k++) arm.add(mesh(new THREE.BoxGeometry(0.62, 0.035, 0.03), dark, { pos: [0.33, 0.7 + k * 0.28, 0], cast: false }));
    arm.add(mesh(new THREE.PlaneGeometry(0.56, 2.3), new THREE.MeshStandardMaterial({ color: 0xf2ecdd, side: THREE.DoubleSide, roughness: 0.9 }), { pos: [0.33, 1.82, -0.02], cast: false }));
    rotor.add(arm);
  }
  g.add(rotor);
  g.userData.rotor = rotor;
  g.userData.rotor.userData.dynamic = true;
  mergeStatic(g.userData.rotor);
  return mergeStatic(g);
}

function butterfly(color) {
  const [c, g] = canvas(64, 64);
  g.fillStyle = color;
  g.beginPath(); g.ellipse(34, 22, 28, 20, -0.35, 0, TAU); g.fill();
  g.beginPath(); g.ellipse(26, 46, 19, 14, 0.35, 0, TAU); g.fill();
  g.strokeStyle = '#2a1c12'; g.lineWidth = 3;
  g.beginPath(); g.ellipse(34, 22, 27, 19, -0.35, 0, TAU); g.stroke();
  for (const [x, y] of [[48, 16], [44, 28], [34, 50]]) { g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, 3, 0, TAU); g.fill(); }
  g.beginPath(); g.moveTo(2, 32); g.lineTo(48, 14); g.moveTo(2, 34); g.lineTo(34, 48); g.stroke();
  const mat = new THREE.MeshStandardMaterial({ map: tex(c), alphaTest: 0.5, side: THREE.DoubleSide, roughness: 0.7 });
  const b = new THREE.Group();
  const wing = new THREE.PlaneGeometry(0.1, 0.1).rotateX(-Math.PI / 2).translate(0.05, 0, 0);
  const l = new THREE.Mesh(wing, mat), r = new THREE.Mesh(wing, mat);
  r.scale.x = -1;
  b.add(l, r);
  b.add(mesh(new THREE.CapsuleGeometry(0.007, 0.06, 4, 8).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x24170f }), { cast: false }));
  b.userData = { l, r };
  return b;
}

export function createSpring() {
  const group = new THREE.Group();
  const r = rng(1001);
  group.add(sky({ top: 0x2f78c8, mid: 0x7fb6e8, hor: 0xdcebf2, sun: [0.75, 0.2], sunColor: 0xfff0d0, cloud: 0.52, cirrus: 0.35, cloudLit: 0xffffff, cloudDark: 0x9fb4cf, disk: 0 }));

  const height = (x, z) => {
    const near = smooth(-10, -24, z) * (pnoise(x, z, 0.05) - 0.36) * 6;
    const far = smooth(-30, -60, z) * (pnoise(x, z, 0.03) - 0.25) * 9;
    return Math.max(near, -0.4) + Math.max(0, far) - smooth(-1, -6, z) * (1 - smooth(-6, -12, z)) * 0.02;
  };
  const maps = groundMaps('grass');
  const g1 = new THREE.Color(0x4f8a2a), g2 = new THREE.Color(0x8fb83c), g3 = new THREE.Color(0xb9c950), bloom = new THREE.Color(0xf2b6c8), yellow = new THREE.Color(0xf0d13c);
  const ground = terrain({
    z0: -75, height,
    color: (x, y, z, c) => {
      const n = pnoise(x, z, 0.14), m = pnoise(x + 17, z, 0.45);
      c.copy(g1).lerp(g2, clamp((n - 0.38) * 3.4)).lerp(g3, clamp((m - 0.55) * 3));
      if (z < -11) {
        const f = pnoise(x + 41, z * 1.3, 0.3);
        if (f > 0.6) c.lerp(bloom, (f - 0.6) * 3);
        const f2 = pnoise(x + 7, z * 1.6, 0.36);
        if (f2 > 0.63) c.lerp(yellow, (f2 - 0.63) * 4);
      }
    },
    mat: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, ...maps, normalScale: new THREE.Vector2(0.7, 0.7) }),
  });
  group.add(ground);
  const path = road('spring');
  group.add(path.mesh);

  // hazy blue hills on the horizon
  const hills = [
    range({ z: -95, depth: 26, amp: 10, freq: 0.035, seed: 3, ridged: false, colorFn: (x, y, z, c) => c.set(0x6f93a8).lerp(new THREE.Color(0x87a8b4), clamp(y / 9)) }),
    range({ z: -70, depth: 20, amp: 6, freq: 0.05, seed: 9, ridged: false, colorFn: (x, y, z, c) => c.set(0x5d8660).lerp(new THREE.Color(0x86a866), clamp(pnoise(x, z, 0.3) * 2 - 0.5)) }),
  ];
  group.add(...hills);

  // cherry trees
  const protos = [
    tree(11, { colors: ['#ffc9da', '#ffe3ec', '#f9a8c4'], trunk: 0.95, size: 0.44, cards: 8, spread: 0.85 }),
    tree(29, { colors: ['#ffb3cc', '#ffd6e4', '#f48fb4'], trunk: 1.15, size: 0.4, cards: 8 }),
    tree(53, { colors: ['#fff2f5', '#ffd9e6', '#ffc2d6'], trunk: 0.8, size: 0.46, cards: 7, spread: 0.95 }),
  ];
  const blossom = foliageTexture('blossom');
  const spots = [];
  for (let i = 0; i < 30; i++) {
    const near = i < 8;
    const z = near ? -r.range(6.2, 9.2) : -r.range(11, 30);
    const x = near ? -22 + i * 5.6 + r.range(-1.2, 1.2) : r.range(-40, 40);
    spots.push({ proto: i % 3, x, z, y: height(x, z) - 0.04, s: near ? r.range(0.78, 1.05) : r.range(0.8, 1.35), ry: r() * TAU });
  }
  const bark = () => barkMaterial(0x6a4638);
  const leafM = () => softLeaf(foliageMaterial(blossom, { emissive: 0x3a1822, emissiveIntensity: 0.45 }));
  forest(group, protos, spots.slice(0, 8), bark, leafM, { span: 44.8 });
  forest(group, protos, spots.slice(8), bark, leafM, { span: 90 });

  // meadow
  const tuft = tuftGeo(2, { h: 0.19, root: 0x3a6a1c, tip: 0xb4d65c });
  const tall = tuftGeo(5, { h: 0.32, blades: 9, root: 0x356019, tip: 0xc6d672, spread: 0.06 });
  const place = (z0, z1, s0, s1) => (i, rr) => {
    const z = -lerp(z0, z1, rr() ** 1.4);
    const x = rr.range(-22.4, 22.4);
    return { x, z, y: height(x, z) - 0.01, s: rr.range(s0, s1), ry: rr() * TAU };
  };
  scatter(group, tuft, grassMat(), 3400, place(0.95, 10, 0.55, 1.15), { sway: 0.55, seed: 2 });
  scatter(group, tall, grassMat(), 700, place(2.1, 10, 0.7, 1.2), { sway: 0.35, seed: 3 });
  scatter(group, tuft, grassMat(), 520, (i, rr) => ({ z: rr.range(0.95, 3.4), s: rr.range(0.45, 0.8), ry: rr() * TAU }), { sway: 0.5, seed: 4, span: 28 });
  const quad = crossQuad();
  ['daisy', 'poppy', 'buttercup', 'lavender', 'cornflower'].forEach((kind, k) => {
    const map = flowerTexture(kind);
    const m = () => softLeaf(new THREE.MeshStandardMaterial({ map, alphaTest: 0.5, alphaToCoverage: true, side: THREE.DoubleSide, roughness: 0.7, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 0.12 }));
    // drifts of one species, as wild flowers grow
    const centres = Array.from({ length: 12 }, () => [r.range(-22, 22), -r.range(1.2, 8)]);
    scatter(group, quad, m(), 190, (i, rr) => {
      const [cx, cz] = centres[i % centres.length];
      const x = cx + rr.range(-1.2, 1.2), z = Math.min(-0.98, cz + rr.range(-0.9, 0.9));
      return { x, z, y: height(x, z), s: rr.range(0.16, 0.32), ry: rr.range(-0.5, 0.5) };
    }, { sway: 0.5, seed: 20 + k });
    scatter(group, quad, m(), 18, (i, rr) => ({ z: rr.range(1.05, 2.4), s: rr.range(0.13, 0.2), ry: rr.range(-0.5, 0.5) }), { sway: 0.5, seed: 40 + k, span: 28 });
  });
  scatter(group, fenceGeo('picket'), vertexMat(0.8), 28, (i) => ({ x: -22.4 + i * 1.6, z: -3.4, ry: 0 }), { span: 44.8 });
  const stone = new THREE.MeshStandardMaterial({ color: 0x9a958b, roughness: 0.9 });
  scatter(group, rockGeo(2), stone, 70, (i, rr) => {
    const z = i < 50 ? -rr.range(0.95, 6) : rr.range(1, 2.6);
    return { x: rr.range(-22, 22), z, y: 0.01, s: rr.range(0.04, 0.14), ry: rr() * TAU };
  }, { seed: 9 });

  const wander = [];
  const h1 = house(); group.add(h1); wanderer(wander, h1, 3, -24, 90); h1.position.y = 0.1; h1.scale.setScalar(0.85); h1.rotation.y = 0.45;
  const h2 = house(); group.add(h2); wanderer(wander, h2, -34, -44, 120); h2.position.y = height(0, -44) * 0.5; h2.scale.setScalar(0.8); h2.rotation.y = -0.3;
  const mill = windmill(); group.add(mill);
  wanderer(wander, mill, -14, -34, 100, (o, t) => { o.userData.rotor.rotation.z = -t * 0.7; });
  mill.position.y = 0.2; mill.scale.setScalar(0.95);

  const flies = ['#ff9b2f', '#ffe14a', '#6db8ff', '#ff7aa8', '#ffffff', '#ff9b2f', '#ffe14a'].map((c, i) => {
    const b = butterfly(c);
    group.add(b);
    return { b, p: r() * TAU, x: r.range(-3.6, 3.6), y: r.range(0.45, 1.7), z: -r.range(0.9, 3) + (i === 0 ? 3 : 0) };
  });
  // swallows
  const birdMat = new THREE.MeshBasicMaterial({ color: 0x2c3a55, side: THREE.DoubleSide });
  const wingG = new THREE.BufferGeometry().setFromPoints([V(0, 0, 0), V(0.5, 0.05, -0.12), V(0.02, 0, -0.16)]);
  const birds = Array.from({ length: 6 }, (_, i) => {
    const b = new THREE.Group();
    const l = new THREE.Mesh(wingG, birdMat), rr = new THREE.Mesh(wingG, birdMat);
    rr.scale.x = -1;
    b.add(l, rr);
    group.add(b);
    return { b, l, rr, p: i * 1.37 };
  });

  function update(dt, t, dist) {
    scrollTerrain(ground, dist);
    hills.forEach((h) => scrollTerrain(h, dist));
    path.scroll(dist);
    moveWanderers(wander, dist, t);
    for (const f of flies) {
      const { b } = f;
      b.position.set(f.x + Math.sin(t * 0.43 + f.p) * 1.1, f.y + Math.sin(t * 1.7 + f.p * 3) * 0.16 + Math.sin(t * 0.6 + f.p) * 0.25, f.z + Math.cos(t * 0.51 + f.p) * 0.4);
      const a = Math.sin(t * 17 + f.p * 5) * 1.1;
      b.userData.l.rotation.z = a; b.userData.r.rotation.z = -a;
      b.rotation.set(0.35, Math.sin(t * 0.43 + f.p + 1.6) * 1.3, 0);
    }
    birds.forEach((q, i) => {
      q.b.position.set(((q.p * 9 + t * 1.2) % 60) - 45, 7.4 + Math.sin(t * 0.7 + q.p) * 0.6 + (i % 3) * 0.5, -46 - (i % 2) * 5);
      const a = Math.sin(t * 7 + q.p * 4) * 0.6;
      q.l.rotation.z = a; q.rr.rotation.z = -a;
      q.b.rotation.set(0.25, 1.4, 0);
    });
  }

  return {
    id: 'spring', title: 'SPRING BLOSSOM', group, update,
    look: {
      sun: { color: 0xfff1da, int: 2.9 }, hemi: { sky: 0xc4e0ff, ground: 0x6f8a45, int: 1.05 }, rim: { color: 0xffe0ee, int: 1.2 },
      fog: { color: 0xcfe2ee, density: 0.0085 }, exposure: 0.92, lamp: 0.12,
      env: { zenith: 0x4f93d8, horizon: 0xe8f1f6, ground: 0x6f9440, sun: 0xfff4dc, sunPow: 14 },
      accent: { frame: 0x1b9486, trim: 0xf3e6cc, sheen: 0xffa6c4, spark: 0xffc4da },
      bloom: 0.5, flare: 0,
    },
  };
}
