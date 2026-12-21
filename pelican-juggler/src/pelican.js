import * as THREE from 'three';
import {
  V, TAU, clamp, lerp, smooth, rng, curve, loftSurface, loftGeo, gridGeo, taper, mesh, merge, paint,
  ik2, basis, mergeStatic, canvas, tex, pixels, grainCanvas, normalFromHeight, fbm3,
} from './util.js';
import { FeatherBatch, featherMaterial, featherGeo } from './feathers.js';
import { createScarf } from './scarf.js';
import { createHead } from './head.js';

/* Plumage of an adult brown pelican in breeding colour. */
export const PLUMAGE = {
  silver: new THREE.Color(0xaaa49a),
  grey: new THREE.Color(0x7c746a),
  brown: new THREE.Color(0x5b5047),
  dark: new THREE.Color(0x2b241f),
  belly: new THREE.Color(0x241d19),
  cream: new THREE.Color(0xf4ead0),
  white: new THREE.Color(0xf1ede2),
  straw: new THREE.Color(0xe6cd84),
  chestnut: new THREE.Color(0x5c2a17),
  primary: new THREE.Color(0x26211d),
};

const PIVOT_NECK = V(0.12, 1.72, 0);
const PIVOT_HEAD = V(0.36, 2.42, 0);
const HIP = [V(-0.27, 1.27, 0.17), V(-0.27, 1.27, -0.17)];
const SHOULDER = [V(0.02, 1.76, 0.26), V(0.02, 1.76, -0.26)];
export const WING = { humerus: 0.44, ulna: 0.52, hand: 0.2 };

const under = () => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.85 });

