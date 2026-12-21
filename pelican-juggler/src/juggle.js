import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, ease, rng, mesh, canvas, tex, noise3, fbm3 } from './util.js';
import { BASKET_POS } from './bike.js';

export const BALL_R = 0.148;
const G = 17.8;              // gravity in scene units
const DWELL = 1.3;           // beats a ball rests in the hand
const APEX = { 3: 1.45, 4: 1.75, 5: 2.08 };

/* The two "hands" are the wing tips. Left of screen is the near wing. */
const HANDS = [
  { base: V(-0.6, 1.93, 0.66), dir: V(-0.9, 0.24, 0.38) },
  { base: V(1.0, 1.97, -0.34), dir: V(0.95, 0.22, -0.14) },
];
const AXIS = V().subVectors(HANDS[1].base, HANDS[0].base).setY(0).normalize();
const inner = (h) => HANDS[h].base.clone().addScaledVector(AXIS, h ? -0.13 : 0.13);
const outer = (h) => HANDS[h].base.clone().addScaledVector(AXIS, h ? 0.11 : -0.13);
const SEAT = V(0, BALL_R * 0.93, 0);

const TRICKS = {
  behind: {
    name: 'Behind the back', release: V(-0.66, 1.55, 0.34), c1: V(-1.45, 1.15, -0.7), c2: V(-1.05, 3.9, -0.85),
  },
  under: {
    name: 'Under the wing', release: V(0.08, 1.4, 0.68), c1: V(0.42, 0.86, 1.15), c2: V(1.1, 3.55, 1.1),
  },
};

const DESIGNS = [
  { name: 'ruby', base: [128, 6, 26], deep: [52, 0, 12], vein: [255, 196, 78], kind: 'swirl', metal: 0.55 },
  { name: 'sapphire', base: [10, 42, 140], deep: [3, 8, 52], vein: [215, 228, 245], kind: 'marble', metal: 0.58 },
  { name: 'emerald', base: [4, 112, 68], deep: [1, 40, 28], vein: [242, 240, 226], kind: 'fleck', metal: 0.55 },
  { name: 'amethyst', base: [84, 24, 128], deep: [30, 4, 56], vein: [232, 146, 96], kind: 'swirl', metal: 0.55 },
  { name: 'onyx', base: [22, 24, 30], deep: [4, 4, 7], vein: [90, 214, 208], kind: 'marble', metal: 0.5 },
];

