import * as THREE from 'three';
import {
  V, TAU, clamp, lerp, smooth, rng, curve, loftSurface, loftGeo, gridGeo, taper, mesh,
  canvas, tex, pixels, grainCanvas, normalFromHeight, mergeStatic, fbm3, ease,
} from './util.js';
import { FeatherBatch, featherMaterial } from './feathers.js';
import { PLUMAGE } from './pelican.js';

const EYE = V(0.508, 2.472, 0.0855);
const EYE_R = 0.0265;
const JAW = V(0.52, 2.385, 0);

/* Keratin of the bill: pale horn at the face, peach to deep orange-red at the hook. */
function billTexture() {
  const [c, g] = canvas(1024, 256);
  const grd = g.createLinearGradient(0, 0, 1024, 0);
  [[0, '#8e7d76'], [0.14, '#b7a596'], [0.38, '#d9b193'], [0.62, '#e8935c'], [0.83, '#d9683a'], [1, '#a93421']]
    .forEach(([s, col]) => grd.addColorStop(s, col));
  g.fillStyle = grd;
  g.fillRect(0, 0, 1024, 256);
  const r = rng(5);
  // weathered blotches
  for (let i = 0; i < 900; i++) {
    const x = r() * 1024, y = r() * 256;
    g.fillStyle = r() < 0.5 ? `rgba(70,50,45,${r.range(0.03, 0.1)})` : `rgba(255,235,210,${r.range(0.03, 0.12)})`;
    g.beginPath(); g.ellipse(x, y, r.range(4, 26), r.range(1.5, 6), 0, 0, TAU); g.fill();
  }
  // lengthwise growth striations
  for (let i = 0; i < 520; i++) {
    const x = r() * 1024, y = r() * 256;
    g.strokeStyle = r() < 0.55 ? `rgba(80,45,30,${r.range(0.08, 0.26)})` : `rgba(255,240,220,${r.range(0.08, 0.2)})`;
    g.lineWidth = r.range(0.5, 1.6);
    g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x + 30, y + r.range(-3, 3), x + 60, y + r.range(-3, 3), x + r.range(40, 160), y + r.range(-4, 4)); g.stroke();
  }
  // culmen: pale ridge along the top with dark grooves beside it (v = 0 and 1)
  for (const [y0, h, col] of [[0, 16, 'rgba(250,232,205,0.75)'], [240, 16, 'rgba(250,232,205,0.75)'], [22, 3, 'rgba(70,35,25,0.6)'], [231, 3, 'rgba(70,35,25,0.6)']]) {
    g.fillStyle = col; g.fillRect(0, y0, 900, h);
  }
  for (let i = 0; i < 1500; i++) {
    g.fillStyle = `rgba(60,35,30,${r.range(0.1, 0.35)})`;
    g.fillRect(r() * 1024, r() * 256, 1.5, 1.5);
  }
  return c;
}

function irisTexture() {
  const [c, g] = canvas(256, 256);
  const r = rng(12);
  g.fillStyle = '#b9ad86'; g.fillRect(0, 0, 256, 256);
  const grd = g.createRadialGradient(128, 128, 40, 128, 128, 128);
  grd.addColorStop(0, '#a8874a'); grd.addColorStop(0.45, '#d2c79c'); grd.addColorStop(0.8, '#a9ac97'); grd.addColorStop(1, '#2a1c16');
  g.fillStyle = grd; g.beginPath(); g.arc(128, 128, 128, 0, TAU); g.fill();
  for (let i = 0; i < 900; i++) {
    const a = r() * TAU, r0 = r.range(46, 80), r1 = r0 + r.range(14, 48);
    g.strokeStyle = r() < 0.5 ? `rgba(150,125,70,${r.range(0.15, 0.5)})` : `rgba(255,255,240,${r.range(0.15, 0.55)})`;
    g.lineWidth = r.range(0.6, 2);
    g.beginPath(); g.moveTo(128 + Math.cos(a) * r0, 128 + Math.sin(a) * r0); g.lineTo(128 + Math.cos(a) * r1, 128 + Math.sin(a) * r1); g.stroke();
  }
  g.fillStyle = '#060403'; g.beginPath(); g.arc(128, 128, 56, 0, TAU); g.fill();
  g.strokeStyle = 'rgba(40,25,15,0.9)'; g.lineWidth = 9; g.beginPath(); g.arc(128, 128, 121, 0, TAU); g.stroke();
  return tex(c);
}