export function createPelican() {
  const root = new THREE.Group();
  const r = rng(77);

  /* ------------------------------------------------------------ body */
  const bodyGroup = new THREE.Group();
  root.add(bodyGroup);
  const bodyPath = curve([[-0.93, 1.37, 0], [-0.62, 1.39, 0], [-0.27, 1.47, 0], [0.06, 1.59, 0], [0.31, 1.68, 0]]);
  const body = loftSurface(
    bodyPath,
    [0.028, 0.12, 0.235, 0.31, 0.345, 0.315, 0.225, 0.04],
    [0.055, 0.13, 0.225, 0.29, 0.315, 0.285, 0.2, 0.04],
  );

  const coatEdge = (u) => {
    if (u < 0.6) return lerp(-0.42, 0.12, smooth(0.41, 0.6, u));
    if (u < 0.77) return lerp(0.12, 0.3, smooth(0.6, 0.77, u));
    return lerp(0.3, -0.32, smooth(0.77, 0.94, u));
  };
  const inCoat = (u, a, pad = 0) => u > 0.41 + pad && u < 0.93 - pad && Math.cos(a) < coatEdge(u) - pad;

  const bodyColor = (u, a, c) => {
    const top = Math.cos(a);
    const n = fbm3(u * 9, Math.sin(a) * 4, Math.cos(a) * 4, 3);
    if (top > 0.3) c.copy(PLUMAGE.grey).lerp(PLUMAGE.silver, clamp((n - 0.42) * 4));
    else if (top > -0.3) c.copy(PLUMAGE.brown).lerp(PLUMAGE.grey, clamp((top + 0.3) / 0.6 + (n - 0.5) * 2));
    else c.copy(PLUMAGE.belly).lerp(PLUMAGE.brown, clamp((top + 0.75) * 0.9));
    if (u > 0.9 && top < 0.2) c.lerp(PLUMAGE.brown, 0.6);
    return c;
  };

  bodyGroup.add(mesh(loftGeo(body, 90, 72, {
    color: (u, v, c) => { bodyColor(u, v * TAU, c); c.multiplyScalar(0.55); },
  }), under()));

  // contour feathers, shingled from tail to breast
  const fb = new FeatherBatch(3);
  const p = V(), n = V(), q = V(), dir = V(), c = new THREE.Color();
  const tailward = (u, a, out) => {
    body.point(u - 0.012, a, out); body.point(u + 0.012, a, q);
    return out.sub(q).normalize();
  };
  const addBody = (kind, u, a, len, wid, lift, color, off = 0.006) => {
    body.point(u, a, p); body.normal(u, a, n); tailward(u, a, dir);
    dir.y -= 0.12; dir.normalize();
    dir.multiplyScalar(Math.cos(lift)).addScaledVector(n, Math.sin(lift));
    p.addScaledVector(n, off).addScaledVector(dir, -len * 0.22);
    fb.add(kind, p, dir, n, len, wid, color);
  };
  const ROWS = 46, AROUND = 58;
  for (let i = 0; i < ROWS; i++) {
    const u0 = 0.05 + (i / (ROWS - 1)) * 0.925;
    for (let j = 0; j < AROUND; j++) {
      const u = u0 + (r() - 0.5) * 0.014;
      const a = ((j + (i % 2) * 0.5) / AROUND) * TAU + (r() - 0.5) * 0.06 - Math.PI;
      if (inCoat(u, a, 0.004)) continue;
      bodyColor(u, a, c);
      const breast = smooth(0.72, 0.95, u);
      const len = lerp(0.17, 0.075, breast) * r.range(0.85, 1.15);
      const streak = Math.cos(a) > 0.25 && r() < 0.3;
      if (streak) c.lerp(PLUMAGE.silver, 0.6);
      addBody(streak ? 'lance' : 'contour', u, a, len, len * r.range(0.38, 0.5), r.range(0.08, 0.2), c);
    }
  }
  // long silver scapular plumes over the back
  for (let i = 0; i < 230; i++) {
    const u = r.range(0.14, 0.82), a = (r() - 0.5) * 1.9;
    c.copy(PLUMAGE.silver).lerp(PLUMAGE.grey, r() * 0.8);
    const len = r.range(0.17, 0.3);
    addBody('lance', u, a, len, len * r.range(0.16, 0.23), r.range(0.14, 0.25), c, 0.018);
  }
  // tail fan
  for (let i = 0; i < 26; i++) {
    const s = (i / 25) * 2 - 1;
    p.set(-0.72 - r() * 0.04, 1.4 + (1 - Math.abs(s)) * 0.035 + r() * 0.015, s * 0.11);
    dir.set(-1, -0.2 - Math.abs(s) * 0.05, s * 0.34);
    c.copy(PLUMAGE.silver).lerp(PLUMAGE.brown, r() * 0.7);
    fb.add('flight', p, dir, V(0.1, 1, 0), r.range(0.36, 0.46), 0.085, c);
  }
  fb.build(bodyGroup);

  /* ------------------------------------------------------------ waistcoat */
  const herring = pixels(128, 128, (u, v, x, y) => {
    const band = Math.floor(x / 8) % 2 ? 1 : -1;
    const tw = ((x * band + y) % 6 + 6) % 6 < 3 ? 1 : 0.72;
    const nz = 0.85 + Math.random() * 0.3;
    const k = 205 * tw * nz;
    return [k, k, k];
  });
  const weave = tex(herring, { repeat: true });
  weave.repeat.set(7, 9);
  const coatMat = new THREE.MeshPhysicalMaterial({
    color: 0x2b3350, map: weave, roughness: 0.78, sheen: 0.7, sheenColor: new THREE.Color(0x6d7bb0), sheenRoughness: 0.4,
    side: THREE.DoubleSide, normalMap: normalFromHeight(herring, 0.8), normalScale: new THREE.Vector2(0.5, 0.5),
  });
  coatMat.normalMap.repeat.set(7, 9);
  const gold = new THREE.MeshPhysicalMaterial({ color: 0xe0ab47, metalness: 1, roughness: 0.22, clearcoat: 0.6 });
  const coatPoint = (u, a, off, out) => {
    body.point(u, a, out); body.normal(u, a, n);
    const fold = (fbm3(u * 22, a * 3.5, 1.3, 3) - 0.5) * 0.014;
    return out.addScaledVector(n, off + fold);
  };
  for (const s of [1, -1]) {
    const g = gridGeo(46, 30, (u, v, out) => {
      const uu = lerp(0.41, 0.93, u);
      const a0 = Math.acos(clamp(coatEdge(uu), -1, 1));
      coatPoint(uu, s * lerp(a0, Math.PI + 0.01, v), 0.036, out);
    }, { flip: s < 0 });
    bodyGroup.add(mesh(g, coatMat));
    // gold piping on the neckline and hems
    const edgeLine = (fn) => {
      const pts = [];
      for (let i = 0; i <= 30; i++) { const [u, a] = fn(i / 30); pts.push(coatPoint(u, s * a, 0.04, V())); }
      return new THREE.CatmullRomCurve3(pts);
    };
    const a0 = (u) => Math.acos(clamp(coatEdge(u), -1, 1));
    for (const line of [
      edgeLine((t) => { const u = lerp(0.41, 0.93, t); return [u, a0(u)]; }),
      edgeLine((t) => [0.412, lerp(a0(0.412), Math.PI, t)]),
      edgeLine((t) => [0.928, lerp(a0(0.928), Math.PI, t)]),
    ]) bodyGroup.add(mesh(taper(line, 0.0085, { nu: 60, nr: 7 }), gold));
  }
  // double row of gold buttons
  const buttonGeo = (() => {
    const pts = [[0.0001, 0.011], [0.012, 0.0105], [0.019, 0.007], [0.022, 0.01], [0.027, 0.009], [0.029, 0.003], [0.027, -0.004]];
    return new THREE.LatheGeometry(pts.map((q2) => new THREE.Vector2(...q2)).reverse(), 20);
  })();
  const putButton = (u, a) => {
    const b = mesh(buttonGeo, gold);
    body.normal(u, a, n);
    coatPoint(u, a, 0.047, b.position);
    b.quaternion.setFromUnitVectors(V(0, 1, 0), n);
    bodyGroup.add(b);
    return b.position.clone();
  };
  const buttons = [];
  for (let i = 0; i < 4; i++) {
    const u = 0.575 + i * 0.09;
    buttons.push(putButton(u, 0.6 * Math.PI));
    putButton(u + 0.008, 0.8 * Math.PI);
  }
  // watch pocket + chain
  const pocketA = 0.56 * Math.PI;
  const welt = new THREE.CatmullRomCurve3([0, 0.5, 1].map((t) => coatPoint(lerp(0.47, 0.545, t), pocketA + t * 0.06, 0.042, V())));
  bodyGroup.add(mesh(taper(welt, 0.0075, { nu: 16, nr: 6 }), coatMat));
  const chainStart = buttons[1], chainEnd = welt.getPoint(0.6);
  const link = new THREE.TorusGeometry(0.0095, 0.0024, 6, 12);
  for (let i = 0; i <= 24; i++) {
    const t = i / 24;
    const m = mesh(link, gold);
    m.position.lerpVectors(chainStart, chainEnd, t);
    m.position.y -= Math.sin(t * Math.PI) * 0.075;
    m.position.z += Math.sin(t * Math.PI) * 0.028 + 0.004;
    m.rotation.set(i % 2 ? Math.PI / 2 : 0, 0.3, 0.7 - t * 1.2);
    bodyGroup.add(m);
  }

  mergeStatic(bodyGroup);

  /* ------------------------------------------------------------ neck */
  const neckPivot = new THREE.Group();
  neckPivot.position.copy(PIVOT_NECK);
  bodyGroup.add(neckPivot);
  const neckContent = new THREE.Group();
  neckContent.position.copy(PIVOT_NECK).negate();
  neckPivot.add(neckContent);

  const neckPath = curve([[0.08, 1.66, 0], [0.28, 1.87, 0], [0.265, 2.09, 0], [0.29, 2.28, 0], [0.4, 2.43, 0]]);
  const neck = loftSurface(neckPath, [0.21, 0.158, 0.118, 0.1, 0.098, 0.098], [0.19, 0.142, 0.106, 0.092, 0.09, 0.092]);
  const neckColor = (u, a, c2) => {
    const back = Math.cos(a);
    const n2 = fbm3(u * 14, Math.sin(a) * 5, Math.cos(a) * 5, 3) - 0.5;
    if (back > 0.34 + n2 * 0.25) c2.copy(PLUMAGE.chestnut).lerp(PLUMAGE.dark, clamp((back - 0.75) * 2.2 + n2));
    else c2.copy(PLUMAGE.white);
    if (u > 0.08 && u < 0.3 && back < -0.45) c2.lerp(PLUMAGE.straw, smooth(-0.45, -0.85, back) * 0.9);
    if (u < 0.2) {
      const k = smooth(0.2, 0.02, u + n2 * 0.15);
      c2.lerp(back > 0 ? PLUMAGE.grey : PLUMAGE.brown, k);
    }
    return c2;
  };

  const swallow = { uAt: { value: -1 }, uAmp: { value: 0 } };
  const bulgeShader = (mat) => {
    const prev = mat.onBeforeCompile;
    mat.onBeforeCompile = (s, renderer) => {
      prev?.(s, renderer);
      s.uniforms.uAt = swallow.uAt; s.uniforms.uAmp = swallow.uAmp;
      s.vertexShader = 'attribute vec4 aNeck; uniform float uAt, uAmp;\n' + s.vertexShader.replace(
        '#include <project_vertex>',
        `vec4 mvPosition = vec4(transformed, 1.0);
         #ifdef USE_INSTANCING
           mvPosition = instanceMatrix * mvPosition;
         #endif
         mvPosition.xyz += aNeck.xyz * uAmp * exp(-pow((aNeck.w - uAt) / 0.09, 2.0));
         mvPosition = modelViewMatrix * mvPosition;
         gl_Position = projectionMatrix * mvPosition;`,
      );
    };
    const key = mat.customProgramCacheKey?.() || '';
    mat.customProgramCacheKey = () => key + 'neck';
    return mat;
  };

  {
    const g = loftGeo(neck, 60, 40, { color: (u, v, c2) => { neckColor(u, v * TAU, c2); c2.multiplyScalar(0.78); } });
    const aN = new Float32Array(g.attributes.position.count * 4);
    for (let i = 0; i <= 60; i++) for (let j = 0; j <= 40; j++) {
      const k = i * 41 + j;
      neck.normal(i / 60, (j / 40) * TAU, n);
      aN.set([n.x, n.y, n.z, i / 60], k * 4);
    }
    g.setAttribute('aNeck', new THREE.BufferAttribute(aN, 4));
    neckContent.add(mesh(g, bulgeShader(under())));
  }
  const nb = new FeatherBatch(8);
  const NR = 74, NA = 62;
  for (let i = 0; i < NR; i++) {
    for (let j = 0; j < NA; j++) {
      const u = clamp((i + r() * 0.9) / NR);
      const a = ((j + (i % 2) * 0.5) / NA) * TAU + (r() - 0.5) * 0.08;
      neck.point(u, a, p); neck.normal(u, a, n);
      neck.point(Math.max(0, u - 0.02), a, dir); neck.point(Math.min(1, u + 0.02), a, q);
      dir.sub(q).normalize();
      const lift = r.range(0.05, 0.18) + (Math.cos(a) > 0.6 ? 0.08 : 0);
      dir.multiplyScalar(Math.cos(lift)).addScaledVector(n, Math.sin(lift));
      neckColor(u, a, c);
      const len = r.range(0.062, 0.095) * (u < 0.15 ? 1.35 : 1);
      p.addScaledVector(n, 0.003).addScaledVector(dir, -len * 0.2);
      nb.add('down', p, dir, n, len, len * 0.36, c, [n.x, n.y, n.z, u]);
    }
  }
  nb.build(neckContent, {
    geo: { down: { curl: 0.12, cup: 0.1, nl: 2, nw: 1 } },
    material: (k) => bulgeShader(featherMaterial(k, { rough: 0.64, sheen: 0.25 })),
    attr: (g, list) => {
      const a = new Float32Array(list.length * 4);
      // the bulge is applied after the instance matrix, so directions are in neck space
      list.forEach((f, i) => a.set(f.extra, i * 4));
      g.setAttribute('aNeck', new THREE.InstancedBufferAttribute(a, 4));
    },
  });

  /* ------------------------------------------------------------ head */
  const head = createHead(PIVOT_HEAD, neckColor);
  head.pivot.position.copy(PIVOT_HEAD);
  neckContent.add(head.pivot);

  /* ------------------------------------------------------------ wings */
  const skin = new THREE.MeshStandardMaterial({ color: 0x4c443b, roughness: 0.9 });
  const wings = [0, 1].map((side) => buildWing(side, skin));
  wings.forEach((w) => root.add(w.group));

  /* ------------------------------------------------------------ legs */
  const legs = [0, 1].map((side) => buildLeg(side));
  legs.forEach((l) => root.add(l.group));

  /* ------------------------------------------------------------ scarf */
  const scarf = createScarf(neckPath);
  neckContent.add(scarf.wrap);
  root.add(scarf.tails);

  /* ------------------------------------------------------------ animation */
  const anchor = V(), gazeL = V();
  let gazeY = 0, gazeP = 0;

  function update(s) {
    const bob = Math.cos(s.crank * 2) * 0.014;
    bodyGroup.position.set(0, bob, 0);
    bodyGroup.rotation.z = Math.sin(s.crank * 2) * 0.008;
    // birds hold their head still while the body moves
    neckPivot.position.copy(PIVOT_NECK);
    neckPivot.position.y -= bob * 0.55;
    neckPivot.rotation.z = Math.sin(s.crank * 2 + 0.7) * 0.012 + s.headTip * 0.14;

    // gaze follows the highest ball
    gazeL.copy(s.gaze).sub(PIVOT_HEAD);
    const k = 1 - Math.exp(-s.dt * 6);
    gazeP += (clamp(Math.atan2(gazeL.y, Math.abs(gazeL.x) + 1.1) * 0.24, -0.08, 0.2) - gazeP) * k;
    gazeY += (clamp(Math.atan2(gazeL.z, gazeL.x + 0.8) * -0.16, -0.14, 0.14) - gazeY) * k;
    head.pivot.rotation.set(0, gazeY, gazeP + s.headTip * 0.38);

    swallow.uAt.value = s.neckBulgeAt;
    swallow.uAmp.value = s.neckBulge;
    head.update(s);

    wings.forEach((w, i) => w.update(s.hands[i], s.dt, bob));
    legs.forEach((l, i) => l.update(s.crank + (i ? Math.PI : 0), s.pedal(i), bob));

    root.updateMatrixWorld(true);
    neckPath.getPoint(0.2, anchor);
    scarf.update(s.dt, s.t, neckContent.matrixWorld, bob, s.wind);
  }

  return {
    root,
    update,
    head,
    scarf,
    wings,
    wink: () => head.wink(),
  };
}