function ballTexture(d, seed) {
  const W = 640, H = 320;
  const [c, g] = canvas(W, H);
  const img = g.createImageData(W, H);
  const px = img.data;
  for (let y = 0; y < H; y++) {
    const th = (y / H) * Math.PI;
    for (let x = 0; x < W; x++) {
      const ph = (x / W) * TAU;
      const X = -Math.cos(ph) * Math.sin(th), Y = Math.cos(th), Z = Math.sin(ph) * Math.sin(th);
      const s = seed * 7.3;
      const w1 = fbm3(X * 1.7 + s, Y * 1.7, Z * 1.7, 4), w2 = fbm3(X * 1.7, Y * 1.7 + s + 4, Z * 1.7, 4);
      const cloud = fbm3(X * 3 + w1 * 3, Y * 3 + w2 * 3, Z * 3 + s, 4);
      let k = clamp((cloud - 0.5) * 2.6 + 0.5);
      let r = lerp(d.deep[0], d.base[0], k), gg = lerp(d.deep[1], d.base[1], k), b = lerp(d.deep[2], d.base[2], k);
      let v = 0;
      if (d.kind === 'swirl') {
        const sw = Math.sin((X * 1.3 + Y * 0.8 - Z * 0.5) * 3.4 + w1 * 13 + w2 * 6);
        v = smooth(0.22, 0.0, Math.abs(sw)) * clamp((w2 - 0.34) * 4) + smooth(0.06, 0, Math.abs(sw - 0.7)) * 0.6;
      } else if (d.kind === 'marble') {
        const m = Math.abs(fbm3(X * 2.4 + w1 * 4, Y * 2.4 + w2 * 4, Z * 2.4 + s, 5) - 0.5);
        v = smooth(0.05, 0.004, m) + smooth(0.14, 0.05, m) * 0.25;
      } else {
        const f = noise3(X * 46 + s, Y * 46, Z * 46);
        v = smooth(0.74, 0.82, f) * (0.55 + w1) + smooth(0.2, 0.03, Math.abs(cloud - 0.6)) * 0.14;
      }
      v = clamp(v);
      r = lerp(r, d.vein[0], v); gg = lerp(gg, d.vein[1], v); b = lerp(b, d.vein[2], v);
      const i = (y * W + x) * 4;
      px[i] = r; px[i + 1] = gg; px[i + 2] = b; px[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  return tex(c);
}

function ballGeometry() {
  const g = new THREE.SphereGeometry(BALL_R, 128, 92);
  const c0 = V(0.15, 0.62, 0.77).normalize();
  const tx = V().crossVectors(V(0, 1, 0), c0).normalize(), ty = V().crossVectors(c0, tx);
  const holes = [[-0.17, 0.16, 0.13], [0.17, 0.16, 0.13], [0.0, -0.24, 0.16]].map(([a, b, r]) => ({
    d: c0.clone().addScaledVector(tx, a).addScaledVector(ty, b).normalize(), r,
  }));
  const pos = g.attributes.position, colr = new Float32Array(pos.count * 3);
  const p = V();
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i).normalize();
    let rad = BALL_R, shade = 1;
    for (const h of holes) {
      const a = Math.acos(clamp(p.dot(h.d), -1, 1)) / h.r;
      if (a < 1) {
        const k = smooth(1, 0.72, a);
        rad = BALL_R * (1 - 0.3 * k);
        shade = lerp(1, 0.035, smooth(1, 0.82, a));
      } else if (a < 1.16) shade = Math.max(shade, 1 + (1.16 - a) * 2.4); // polished bevel
    }
    pos.setXYZ(i, p.x * rad, p.y * rad, p.z * rad);
    colr.set([shade, shade, shade], i * 3);
  }
  g.setAttribute('color', new THREE.BufferAttribute(colr, 3));
  g.computeVertexNormals();
  return g;
}

export function createJuggler(events) {
  const group = new THREE.Group();
  const geo = ballGeometry();
  const textures = [];
  const designMat = (i) => {
    const d = DESIGNS[i];
    textures[i] ||= ballTexture(d, i + 1);
    return new THREE.MeshPhysicalMaterial({
      map: textures[i], vertexColors: true, metalness: d.metal, roughness: 0.2,
      clearcoat: 1, clearcoatRoughness: 0.025, envMapIntensity: 1.55,
    });
  };
  const mats = DESIGNS.map((_, i) => designMat(i));

  const balls = [];
  const schedule = new Map();
  const r = rng(5);
  let beat = 0, lastK = -1, tau = 0.475, pendingRemove = 0, count = 0;
  let trickQueued = 0, trickAlt = 0;
  const hands = [0, 1].map((h) => ({
    pos: HANDS[h].base.clone(), dir: HANDS[h].dir.clone().normalize(), holding: false,
    from: inner(h), to: inner(h), dip: 0, ball: null,
  }));

  const tauFor = (n) => Math.sqrt((8 * APEX[Math.max(3, Math.min(5, n))]) / G) / (Math.max(3, n) - DWELL);
  const active = () => balls.filter((b) => !b.leaving).length;

  function freeSlot(k) { while (schedule.has(k)) k++; return k; }

  function add(instant = false) {
    if (active() >= 5) return false;
    if (pendingRemove > 0) { pendingRemove--; count++; return true; }
    const used = new Set(balls.map((b) => b.design));
    const design = [0, 1, 2, 3, 4].find((i) => !used.has(i));
    const g = new THREE.Group();
    const m = mesh(geo, mats[design]);
    m.quaternion.setFromEuler(new THREE.Euler(r() * TAU, r() * TAU, r() * TAU));
    g.add(m);
    group.add(g);
    const k = freeSlot(Math.ceil(beat) + 3);
    const b = {
      design, g, m, squash: 0, leaving: false, spin: V(r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)).normalize(), rate: r.range(5, 9),
      state: 'air', kind: 'basket', bow: 0.75, src: -1, t0: beat, t1: k - DWELL, hand: k & 1,
      from: BASKET_POS.clone().add(V(0, 0.15, 0)), to: outer(k & 1).add(SEAT), H: 1.2, vel: V(), prev: V(),
    };
    g.position.copy(b.from);
    if (instant) g.visible = true;
    balls.push(b);
    schedule.set(k, b);
    count = active();
    return true;
  }

  function remove() {
    if (active() - pendingRemove <= 1) return false;
    pendingRemove++;
    return true;
  }

  function doThrow(k) {
    const h = k & 1;
    const hand = hands[h];
    hand.from.copy(hand.to);
    const b = schedule.get(k);
    if (!b) return;
    schedule.delete(k);
    hand.ball = null;
    if (pendingRemove > 0) {
      pendingRemove--;
      Object.assign(b, { state: 'air', kind: 'pocket', bow: 0.75, src: -1, t0: k, t1: k + 1.7, leaving: true, from: b.g.position.clone(), to: BASKET_POS.clone(), H: 0.55 });
      count = active();
      return;
    }
    const n0 = Math.max(3, active());
    const n = [n0, n0 - 2, n0 + 2, n0 - 1, n0 + 1, n0 + 3, n0 + 4].find((n2) => n2 >= 2 && !schedule.has(k + n2)) ?? n0 + 5;
    schedule.set(k + n, b);
    const to = (k + n) & 1;
    const T = (n - DWELL) * tau;
    Object.assign(b, {
      state: 'air', kind: b.trick ? b.trick : 'toss', t0: k, t1: k + n - DWELL, hand: to,
      from: b.g.position.clone(), to: outer(to).add(SEAT), H: Math.min(APEX[5] + 0.2, (G * T * T) / 8),
      // arcs swing toward the camera, each hand in its own plane, clear of hat and bill
      bow: h ? 0.9 : 0.56, src: h,
    });
    b.rate = r.range(5, 10) * (r() < 0.5 ? -1 : 1);
    b.spin.set(r.range(-0.4, 0.4), r.range(-0.4, 0.4), 1).normalize();
    b.trick = null;
    events.emit('throw', b.g.position, b);
  }

  function arrive(b) {
    if (b.kind === 'pocket') {
      group.remove(b.g);
      balls.splice(balls.indexOf(b), 1);
      return;
    }
    b.state = 'held';
    b.squash = 1;
    const hand = hands[b.hand];
    hand.ball = b;
    hand.dip = 1;
    b.g.position.copy(b.to);
    if (trickQueued && b.hand === 0) {
      b.trick = trickAlt++ % 2 ? 'under' : 'behind';
      trickQueued--;
      events.emit('trick', b.g.position, b, TRICKS[b.trick].name);
    }
    events.emit('catch', b.g.position, b);
  }

  const bez = (a, b, c, d, t, out) => {
    const u = 1 - t;
    return out.set(0, 0, 0).addScaledVector(a, u * u * u).addScaledVector(b, 3 * u * u * t).addScaledVector(c, 3 * u * t * t).addScaledVector(d, t * t * t);
  };

  function moveHands(dt) {
    for (let h = 0; h < 2; h++) {
      const hand = hands[h];
      const c = (((beat - h) % 2) + 2) % 2;
      const empty = 2 - DWELL;
      hand.to.copy(hand.ball?.trick ? TRICKS[hand.ball.trick].release : inner(h));
      const o = outer(h);
      if (c < empty) {
        const s = ease(c / empty);
        hand.pos.lerpVectors(hand.from, o, s);
        hand.pos.y += Math.sin(s * Math.PI) * 0.09 + (1 - s) * Math.sin(Math.min(1, c / 0.25) * Math.PI) * 0.09;
      } else {
        const s = (c - empty) / DWELL;
        hand.pos.lerpVectors(o, hand.to, ease(s));
        hand.pos.y -= Math.sin(s * Math.PI) * 0.17 * (hand.ball ? 1 : 0.6);
        if (s > 0.86) hand.pos.y += Math.sin(((s - 0.86) / 0.28) * Math.PI) * 0.06;
      }
      hand.dip *= Math.exp(-dt * 11);
      hand.pos.y -= hand.dip * 0.055;
      hand.holding = !!hand.ball;
    }
  }

  const prevPos = V(), q = new THREE.Quaternion();
  function update(dt) {
    const n = Math.max(3, active());
    tau += (tauFor(n) - tau) * (1 - Math.exp(-dt * 1.6));
    beat += dt / tau;
    // catches first, then throws that fall due on whole beats
    while (lastK < Math.floor(beat)) {
      lastK++;
      for (const b of [...balls]) if (b.state === 'air' && b.t1 <= lastK) arrive(b);
      // the hand is at its release point on this beat
      const save = beat; beat = lastK; moveHands(0); beat = save;
      const h = hands[lastK & 1];
      if (h.ball && schedule.get(lastK) === h.ball) h.ball.g.position.copy(h.pos).add(SEAT);
      doThrow(lastK);
    }
    for (const b of [...balls]) if (b.state === 'air' && b.t1 <= beat) arrive(b);
    moveHands(dt);

    for (const b of balls) {
      prevPos.copy(b.g.position);
      if (b.state === 'held') {
        b.g.position.copy(hands[b.hand].pos).add(SEAT);
        b.rate *= Math.exp(-dt * 9);
      } else {
        const s = clamp((beat - b.t0) / (b.t1 - b.t0));
        if (TRICKS[b.kind]) {
          const t = s + (Math.sin(s * TAU) * 0.3) / TAU;
          bez(b.from, TRICKS[b.kind].c1, TRICKS[b.kind].c2, b.to, t, b.g.position);
        } else {
          b.g.position.lerpVectors(b.from, b.to, s);
          b.g.position.y += 4 * b.H * s * (1 - s);
          // at the far hand the ball stays behind the bill until it has cleared it
          let w = Math.pow(Math.max(0, Math.sin(Math.PI * s)), 0.6);
          if (b.src === 1) w *= smooth(0.05, 0.3, s);
          if (b.src >= 0 && b.hand === 1) w *= smooth(0.05, 0.3, 1 - s);
          b.g.position.z += b.bow * w;
          // same-hand (fountain) throws rise in front of where they fall
          if (b.src === b.hand) b.g.position.z += Math.sin(s * TAU) * 0.19;
        }
        if (b.kind === 'pocket') b.g.scale.setScalar(1 - smooth(0.82, 1, s) * 0.7);
      }
      if (dt > 0) b.vel.subVectors(b.g.position, prevPos).divideScalar(dt);
      b.m.quaternion.premultiply(q.setFromAxisAngle(b.spin, b.rate * dt));
      b.squash *= Math.exp(-dt * 13);
      if (b.kind !== 'pocket') b.g.scale.set(1 + b.squash * 0.055, 1 - b.squash * 0.11, 1 + b.squash * 0.055);
    }
  }

  // start mid-pattern with three balls
  add(); add(); add();
  for (let i = 0; i < 400; i++) update(1 / 60);

  return {
    group,
    balls,
    hands,
    update,
    add,
    remove,
    trick() { trickQueued = Math.min(2, trickQueued + 1); },
    count: () => active() - pendingRemove,
  };
}