export function createHead(pivot, neckColor) {
  const grp = new THREE.Group();
  const content = new THREE.Group();
  content.position.copy(pivot).negate();
  grp.add(content);
  const r = rng(101);

  /* ------------------------------------------------ skull */
  const headPath = curve([[0.29, 2.425, 0], [0.4, 2.462, 0], [0.51, 2.455, 0], [0.62, 2.412, 0]]);
  const head = loftSurface(headPath, [0.05, 0.103, 0.124, 0.11, 0.077, 0.052], [0.05, 0.096, 0.107, 0.094, 0.07, 0.052]);
  const skinCol = new THREE.Color(0x96706a), skinDark = new THREE.Color(0x584441);
  const p = V(), n = V(), q = V(), dir = V();
  const bareAmount = (pt) => {
    const d = Math.hypot((pt.x - (EYE.x + 0.018)) / 1.35, pt.y - EYE.y);
    const lore = smooth(0.535, 0.575, pt.x) * smooth(0.08, 0.02, Math.abs(pt.y - 2.425));
    return Math.max(smooth(0.05, 0.035, d), lore);
  };
  const headColor = (u, a, c) => {
    const top = Math.cos(a);
    const n2 = fbm3(u * 16, Math.sin(a) * 6, Math.cos(a) * 6, 3) - 0.5;
    c.copy(PLUMAGE.white);
    if (top > 0.45) c.lerp(PLUMAGE.cream, smooth(0.45, 0.8, top));
    if (top > 0.7 && u > 0.5) c.lerp(PLUMAGE.straw, smooth(0.5, 0.85, u));
    // chestnut wraps the back of the head below a white crown stripe
    if (u < 0.3 + n2 * 0.2 && top > -0.1 && top < 0.86) c.lerp(PLUMAGE.chestnut, smooth(0.32, 0.18, u + n2 * 0.2));
    return c;
  };
  {
    const tmp = V();
    const g = loftGeo(head, 72, 64, {
      color: (u, v, c, pt) => {
        headColor(u, v * TAU, c); c.multiplyScalar(0.8);
        const b = bareAmount(tmp.copy(pt));
        if (b > 0) c.lerp(skinDark, b).lerp(skinCol, b * fbm3(pt.x * 90, pt.y * 90, pt.z * 90, 3));
      },
    });
    const grain = grainCanvas(256, 40, 4, 2.2);
    const nm = normalFromHeight(grain, 2);
    nm.repeat.set(4, 4);
    content.add(mesh(g, new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.6, normalMap: nm, clearcoat: 0.15, sheen: 0.25 })));
  }
  const fb = new FeatherBatch(55);
  const c = new THREE.Color();
  const HR = 52, HA = 70;
  for (let i = 0; i < HR; i++) {
    for (let j = 0; j < HA; j++) {
      const u = clamp((i + r()) / HR, 0.02, 0.985);
      const a = ((j + (i % 2) * 0.5) / HA) * TAU + (r() - 0.5) * 0.08;
      head.point(u, a, p);
      const b = bareAmount(p);
      if (b > 0.25 || r() < b * 2) continue;
      if (u > 0.9 && Math.cos(a) < 0.5) continue;
      head.normal(u, a, n);
      head.point(Math.max(0, u - 0.03), a, dir); head.point(Math.min(1, u + 0.03), a, q);
      dir.sub(q).normalize();
      const lift = r.range(0.04, 0.15);
      dir.multiplyScalar(Math.cos(lift)).addScaledVector(n, Math.sin(lift));
      headColor(u, a, c);
      const len = r.range(0.04, 0.062) * lerp(1.15, 0.6, smooth(0.4, 0.95, u));
      p.addScaledVector(n, 0.0025).addScaledVector(dir, -len * 0.2);
      fb.add('down', p, dir, n, len, len * 0.36, c);
    }
  }
  // wispy crest on the hind crown
  for (let i = 0; i < 70; i++) {
    const u = r.range(0.14, 0.4), a = (r() - 0.5) * 0.7;
    head.point(u, a, p); head.normal(u, a, n);
    c.copy(PLUMAGE.cream).lerp(PLUMAGE.chestnut, r() * 0.45);
    fb.add('down', p, V(-1, r.range(0.15, 0.75), (r() - 0.5) * 0.4), n, r.range(0.06, 0.11), 0.018, c);
  }
  fb.build(content, {
    geo: { down: { curl: 0.14, cup: 0.1, nl: 2, nw: 1 } },
    material: (k) => featherMaterial(k, { rough: 0.62, sheen: 0.25 }),
  });

  /* ------------------------------------------------ eyes */
  const irisTex = irisTexture();
  const irisMat = new THREE.MeshPhysicalMaterial({ map: irisTex, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.02, emissive: 0xffffff, emissiveMap: irisTex, emissiveIntensity: 0.025 });
  const sclera = new THREE.MeshPhysicalMaterial({ color: 0x4a2c25, roughness: 0.2, clearcoat: 1 });
  const cornea = new THREE.MeshPhysicalMaterial({ color: 0x000000, roughness: 0.02, metalness: 0, clearcoat: 1, clearcoatRoughness: 0, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, envMapIntensity: 2.2 });
  const lidMat = new THREE.MeshPhysicalMaterial({ color: 0x7d5a55, roughness: 0.55, clearcoat: 0.2, side: THREE.DoubleSide });
  const ringMat = new THREE.MeshPhysicalMaterial({ color: 0x8e5f58, roughness: 0.5, clearcoat: 0.3 });
  const glint = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.6, 2.6) });

  const eyes = [1, -1].map((s) => {
    const eye = new THREE.Group();
    eye.position.set(EYE.x, EYE.y, EYE.z * s);
    // +Z of the eye group looks outward and a little forward
    eye.rotation.y = s > 0 ? 0.24 : Math.PI - 0.24;
    content.add(eye);
    eye.add(mesh(new THREE.SphereGeometry(EYE_R, 32, 24), sclera));
    const cap = new THREE.SphereGeometry(EYE_R * 1.012, 32, 12, 0, TAU, 0, 0.93);
    // planar-map the iris onto the cap
    const pos = cap.attributes.position, uv = cap.attributes.uv;
    const rr = EYE_R * 1.012 * Math.sin(0.93);
    for (let i = 0; i < pos.count; i++) uv.setXY(i, 0.5 + pos.getX(i) / (2 * rr), 0.5 - pos.getZ(i) / (2 * rr));
    cap.rotateX(Math.PI / 2);
    const look = new THREE.Group();
    look.add(mesh(cap, irisMat));
    eye.add(look);
    eye.add(mesh(new THREE.SphereGeometry(EYE_R * 1.045, 32, 16, 0, TAU, 0, 0.95).rotateX(Math.PI / 2), cornea, { cast: false }));
    // catch-light
    const g = new THREE.Mesh(new THREE.SphereGeometry(EYE_R * 0.09, 8, 8), glint);
    g.position.set(EYE_R * 0.3 * s, EYE_R * 0.34, EYE_R * 0.99);
    eye.add(g);
    const upper = mesh(new THREE.SphereGeometry(EYE_R * 1.11, 32, 12, 0, TAU, 0, Math.PI * 0.5), lidMat, { cast: false });
    const lower = mesh(new THREE.SphereGeometry(EYE_R * 1.09, 32, 12, 0, TAU, Math.PI * 0.5, Math.PI * 0.5), lidMat, { cast: false });
    lower.rotation.x = 0.8;
    eye.add(upper, lower);
    eye.add(mesh(new THREE.TorusGeometry(EYE_R * 1.04, 0.0042, 8, 40), ringMat, { pos: [0, 0, EYE_R * 0.42], cast: false }));
    return { eye, upper, lower, look, g };
  });

  /* ------------------------------------------------ bill */
  const bt = billTexture();
  const billTex = tex(bt, { repeat: true });
  const billNormal = normalFromHeight(bt, 1.4);
  const billMat = new THREE.MeshPhysicalMaterial({
    map: billTex, normalMap: billNormal, normalScale: new THREE.Vector2(0.55, 0.55),
    roughness: 0.42, clearcoat: 0.55, clearcoatRoughness: 0.3, sheen: 0.2, sheenColor: new THREE.Color(0xffd2b0),
  });
  const upperPath = curve([[0.565, 2.425, 0], [0.84, 2.383, 0], [1.12, 2.3, 0], [1.405, 2.172, 0]]);
  const upper = loftSurface(upperPath, [0.063, 0.043, 0.033, 0.028, 0.023], [0.056, 0.041, 0.031, 0.031, 0.018], (u, a, cy) => {
    const cs = Math.cos(a);
    if (cs > 0) return cy * (1 + 0.42 * Math.pow(cs, 14)) - Math.sin(a) ** 8 * 0.006; // culmen ridge
    return cy * 0.34; // flat palate
  });
  content.add(mesh(loftGeo(upper, 80, 40), billMat));
  // hooked nail at the tip
  const nailPath = curve([[1.385, 2.18, 0], [1.428, 2.163, 0], [1.446, 2.132, 0], [1.432, 2.1, 0]]);
  const nailMat = new THREE.MeshPhysicalMaterial({ color: 0xc24a22, roughness: 0.25, clearcoat: 1, clearcoatRoughness: 0.15 });
  content.add(mesh(taper(nailPath, (u) => lerp(0.022, 0.0025, u * u * 0.4 + u * 0.6), { nu: 20, nr: 14 }), nailMat));
  // nostril slit and the dark seam of the gape
  const seam = new THREE.MeshStandardMaterial({ color: 0x3a1f1a, roughness: 0.6 });
  for (const s of [1, -1]) {
    const pts = [];
    for (let i = 0; i <= 20; i++) { const u = i / 20 * 0.97; pts.push(upper.point(u, s * 1.72, V())); }
    content.add(mesh(taper(new THREE.CatmullRomCurve3(pts), 0.0042, { nu: 40, nr: 6 }), seam, { cast: false }));
    const nos = new THREE.CatmullRomCurve3([upper.point(0.09, s * 0.75, V()), upper.point(0.13, s * 0.78, V()), upper.point(0.17, s * 0.82, V())]);
    content.add(mesh(taper(nos, (u) => Math.sin(u * Math.PI) * 0.0055, { nu: 10, nr: 6 }), seam, { cast: false }));
  }

  /* lower jaw: two rami and the pouch slung between them */
  const jaw = new THREE.Group();
  jaw.position.copy(JAW);
  content.add(jaw);
  const jawContent = new THREE.Group();
  jawContent.position.copy(JAW).negate();
  jaw.add(jawContent);
  const rami = [1, -1].map((s) => curve([[0.5, 2.39, 0.063 * s], [0.66, 2.374, 0.054 * s], [0.9, 2.341, 0.035 * s], [1.16, 2.262, 0.024 * s], [1.385, 2.149, 0.006 * s]]));
  for (const ra of rami) jawContent.add(mesh(taper(ra, (u) => lerp(0.02, 0.01, u), { nu: 48, nr: 10 }), billMat));

  const wr = pixels(256, 256, (u, v) => {
    const w = fbm3(u * 5, v * 34 + fbm3(u * 8, v * 6, 2, 3) * 2.2, 0.4, 4) * 0.55 + fbm3(u * 46, v * 46, 1.7, 3) * 0.45;
    const k = clamp((w - 0.5) * 2.4 + 0.5) * 255;
    return [k, k, k];
  });
  const pouchNm = normalFromHeight(wr, 1.6);
  const pouchMap = tex(pixels(256, 256, (u, v) => {
    const vein = Math.abs(fbm3(u * 6, v * 14, 3.1, 4) - 0.5);
    const k = 228 + (fbm3(u * 30, v * 30, 9, 3) - 0.5) * 60 - clamp(1 - vein * 22) * 30;
    return [k, k * 0.96, k * 0.95];
  }));
  const pouchMat = new THREE.MeshPhysicalMaterial({
    vertexColors: true, map: pouchMap, normalMap: pouchNm, normalScale: new THREE.Vector2(0.45, 0.45), roughness: 0.55, clearcoat: 0.2, clearcoatRoughness: 0.45,
    sheen: 0.7, sheenColor: new THREE.Color(0xc98d7c), side: THREE.DoubleSide, emissive: 0x24100a,
  });
  const PU = 48, PV = 28;
  const cBase = new THREE.Color(0xa07468), cTip = new THREE.Color(0xd08a68), cDeep = new THREE.Color(0x6e5a55);
  const pouchGeo = gridGeo(PU, PV, (u, v, out) => out.set(u, v, 0), {
    color: (u, v, out) => { out.copy(cBase).lerp(cDeep, Math.sin(v * Math.PI) * 0.7).lerp(cTip, smooth(0.45, 1, u)); },
  });
  const pouch = mesh(pouchGeo, pouchMat);
  pouch.frustumCulled = false;
  jawContent.add(pouch);

  const top = [V(), V()];
  const ramusAt = (i, x) => { // ramus position by world x
    const ra = rami[i];
    return ra.getPoint(clamp((x - 0.5) / 0.885), top[i]);
  };
  let sagNow = 0, sagVel = 0, lastSag = null;
  function shapePouch(sway, bulge, bulgeAt) {
    const pos = pouchGeo.attributes.position;
    let k = 0;
    for (let i = 0; i <= PU; i++) {
      const u = i / PU;
      const x = lerp(0.405, 1.378, u);
      const onJaw = smooth(0.405, 0.56, x);
      const a = ramusAt(0, x), b = ramusAt(1, x);
      const topY = lerp(2.372, a.y - 0.004, onJaw);
      const half = lerp(0.052, Math.abs(a.z - b.z) / 2, onJaw);
      const base = (0.026 + 0.172 * Math.pow(Math.max(0, Math.sin(Math.PI * Math.pow(u, 0.62))), 1.15)) * (1 - u * 0.22);
      const lump = bulge * Math.exp(-(((u - bulgeAt) / 0.13) ** 2));
      const sag = base * (1 + sway * Math.sin(u * Math.PI)) + lump;
      for (let j = 0; j <= PV; j++, k++) {
        const v = j / PV, a2 = v * Math.PI;
        const s = Math.sin(a2);
        const fold = (Math.sin(v * 44 + u * 7) * 0.0026 + Math.sin(v * 19 - u * 11) * 0.0018) * s * (1 - clamp(lump * 8));
        pos.setXYZ(k,
          x + s * sway * 0.03 * u,
          topY - Math.pow(s, 0.8) * sag + fold,
          Math.cos(a2) * (half + s * (0.012 + lump * 0.55)) + fold);
      }
    }
    pos.needsUpdate = true;
    pouchGeo.computeVertexNormals();
    pouchGeo.computeBoundingSphere();
  }
  shapePouch(0, 0, 0.5);

  /* ------------------------------------------------ bowler hat */
  const hat = buildHat();
  hat.position.set(0.395, 2.583, 0.012);
  hat.rotation.set(0.2, 0.25, 0.2);
  content.add(hat);

  eyes.forEach((e) => { e.eye.userData.dynamic = true; });
  pouch.userData.dynamic = true;
  mergeStatic(jawContent);
  jaw.userData.dynamic = true;
  mergeStatic(hat);
  mergeStatic(content);

  /* ------------------------------------------------ behaviour */
  let winkT = -1, blinkIn = 3, blinkT = -1, idleWink = 7;
  const tip = V();

  function update(s) {
    // the pouch lags behind the pedalling bob like soft skin
    const target = Math.sin(s.crank * 2 - 1.1) * 0.05;
    const dt = Math.min(s.dt, 0.033);
    sagVel += ((target - sagNow) * 160 - sagVel * 7) * dt;
    sagNow += sagVel * dt;
    const key = sagNow + s.pouchBulge * 7 + s.pouchAt * 3;
    if (lastSag === null || Math.abs(key - lastSag) > 1e-4) { shapePouch(sagNow, s.pouchBulge, s.pouchAt); lastSag = key; }
    jaw.rotation.z = -s.jaw * 0.6;

    // lids: a slow blink on both eyes, and a confident wink on the near one
    blinkIn -= s.dt;
    if (blinkIn <= 0 && winkT < 0) { blinkT = 0; blinkIn = 2.5 + Math.random() * 3.5; }
    idleWink -= s.dt;
    if (idleWink <= 0) { wink(); idleWink = 9 + Math.random() * 6; }
    let blink = 0, w = 0;
    if (blinkT >= 0) { blinkT += s.dt; blink = Math.max(0, 1 - Math.abs(blinkT - 0.09) / 0.09); if (blinkT > 0.2) blinkT = -1; }
    if (winkT >= 0) {
      winkT += s.dt;
      w = winkT < 0.14 ? ease(winkT / 0.14) : winkT < 0.55 ? 1 : ease(clamp(1 - (winkT - 0.55) / 0.18));
      if (winkT > 0.75) winkT = -1;
    }
    eyes.forEach((e, i) => {
      const close = Math.max(blink, i === 0 ? w : 0);
      e.upper.rotation.x = lerp(-0.78, 0.82, close);
      e.lower.rotation.x = lerp(0.82, 0.6, i === 0 ? w : 0);
      e.g.visible = close < 0.4;
      e.look.rotation.set(-s.eyeUp * 0.16, 0, 0);
    });
  }
  const wink = () => { winkT = 0; };

  return {
    pivot: grp,
    update,
    wink,
    /** world position inside the open mouth */
    mouth(out) {
      tip.set(0.86, 2.3, 0);
      return content.localToWorld(out.copy(tip));
    },
  };
}