/* ================================================================ wing */
function buildWing(side, skinMat) {
  const zs = side === 0 ? 1 : -1;
  const group = new THREE.Group();
  const r = rng(200 + side);
  const S = SHOULDER[side];
  const c = new THREE.Color();
  const segGroup = () => { const g = new THREE.Group(); g.matrixAutoUpdate = false; group.add(g); return g; };
  const hum = segGroup(), uln = segGroup(), hand = segGroup();

  // In a segment frame: X runs along the bone, Z is the trailing direction, Y is the normal.
  const P = V(), D = V(), NY = V(0, 1, 0);
  const fan = (batch, kind, t, y, ang, len, wid, color, z = 0) => {
    P.set(t, y, z);
    D.set(Math.sin(ang), Math.sign(y) * 0.05, Math.cos(ang));
    batch.add(kind, P, D, y < 0 ? V(0, -1, 0) : NY, len, wid, color);
  };
  const coverts = (batch, L, rows) => {
    for (const face of [1, -1]) {
      for (const [z, len, wid, n, base, lift] of rows) {
        for (let i = 0; i < n; i++) {
          const t = ((i + r() * 0.6) / n) * L * 1.04 - 0.02;
          c.copy(base).lerp(PLUMAGE.silver, r() * 0.35);
          fan(batch, r() < 0.45 ? 'lance' : 'contour', t, face * lift, 0.25 + r() * 0.35, len * r.range(0.85, 1.15), wid, c, z + (r() - 0.5) * 0.02);
        }
      }
    }
  };
  const bone = (g, L, r0, r1) => {
    const geo = new THREE.CylinderGeometry(r1, r0, L, 12, 1);
    geo.rotateZ(-Math.PI / 2);
    geo.translate(L / 2, 0, 0);
    g.add(mesh(geo, skinMat));
    const cap = new THREE.SphereGeometry(r0 * 0.8, 12, 10);
    g.add(mesh(cap, skinMat));
  };

  // upper arm: tertials and shoulder coverts
  {
    const b = new FeatherBatch(20 + side), L = WING.humerus;
    bone(hum, L, 0.048, 0.04);
    for (let i = 0; i < 15; i++) {
      c.copy(PLUMAGE.brown).lerp(PLUMAGE.grey, r());
      fan(b, 'lance', (i / 14) * L, (i % 2 ? 0.008 : -0.008), 0.55 + r() * 0.15, r.range(0.22, 0.3), 0.07, c, 0.04);
    }
    coverts(b, L, [
      [-0.07, 0.11, 0.05, 22, PLUMAGE.grey, 0.062],
      [-0.02, 0.14, 0.055, 18, PLUMAGE.grey, 0.07],
      [0.05, 0.17, 0.06, 15, PLUMAGE.brown, 0.06],
    ]);
    // shoulder tuft that blends the wing into the back
    for (let i = 0; i < 70; i++) {
      const a = r() * TAU, rad = r.range(0.035, 0.075);
      c.copy(PLUMAGE.brown).lerp(PLUMAGE.silver, r() * 0.6);
      P.set(r.range(-0.08, 0.12), Math.cos(a) * rad, Math.sin(a) * rad * 0.7);
      b.add('contour', P, D.set(0.8, Math.cos(a) * 0.1, 0.55), V(0, Math.cos(a), Math.sin(a)), r.range(0.09, 0.15), 0.055, c);
    }
    b.build(hum, { cast: true });
  }
  // forearm: secondaries under three rows of coverts
  {
    const b = new FeatherBatch(30 + side), L = WING.ulna;
    bone(uln, L, 0.04, 0.028);
    for (let i = 0; i < 24; i++) {
      c.copy(PLUMAGE.primary).lerp(PLUMAGE.grey, i % 2 ? 0.5 : 0.25);
      fan(b, 'flight', (i / 23) * L, (i % 2 ? 0.006 : -0.006), lerp(0.2, 0.5, i / 23) + r() * 0.05, lerp(0.3, 0.27, i / 23), 0.075, c, 0.02);
    }
    coverts(b, L, [
      [-0.055, 0.085, 0.04, 30, PLUMAGE.silver, 0.042],
      [-0.015, 0.13, 0.048, 26, PLUMAGE.silver, 0.05],
      [0.045, 0.19, 0.055, 22, PLUMAGE.grey, 0.036],
    ]);
    b.build(uln, { cast: true });
  }
  // hand: primaries
  {
    const b = new FeatherBatch(40 + side), L = WING.hand;
    bone(hand, L, 0.035, 0.018);
    for (let i = 0; i < 11; i++) {
      const k = i / 10;
      c.copy(PLUMAGE.primary).lerp(PLUMAGE.brown, (1 - k) * 0.5);
      fan(b, 'flight', k * L, (i % 2 ? 0.005 : -0.005), lerp(0.45, 1.42, Math.pow(k, 0.8)), lerp(0.3, 0.38, Math.sin(k * 2.2)), 0.062, c);
    }
    coverts(b, L, [
      [-0.035, 0.09, 0.035, 12, PLUMAGE.grey, 0.032],
      [0.01, 0.14, 0.04, 10, PLUMAGE.brown, 0.026],
    ]);
    b.build(hand, { cast: true });
  }

  // "fingers": primaries that curl up around a ball
  const fingerGeo = featherGeo({ curl: 0.55, cup: 0.3, nl: 8, nw: 2 });
  const fingerMat = featherMaterial('flight');
  fingerMat.color.copy(PLUMAGE.primary).lerp(PLUMAGE.brown, 0.45);
  const fingers = [-1.35, -0.75, -0.2, 0.35, 0.95].map((yaw, i) => {
    const m = new THREE.Mesh(fingerGeo, fingerMat);
    m.castShadow = true;
    m.matrixAutoUpdate = false;
    group.add(m);
    return { m, yaw, len: 0.25 + 0.05 * Math.cos((i - 2) * 0.8) };
  });

  const E = V(), W = V(), X = V(), Y = V(), Z = V(), T = V(), tgt = V(), handDir = V(), fx = V(), fy = V(), fz = V(), fp = V();
  const pole = side === 0 ? V(-0.6, -0.75, 0.3) : V(-0.35, -0.85, -0.35);
  let grip = 0;

  const setSeg = (g, at, to, trail) => {
    X.subVectors(to, at).normalize();
    Z.copy(trail).addScaledVector(X, -trail.dot(X)).normalize();
    Y.crossVectors(Z, X);
    basis(g.matrix, at, X, Y, Z);
    g.matrixWorldNeedsUpdate = true;
  };

  function update(h, dt, bob) {
    const sh = V(S.x, S.y + bob, S.z);
    handDir.copy(h.dir).normalize();
    tgt.copy(h.pos).addScaledVector(handDir, -0.13);
    tgt.y -= 0.035;
    ik2(sh, tgt, WING.humerus, WING.ulna, pole, E);
    // forearm ends where IK really reached
    W.subVectors(tgt, E).normalize().multiplyScalar(WING.ulna).add(E);
    T.set(-0.45, -0.85, zs * 0.1).normalize();
    setSeg(hum, sh, E, T);
    setSeg(uln, E, W, T);
    fp.copy(W).addScaledVector(handDir, WING.hand);
    T.set(-0.35, -0.9, zs * 0.05).normalize();
    setSeg(hand, W, fp, T);

    grip += ((h.holding ? 1 : 0) - grip) * (1 - Math.exp(-dt * 16));
    const base = fp.copy(W).addScaledVector(handDir, 0.1);
    const flat = V(handDir.x, 0, handDir.z).normalize();
    for (const f of fingers) {
      fz.copy(flat).applyAxisAngle(V(0, 1, 0), f.yaw * zs * lerp(0.6, 1, grip));
      fz.y = lerp(-0.2, 0.06, grip);
      fz.normalize();
      fy.set(0, 1, 0).addScaledVector(fz, -fz.y).normalize();
      fx.crossVectors(fy, fz);
      // the curl lives in the geometry's Y; squash it when the hand is open
      basis(f.m.matrix, base, fx, fy, fz, 0.07, f.len * lerp(0.2, 0.85, grip), f.len);
      f.m.matrixWorldNeedsUpdate = true;
    }
  }
  return { group, update };
}

