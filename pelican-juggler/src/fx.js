import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, rng, mesh, canvas, tex, pixels, fbm3 } from './util.js';
import { BALL_R } from './juggle.js';
import { createFish } from './fish.js';
import { BELL_POS, BASKET_POS, glowTexture } from './bike.js';
import { leafSprite } from './env/autumn.js';

const rand = (a, b) => a + Math.random() * (b - a);

/* ---------------------------------------------------------------- soft point particles */
function points(max, map, { additive = false, size = 0.06 } = {}) {
  const pos = new Float32Array(max * 3), data = new Float32Array(max * 3), colr = new Float32Array(max * 3);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('aData', new THREE.BufferAttribute(data, 3)); // size, alpha, spin
  g.setAttribute('aCol', new THREE.BufferAttribute(colr, 3));
  const m = new THREE.ShaderMaterial({
    uniforms: { uMap: { value: map }, uScale: { value: 1000 }, uSize: { value: size } },
    vertexShader: `attribute vec3 aData, aCol; uniform float uScale, uSize; varying vec3 vC; varying vec2 vD;
      void main(){ vC = aCol; vD = aData.yz; vec4 mv = modelViewMatrix*vec4(position,1.0);
        gl_Position = projectionMatrix*mv; gl_PointSize = aData.x*uSize*uScale / -mv.z; }`,
    fragmentShader: `uniform sampler2D uMap; varying vec3 vC; varying vec2 vD;
      void main(){ vec2 q = gl_PointCoord - 0.5; float c = cos(vD.y), s = sin(vD.y); q = mat2(c,-s,s,c)*q + 0.5;
        float a = texture2D(uMap, q).a * vD.x; if (a < 0.01) discard; gl_FragColor = vec4(vC, a); }`,
    transparent: true, depthWrite: false, blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false;
  p.renderOrder = 4;
  const list = [];
  return {
    obj: p, list, material: m,
    spawn(o) { if (list.length >= max) list.shift(); list.push({ age: 0, spin: Math.random() * TAU, vel: V(), size: 1, grow: 0, grav: 0, drag: 0, ...o }); },
    update(dt, wind = 0) {
      for (let i = list.length - 1; i >= 0; i--) {
        const q = list[i];
        q.age += dt;
        if (q.age >= q.life) { list.splice(i, 1); continue; }
        q.vel.y -= q.grav * dt;
        q.vel.x -= wind * dt;
        q.vel.multiplyScalar(Math.exp(-q.drag * dt));
        q.pos.addScaledVector(q.vel, dt);
      }
      list.forEach((q, i) => {
        const k = q.age / q.life;
        const a = Math.min(1, k * 9) * (1 - k) * (q.alpha ?? 1);
        pos.set([q.pos.x, q.pos.y, q.pos.z], i * 3);
        data.set([q.size * (1 + q.grow * k), a, q.spin + q.age * (q.rot || 0)], i * 3);
        colr.set([q.color.r, q.color.g, q.color.b], i * 3);
      });
      g.setDrawRange(0, list.length);
      for (const n of ['position', 'aData', 'aCol']) g.attributes[n].needsUpdate = true;
    },
  };
}

function starTexture() {
  const [c, g] = canvas(128, 128);
  g.translate(64, 64);
  const gr = g.createRadialGradient(0, 0, 0, 0, 0, 30);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.3, 'rgba(255,255,255,0.5)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr; g.fillRect(-64, -64, 128, 128);
  g.fillStyle = '#fff';
  for (let i = 0; i < 4; i++) {
    g.rotate(Math.PI / 2);
    g.beginPath(); g.moveTo(-3, 0); g.lineTo(0, -62); g.lineTo(3, 0); g.fill();
  }
  return tex(c);
}
function puffTexture() {
  return tex(pixels(64, 64, (u, v) => {
    const d = Math.hypot(u - 0.5, v - 0.5) * 2;
    const k = clamp(1 - d - (fbm3(u * 6, v * 6, 2, 3) - 0.5) * 0.7) ** 1.3 * 255;
    return [255, 255, 255, k];
  }));
}
function petalTexture() {
  const [c, g] = canvas(64, 64);
  const gr = g.createLinearGradient(32, 62, 32, 4);
  gr.addColorStop(0, '#e4859f'); gr.addColorStop(0.45, '#fbd3df'); gr.addColorStop(1, '#fff7f9');
  g.fillStyle = gr;
  g.beginPath(); g.moveTo(32, 62); g.bezierCurveTo(0, 42, 4, 8, 24, 4); g.lineTo(32, 12); g.lineTo(40, 4); g.bezierCurveTo(60, 8, 64, 42, 32, 62); g.fill();
  return tex(c);
}

/* ---------------------------------------------------------------- tumbling petals and leaves */
function flakes(count, map, colors, size, { fall, flutter, wake, bounce, zRange }) {
  const geo = new THREE.PlaneGeometry(1, 1, 3, 3);
  const p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) p.setZ(i, (p.getX(i) ** 2 + p.getY(i) ** 2) * 0.45);
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({ map, alphaTest: 0.45, alphaToCoverage: true, side: THREE.DoubleSide, roughness: 0.65, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 0.14 });
  const im = new THREE.InstancedMesh(geo, mat, count);
  im.frustumCulled = false;
  const reset = (q, anywhere) => {
    q.pos.set(anywhere ? rand(-9, 9) : rand(-4, 11), anywhere ? rand(0, 5) : rand(1.2, 6), rand(...zRange));
    q.vel.set(rand(-1.5, -0.5), rand(-0.4, 0), rand(-0.15, 0.15));
    return q;
  };
  const c = new THREE.Color();
  const list = Array.from({ length: count }, (_, i) => {
    im.setColorAt(i, c.set(colors[i % colors.length]));
    return reset({ pos: V(), vel: V(), rot: V(rand(0, TAU), rand(0, TAU), rand(0, TAU)), spin: V(rand(-3, 3), rand(-3, 3), rand(-3, 3)), ph: rand(0, TAU), s: size * rand(0.7, 1.3) }, true);
  });
  const m = new THREE.Matrix4(), q4 = new THREE.Quaternion(), e = new THREE.Euler(), s = V(), d = V();
  function update(dt, t, balls, speed) {
    list.forEach((q, i) => {
      // relax towards the apparent wind: the rider moves, so the air streams backwards
      const wx = -1.5 - Math.sin(t * 0.6 + q.ph) * 0.5, wy = -fall + Math.sin(t * 2.3 + q.ph * 3) * flutter, wz = Math.cos(t * 1.4 + q.ph) * flutter * 0.6;
      const k = 1 - Math.exp(-dt * 1.7);
      q.vel.x += (wx - q.vel.x) * k;
      q.vel.y += (wy - q.vel.y) * k;
      q.vel.z += (wz - q.vel.z) * k;
      for (const b of balls) {
        d.subVectors(q.pos, b.g.position);
        const r2 = d.lengthSq();
        if (wake && r2 < 0.8) {
          // swept into the ball's wake: dragged along and swirled around its path
          const f = (1 - r2 / 0.8) * dt * 5.5;
          q.vel.addScaledVector(b.vel, f * 0.3);
          q.vel.x += -d.y * f * 2.4; q.vel.y += d.x * f * 2.4;
          q.spin.multiplyScalar(1 + f * 0.5).clampLength(0, 14);
        }
        const min = BALL_R + q.s * 0.35;
        if (r2 < min * min) {
          const r = Math.sqrt(r2) || 1e-4;
          d.divideScalar(r);
          q.pos.addScaledVector(d, min - r);
          if (bounce) {
            const into = q.vel.clone().sub(b.vel).dot(d);
            if (into < 0) q.vel.addScaledVector(d, -into * 1.7);
            q.vel.addScaledVector(d, 0.9);
            q.spin.set(rand(-12, 12), rand(-12, 12), rand(-12, 12));
          }
        }
      }
      q.pos.addScaledVector(q.vel, dt);
      q.rot.addScaledVector(q.spin, dt);
      if (q.pos.y < 0.02 || q.pos.x < -9 || q.pos.y > 8) reset(q, false);
      e.set(q.rot.x, q.rot.y, q.rot.z);
      s.setScalar(q.s);
      im.setMatrixAt(i, m.compose(q.pos, q4.setFromEuler(e), s));
    });
    im.instanceMatrix.needsUpdate = true;
  }
  return { obj: im, update };
}

export function createFx(scene, juggler, pelican, bike) {
  const groups = { spring: new THREE.Group(), summer: new THREE.Group(), autumn: new THREE.Group(), winter: new THREE.Group() };
  Object.values(groups).forEach((g) => scene.add(g));
  const common = new THREE.Group();
  scene.add(common);

  const star = starTexture(), puff = puffTexture(), dot = glowTexture();

  /* season effects */
  const petals = flakes(170, petalTexture(), ['#ffffff', '#ffe0ea', '#ffc6d8'], 0.075, { fall: 0.3, flutter: 0.35, wake: false, bounce: true, zRange: [-2.2, 1.5] });
  groups.spring.add(petals.obj);
  const leaves = flakes(120, leafSprite(), ['#d9501c', '#f0901f', '#b32c14', '#e8b02a', '#93481a'], 0.16, { fall: 0.45, flutter: 0.6, wake: true, bounce: true, zRange: [-2.6, 1.6] });
  groups.autumn.add(leaves.obj);
  const motes = points(160, dot, { additive: true, size: 0.04 });
  groups.summer.add(motes.obj);
  const glints = points(60, star, { additive: true, size: 0.24 });
  groups.summer.add(glints.obj);
  const snowPuffs = points(420, puff, { size: 0.11 });
  groups.winter.add(snowPuffs.obj);
  const pollen = points(120, dot, { additive: true, size: 0.035 });
  groups.spring.add(pollen.obj);

  /* sparkle trails behind every ball, tinted per season when drawn */
  const trail = points(700, star, { additive: true, size: 0.06 });
  common.add(trail.obj);
  const white = new THREE.Color(1, 1, 1);

  /* dust kicked up by the rear wheel */
  const dust = points(150, puff, { size: 0.16 });
  common.add(dust.obj);

  /* sound waves from the bell */
  const waves = [];
  const arcGeo = new THREE.TorusGeometry(1, 0.032, 8, 48, Math.PI * 0.62);
  function ringBell() {
    for (let i = 0; i < 5; i++) {
      for (const side of [0, 1]) {
        const m = new THREE.Mesh(arcGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 1.9, 0.9), transparent: true, opacity: 0, depthWrite: false, depthTest: false }));
        m.renderOrder = 6;
        m.position.copy(BELL_POS);
        common.add(m);
        waves.push({ m, side, age: -i * 0.13 - (i > 2 ? 0.14 : 0) });
      }
    }
  }

  /* the fish toss */
  const fish = [];
  let jaw = 0, pouchBulge = 0, pouchAt = 0.45, neckBulge = 0, neckAt = 1, headTip = 0, gulpT = -1;
  const mouth = V(), prev = V();
  let pending = 0, cool = 0;
  function tossFish() { if (pending < 3) pending++; }
  function launch() {
    const f = createFish();
    common.add(f);
    const src = bike.catches[fish.length % 3];
    const from = src.position.clone().add(V(0, 0.1, 0));
    f.position.copy(from);
    fish.push({ f, t: 0, dur: 1.15, from, src });
    src.visible = false;
  }

  function update(dt, t, speed, windowSeasons) {
    const balls = juggler.balls;

    for (const b of balls) {
      if (b.state !== 'air') continue;
      const sp = b.vel.length();
      if (Math.random() < dt * (4 + sp * 5)) {
        trail.spawn({
          pos: b.g.position.clone().add(V(rand(-0.1, 0.1), rand(-0.1, 0.1), rand(-0.08, 0.14))), vel: b.vel.clone().multiplyScalar(0.05),
          life: rand(0.3, 0.8), size: rand(0.35, 1.25), color: white, drag: 2, grav: 0.3, alpha: 0.72, rot: rand(-2, 2),
        });
      }
      if (Math.random() < dt * 9) {
        motes.spawn({ pos: b.g.position.clone(), vel: V(rand(-0.6, 0.1), rand(-0.1, 0.4), rand(-0.2, 0.2)), life: rand(0.5, 1.2), size: rand(0.6, 1.6), color: new THREE.Color(3, 2.1, 0.8), drag: 1.5 });
      }
      if (Math.random() < dt * 4) {
        glints.spawn({ pos: b.g.position.clone().add(V(BALL_R * 0.45, BALL_R * 0.55, BALL_R * 0.75)), vel: b.vel.clone(), life: 0.22, size: rand(0.7, 1.5), color: new THREE.Color(4, 3.4, 2.2), alpha: 1 });
      }
      if (Math.random() < dt * 3.5) puffAt(b.g.position, 6, 0.5);
    }
    if (Math.random() < dt * 14) {
      pollen.spawn({ pos: V(rand(-5, 5), rand(0.2, 3.6), rand(-2, 1.6)), vel: V(rand(-0.6, -0.2), rand(-0.05, 0.12), 0), life: rand(2, 4), size: rand(0.6, 1.4), color: new THREE.Color(1.5, 1.35, 0.8), alpha: 0.8 });
    }
    if (speed > 0 && Math.random() < dt * 14) {
      dust.spawn({ pos: V(-1.12 + rand(-0.1, 0.1), rand(0.02, 0.09), rand(-0.12, 0.12)), vel: V(rand(-1.6, -0.9), rand(0.05, 0.4), rand(-0.15, 0.15)), life: rand(0.5, 1), size: rand(0.6, 1.3), grow: 1.8, color: new THREE.Color(1, 1, 1), alpha: 0.2, drag: 1 });
    }

    petals.update(dt, t, balls, speed);
    leaves.update(dt, t, balls, speed);
    trail.update(dt, 1.2);
    motes.update(dt, 0.5);
    glints.update(dt);
    snowPuffs.update(dt, 1.4);
    pollen.update(dt);
    dust.update(dt);

    for (let i = waves.length - 1; i >= 0; i--) {
      const w = waves[i];
      w.age += dt;
      if (w.age < 0) continue;
      const k = w.age / 0.85;
      if (k >= 1) { common.remove(w.m); w.m.material.dispose(); waves.splice(i, 1); continue; }
      const s = 0.09 + k * 0.75;
      w.m.scale.set(s, s, s);
      w.m.rotation.z = (w.side ? Math.PI : 0) - Math.PI * 0.31 + 0.25;
      w.m.material.opacity = (1 - k) * 0.85;
    }

    /* fish: arc from the basket into the open bill, then swallow */
    cool -= dt;
    if (pending && cool <= 0 && gulpT < 0 && !fish.length) { pending--; launch(); cool = 0.5; }
    pelican.head.mouth(mouth);
    let wantJaw = 0, wantTip = 0;
    for (let i = fish.length - 1; i >= 0; i--) {
      const q = fish[i];
      q.t += dt;
      const s = clamp(q.t / q.dur);
      prev.copy(q.f.position);
      const c1 = V(2.45, 2.3, 0.45), c2 = V(1.75, 3.55, 0.25);
      const u = 1 - s;
      q.f.position.set(0, 0, 0).addScaledVector(q.from, u * u * u).addScaledVector(c1, 3 * u * u * s).addScaledVector(c2, 3 * u * s * s).addScaledVector(mouth, s * s * s);
      const v = prev.sub(q.f.position).negate();
      if (v.lengthSq() > 1e-8) q.f.quaternion.setFromUnitVectors(V(1, 0, 0), v.normalize());
      q.f.rotateX(Math.sin(t * 24) * 0.25);
      q.f.userData.tail.rotation.y = Math.sin(t * 34) * 0.6;
      q.f.scale.setScalar(lerp(0.85, 0.62, smooth(0.75, 1, s)));
      wantJaw = smooth(0.1, 0.45, s);
      wantTip = smooth(0.45, 0.9, s) * 0.5;
      if (s >= 1) {
        common.remove(q.f);
        fish.splice(i, 1);
        gulpT = 0;
        setTimeout(() => { q.src.visible = true; }, 2500);
      }
    }
    if (gulpT >= 0) {
      gulpT += dt;
      const g = gulpT;
      // lands in the pouch, wobbles, slides to the throat, then down the neck
      pouchBulge = g < 1.0 ? 0.17 * Math.min(1, g / 0.08) * (1 + Math.sin(g * 26) * 0.18 * Math.exp(-g * 3)) * (1 - smooth(0.7, 1, g)) : 0;
      pouchAt = lerp(0.56, 0.08, smooth(0.35, 0.95, g));
      neckBulge = g > 0.75 && g < 1.8 ? 0.07 * Math.sin(Math.PI * clamp((g - 0.75) / 1.05)) : 0;
      neckAt = lerp(0.95, 0.05, clamp((g - 0.75) / 1.05));
      wantJaw = g < 0.2 ? 1 - g / 0.2 : 0;
      wantTip = g < 1.0 ? 0.8 * (1 - smooth(0.6, 1, g)) : 0;
      if (g > 1.9) { gulpT = -1; pelican.wink(); }
    }
    jaw += (wantJaw - jaw) * (1 - Math.exp(-dt * 16));
    headTip += (wantTip - headTip) * (1 - Math.exp(-dt * 7));
  }

  function puffAt(pos, n, spread = 1) {
    for (let i = 0; i < n; i++) {
      const d = V(rand(-1, 1), rand(-0.6, 1), rand(-1, 1)).normalize();
      snowPuffs.spawn({
        pos: pos.clone().addScaledVector(d, BALL_R * 0.95), vel: d.multiplyScalar(rand(0.2, 0.9) * spread), life: rand(0.35, 0.95),
        size: rand(0.35, 1.1), grow: 1.1, color: new THREE.Color(0.86, 0.92, 1.05), alpha: 0.85, grav: 1.1, drag: 1.6, rot: rand(-2, 2),
      });
    }
  }

  function onCatch(pos) {
    puffAt(pos, 18, 1.15);
    for (let i = 0; i < 9; i++) {
      trail.spawn({ pos: pos.clone().add(V(0, -0.08, 0.1)), vel: V(rand(-1.1, 1.1), rand(0, 1.2), rand(-0.4, 0.6)), life: rand(0.25, 0.55), size: rand(0.6, 1.5), color: white, drag: 3, grav: 1.5 });
    }
    glints.spawn({ pos: pos.clone().add(V(0.06, 0.08, 0.2)), life: 0.4, size: 2.2, color: new THREE.Color(5, 4, 2.4) });
  }

  return {
    groups, update, onCatch, ringBell, tossFish,
    mouthState: () => ({ jaw, pouchBulge, pouchAt, neckBulge, neckBulgeAt: neckAt, headTip }),
    /** called before each season is drawn */
    tint(look) { white.set(look.accent.spark).multiplyScalar(2.6); trail.update(0); dust.material.uniforms.uSize.value = 0.16; },
    dustColor(c) { for (const d of dust.list) d.color = c; },
    setPointScale(v) { for (const p of [motes, glints, snowPuffs, pollen, trail, dust]) p.material.uniforms.uScale.value = v; },
  };
}