/* ================================================================ hat */
function buildHat() {
  const g = new THREE.Group();
  const felt = grainCanvas(256, 70, 3, 2.4);
  const fn = normalFromHeight(felt, 1.2);
  fn.repeat.set(3, 2);
  const mat = new THREE.MeshPhysicalMaterial({
    color: 0x17130f, roughness: 0.82, sheen: 1, sheenColor: new THREE.Color(0x6a5844), sheenRoughness: 0.35,
    normalMap: fn, normalScale: new THREE.Vector2(0.45, 0.45), side: THREE.DoubleSide,
  });
  const pts = [
    [0.096, 0.004], [0.13, 0.002], [0.146, 0.01], [0.151, 0.02], [0.144, 0.022], [0.136, 0.014], [0.112, 0.011], [0.0965, 0.016],
    [0.095, 0.05], [0.091, 0.078], [0.08, 0.102], [0.061, 0.119], [0.035, 0.128], [0.0001, 0.131],
  ].map((p) => new THREE.Vector2(...p));
  const lathe = new THREE.LatheGeometry(pts, 64);
  const pos = lathe.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), rad = Math.hypot(x, z);
    if (rad > 0.104) {
      const k = (rad - 0.104) / 0.047;
      pos.setY(i, pos.getY(i) + k * 0.03 * Math.pow(Math.abs(z) / rad, 3) - k * 0.008 * Math.pow(Math.abs(x) / rad, 2));
    }
  }
  lathe.computeVertexNormals();
  g.add(mesh(lathe, mat));
  const ribbed = pixels(64, 64, (u, v, x, y) => { const k = y % 5 < 3 ? 255 : 150; return [k, k, k]; });
  const rib = new THREE.MeshPhysicalMaterial({ color: 0x8d1226, roughness: 0.42, sheen: 1, sheenColor: new THREE.Color(0xff8090), map: tex(ribbed) });
  g.add(mesh(new THREE.CylinderGeometry(0.0955, 0.0978, 0.033, 64, 1, true), rib, { pos: [0, 0.033, 0] }));
  const gold = new THREE.MeshPhysicalMaterial({ color: 0xe0ab47, metalness: 1, roughness: 0.2 });
  g.add(mesh(new THREE.TorusGeometry(0.0155, 0.004, 8, 24), gold, { pos: [0.012, 0.034, 0.0975] }));
  // a little jay feather tucked into the band
  const fm = featherMaterial('flight');
  const fb = new FeatherBatch(3);
  fb.add('flight', V(0.0, 0.035, 0.098), V(-0.55, 0.9, 0.1), V(0, 0, 1), 0.14, 0.036, new THREE.Color(0x1f7f8c));
  fb.add('flight', V(0.004, 0.035, 0.099), V(-0.9, 0.55, 0.06), V(0, 0, 1), 0.09, 0.026, new THREE.Color(0xd9a441));
  fb.build(g, { material: () => fm });
  return g;
}