/* ================================================================ leg + foot */
function scaleTexture() {
  const [c, g] = canvas(256, 256);
  g.fillStyle = '#777';
  g.fillRect(0, 0, 256, 256);
  const r = rng(9);
  for (let y = 0; y < 256; y += 13) {
    for (let x = (y / 13) % 2 ? 0 : 9; x < 270; x += 18) {
      const grd = g.createRadialGradient(x, y, 1, x, y, 10);
      grd.addColorStop(0, '#fff'); grd.addColorStop(0.7, '#bbb'); grd.addColorStop(1, '#333');
      g.fillStyle = grd;
      g.beginPath();
      g.ellipse(x + r.range(-1.5, 1.5), y + r.range(-1.5, 1.5), 9, 6.4, 0, 0, TAU);
      g.fill();
    }
  }
  return c;
}
let SCALES = null;

function buildLeg(side) {
  if (!SCALES) {
    const h = scaleTexture();
    const normalMap = normalFromHeight(h, 2.4);
    normalMap.repeat.set(3, 3);
    SCALES = {
      leg: new THREE.MeshPhysicalMaterial({ color: 0x4c4440, roughness: 0.5, normalMap, normalScale: new THREE.Vector2(1.5, 1.5), clearcoat: 0.3, clearcoatRoughness: 0.35, sheen: 0.4, sheenColor: new THREE.Color(0x9c8a7a) }),
      web: new THREE.MeshPhysicalMaterial({ color: 0x4a3f38, roughness: 0.5, normalMap, clearcoat: 0.3, side: THREE.DoubleSide, emissive: 0x140905 }),
      claw: new THREE.MeshStandardMaterial({ color: 0x1d1713, roughness: 0.3 }),
    };
  }
  const group = new THREE.Group();
  const zs = side === 0 ? 1 : -1;
  const L1 = 0.56, L2 = 0.43;

  // feathered "thigh" (tibiotarsus)
  const thigh = new THREE.Group();
  const under2 = new THREE.MeshStandardMaterial({ color: 0x1f1915, roughness: 0.9 });
  const tg = new THREE.CylinderGeometry(0.03, 0.098, L1, 16, 8);
  tg.translate(0, L1 / 2, 0);
  thigh.add(mesh(tg, under2));
  const fb = new FeatherBatch(60 + side);
  const r = rng(61 + side);
  const c = new THREE.Color();
  for (let i = 0; i < 260; i++) {
    const t = r() * 0.86, a = r() * TAU;
    const rad = lerp(0.098, 0.03, t);
    const n = V(Math.cos(a), 0.12, Math.sin(a)).normalize();
    const pos = V(Math.cos(a) * rad, t * L1, Math.sin(a) * rad);
    c.copy(PLUMAGE.belly).lerp(PLUMAGE.brown, r() * 0.8);
    const len = lerp(0.14, 0.07, t);
    fb.add('contour', pos, V(Math.cos(a) * 0.18, 1, Math.sin(a) * 0.18), n, len, len * 0.42, c);
  }
  fb.build(thigh, { cast: true });
  group.add(thigh);

  // bare scaled tarsus
  const tarsus = new THREE.Group();
  const sg = new THREE.CylinderGeometry(0.036, 0.04, L2, 20, 90);
  sg.translate(0, L2 / 2, 0);
  {
    // overlapping scutes down the front of the shank
    const q = sg.attributes.position;
    for (let i = 0; i < q.count; i++) {
      const x = q.getX(i), y = q.getY(i), z = q.getZ(i);
      const front = 0.5 + 0.5 * (x / Math.hypot(x, z) || 0);
      const k = 1 + (((y / 0.03 + front * 0.35) % 1) - 0.5) * 0.16 * front;
      q.setXYZ(i, x * k * (1 + 0.12 * front), y, z * k * 0.92);
    }
    sg.computeVertexNormals();
  }
  tarsus.add(mesh(sg, SCALES.leg));
  tarsus.add(mesh(new THREE.SphereGeometry(0.047, 16, 12), SCALES.leg));
  group.add(tarsus);

  // totipalmate foot: all four toes joined by web
  const foot = new THREE.Group();
  group.add(foot);
  const toeDefs = [ // end point of each toe, from inner hallux to outer
    [0.115, -0.022, -0.105 * zs], [0.245, -0.028, -0.055 * zs], [0.27, -0.028, 0.022 * zs], [0.205, -0.028, 0.098 * zs],
  ];
  const toes = toeDefs.map(([x, y, z]) => new THREE.CatmullRomCurve3([
    V(0.0, 0.0, 0), V(x * 0.42, y * 0.4 + 0.012, z * 0.5), V(x * 0.75, y + 0.008, z * 0.86), V(x, y, z),
  ]));
  for (const t of toes) {
    foot.add(mesh(taper(t, (u) => lerp(0.032, 0.012, u) * (1 + 0.12 * Math.max(0, Math.sin(u * 17))), { nu: 22, nr: 9 }), SCALES.leg));
    const end = t.getPoint(1), tan = t.getTangent(1);
    const claw = new THREE.CatmullRomCurve3([end, end.clone().addScaledVector(tan, 0.022), end.clone().addScaledVector(tan, 0.038).add(V(0, -0.016, 0))]);
    foot.add(mesh(taper(claw, (u) => lerp(0.009, 0.0008, u), { nu: 8, nr: 7 }), SCALES.claw));
  }
  for (let i = 0; i < 3; i++) {
    const a = toes[i], b = toes[i + 1];
    const g = gridGeo(12, 8, (u, v, out) => {
      const reach = u * (1 - 0.16 * Math.sin(v * Math.PI)); // scalloped edge
      const pa = a.getPoint(reach * 0.94), pb = b.getPoint(reach * 0.94);
      out.lerpVectors(pa, pb, v);
      out.y -= Math.sin(v * Math.PI) * 0.008 * u;
    });
    foot.add(mesh(g, SCALES.web));
  }
  foot.add(mesh(new THREE.SphereGeometry(0.036, 14, 10), SCALES.leg, { scale: [1.3, 0.8, 1] }));

  mergeStatic(foot);

  const hip = V(), ankle = V(), knee = V(), up = V(0, 1, 0), d = V();
  function update(phase, pedal, bob) {
    hip.copy(HIP[side]); hip.y += bob;
    // ankle pitch changes through the stroke, the way a rider "ankles"
    const tilt = Math.sin(phase + 0.6) * 0.22 - 0.06;
    ankle.set(pedal.x - 0.085 * Math.cos(tilt), pedal.y + 0.058 - 0.085 * Math.sin(tilt), 0.205 * zs);
    ik2(hip, ankle, L1, L2, V(-1, 0.1, zs * 0.12), knee);
    thigh.position.copy(hip);
    thigh.quaternion.setFromUnitVectors(up, d.subVectors(knee, hip).normalize());
    tarsus.position.copy(knee);
    tarsus.quaternion.setFromUnitVectors(up, d.subVectors(ankle, knee).normalize());
    foot.position.copy(ankle);
    foot.rotation.set(0, -0.06 * zs, tilt);
  }
  return { group, update };
}
