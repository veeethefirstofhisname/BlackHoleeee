import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, rng, mesh, mergeStatic, merge, paint, canvas, tex, taper, curve, pixels, fbm3, grainCanvas, normalFromHeight, rod } from '../util.js';
import {
  sky, terrain, scrollTerrain, groundMaps, road, pnoise, scatter, rockGeo, fenceGeo, vertexMat, softLeaf, card, range, wanderer, moveWanderers,
  barkMaterial, foliageMaterial, forest, clock, tuftGeo, grassMat,
} from './common.js';
import { glowTexture, LAMP_POS } from '../bike.js';

/* A bough of needles with snow resting on top. */
function boughTexture() {
  const [c, g] = canvas(256, 256);
  const r = rng(44);
  const needle = (x, y, a, len, col, w) => { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * len, y + Math.sin(a) * len); g.stroke(); };
  for (let k = 0; k < 9; k++) {
    const t = k / 8, x = 128 + (t - 0.5) * 210, y = 100 + Math.abs(t - 0.5) * 70;
    for (let i = 0; i < 190; i++) {
      const dx = r.range(-24, 24), dy = r.range(-4, 40) * (1 - Math.abs(t - 0.5));
      needle(x + dx, y + dy, Math.PI / 2 + r.range(-0.9, 0.9), r.range(12, 30), r.pick(['#15362c', '#1d4636', '#285a43', '#0f2a24']), r.range(1.2, 2.4));
    }
  }
  for (let i = 0; i < 210; i++) {
    const t = r(), x = 128 + (t - 0.5) * 205, y = 92 + Math.abs(t - 0.5) * 78 + r.range(-9, 9);
    const rad = r.range(5, 13) * (1 - Math.abs(t - 0.5) * 0.7);
    const gr = g.createRadialGradient(x, y - rad * 0.4, 1, x, y, rad);
    gr.addColorStop(0, '#ffffff'); gr.addColorStop(0.7, '#dde9fb'); gr.addColorStop(1, 'rgba(160,185,225,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, rad, 0, TAU); g.fill();
  }
  return tex(c);
}

function pine(seed) {
  const r = rng(seed);
  const H = 3.2;
  const leaves = [];
  const white = new THREE.Color(1, 1, 1), c = new THREE.Color();
  const TIERS = 17;
  for (let i = 0; i < TIERS; i++) {
    const t = i / (TIERS - 1);
    const y = lerp(0.55, H - 0.2, t);
    const rad = lerp(1.05, 0.16, Math.pow(t, 0.85)) * r.range(0.88, 1.1);
    const n = Math.round(lerp(12, 6, t));
    const a0 = r() * TAU;
    for (let k = 0; k < n; k++) {
      const a = a0 + (k / n) * TAU + r.range(-0.2, 0.2);
      const dir = V(Math.cos(a), 0, Math.sin(a));
      const g = new THREE.PlaneGeometry(rad * 1.25, rad * 1.12, 2, 3);
      const p = g.attributes.position;
      for (let q = 0; q < p.count; q++) {
        const x = p.getX(q), yy = p.getY(q);
        const along = 0.5 - yy / (rad * 1.12);      // 0 at trunk, 1 at the tip
        const droop = -along * along * rad * 0.42 - Math.abs(x) * 0.18 + 0.07;
        p.setXYZ(q, x, droop, along * rad);
      }
      g.rotateY(Math.atan2(dir.x, dir.z));
      g.translate(0, y + r.range(-0.06, 0.06), 0);
      const nn = g.attributes.normal, out = V(dir.x * 0.6, 0.85, dir.z * 0.6 + 0.2).normalize();
      for (let q = 0; q < nn.count; q++) nn.setXYZ(q, out.x, out.y, out.z);
      c.copy(white).multiplyScalar(r.range(0.82, 1.08));
      paint(g, c);
      leaves.push(g);
    }
  }
  for (let k = 0; k < 6; k++) {
    const n = V(r.range(-0.5, 0.5), 0.2, 1).normalize();
    leaves.push(card(0.34, 0.5, V(r.range(-0.05, 0.05), H - 0.15, r.range(-0.05, 0.05)), n, 0, white, V(0, 0.8, 0.5)));
  }
  const trunk = new THREE.CylinderGeometry(0.03, 0.13, H - 0.2, 9).translate(0, (H - 0.2) / 2, 0);
  return { wood: paint(trunk, 0xffffff), leaves: merge(leaves) };
}

function cabin() {
  const g = new THREE.Group();
  const bark = barkMaterial(0x8a5a38);
  const ends = new THREE.MeshStandardMaterial({ color: 0xb98a58, roughness: 0.85 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x3a2416, roughness: 0.85 });
  const snow = new THREE.MeshStandardMaterial({ color: 0xdfe9ff, roughness: 0.6, emissive: 0x0b1230 });
  const stone = new THREE.MeshStandardMaterial({ color: 0x6d6a70, roughness: 0.95 });
  const glow = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.6, 1.85, 0.55) });
  const r = rng(90);
  const W = 2.6, D = 1.9, R = 0.105;
  const log = (len, x, y, z, alongX) => {
    const geo = new THREE.CylinderGeometry(R, R, len, 12);
    alongX ? geo.rotateZ(Math.PI / 2) : geo.rotateX(Math.PI / 2);
    g.add(mesh(geo, [bark, ends, ends], { pos: [x, y, z], cast: false }));
  };
  for (let i = 0; i < 8; i++) {
    const y = 0.1 + i * 0.185;
    log(W + 0.36 + r.range(-0.06, 0.06), 0, y, D / 2, true);
    log(W + 0.36, 0, y, -D / 2, true);
    log(D + 0.36, -W / 2, y + 0.09, 0, false);
    log(D + 0.36, W / 2, y + 0.09, 0, false);
  }
  const top = 1.55, rise = 0.95;
  const tri = new THREE.Shape([new THREE.Vector2(-D / 2, 0), new THREE.Vector2(D / 2, 0), new THREE.Vector2(0, rise)]);
  for (const x of [-W / 2 - 0.02, W / 2 - 0.06]) g.add(mesh(new THREE.ExtrudeGeometry(tri, { depth: 0.08, bevelEnabled: false }).rotateY(Math.PI / 2), dark, { pos: [x, top, 0], cast: false }));
  const slope = Math.atan2(rise, D / 2), len = Math.hypot(D / 2, rise) + 0.32;
  for (const s of [-1, 1]) {
    const roof = new THREE.Group();
    roof.position.set(0, top + rise, 0);
    roof.rotation.x = s * slope;
    roof.add(mesh(new THREE.BoxGeometry(W + 0.55, 0.08, len), dark, { pos: [0, -0.01, s * len / 2], cast: false }));
    const cover = new THREE.BoxGeometry(W + 0.6, 0.17, len, 24, 2, 12);
    const p = cover.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i);
      if (p.getY(i) > 0) p.setY(i, p.getY(i) + (fbm3(x * 2.4, z * 2.4, s, 3) - 0.5) * 0.11);
      else if (Math.abs(z - (s * len) / 2) < 0.01) p.setY(i, p.getY(i) - fbm3(x * 6, 1, 2, 3) * 0.12);
    }
    cover.computeVertexNormals();
    roof.add(mesh(cover, snow, { pos: [0, 0.11, s * len / 2], cast: false }));
    g.add(roof);
  }
  // icicles along the front eave
  const ice = new THREE.MeshPhysicalMaterial({ color: 0xcfe4ff, roughness: 0.05, clearcoat: 1, transparent: true, opacity: 0.75, emissive: 0x18243c });
  for (let x = -1.55; x < 1.55; x += 0.09) {
    const l = r.range(0.04, 0.2);
    g.add(mesh(new THREE.ConeGeometry(0.014, l, 6).rotateX(Math.PI), ice, { pos: [x + r.range(-0.03, 0.03), top - 0.19 - l / 2, D / 2 + 0.3], cast: false }));
  }
  // chimney
  for (let i = 0; i < 46; i++) {
    const y = 1.75 + Math.floor(i / 4) * 0.12, a = (i % 4) / 4 * TAU + Math.floor(i / 4) * 0.4;
    g.add(mesh(new THREE.BoxGeometry(0.2, 0.115, 0.2), stone, { pos: [0.75 + Math.cos(a) * 0.07, y, -0.3 + Math.sin(a) * 0.07], rot: [0, r() * 0.4, 0], cast: false }));
  }
  g.add(mesh(new THREE.BoxGeometry(0.42, 0.09, 0.42), snow, { pos: [0.75, 3.18, -0.3], cast: false }));
  const windowAt = (x, y, w, h) => {
    const z = D / 2 + R + 0.005;
    g.add(mesh(new THREE.PlaneGeometry(w, h), glow, { pos: [x, y, z], cast: false }));
    const bar = (bw, bh, bx, by) => g.add(mesh(new THREE.BoxGeometry(bw, bh, 0.05), dark, { pos: [bx, by, z + 0.015], cast: false }));
    bar(w + 0.1, 0.06, x, y + h / 2); bar(w + 0.16, 0.09, x, y - h / 2); bar(0.06, h, x - w / 2, y); bar(0.06, h, x + w / 2, y); bar(0.03, h, x, y); bar(w, 0.03, x, y);
    for (const s of [-1, 1]) g.add(mesh(new THREE.BoxGeometry(w * 0.36, h + 0.06, 0.04), new THREE.MeshStandardMaterial({ color: 0x7a2a22, roughness: 0.8 }), { pos: [x + s * (w / 2 + w * 0.21), y, z + 0.01], cast: false }));
    g.add(mesh(new THREE.BoxGeometry(w + 0.18, 0.06, 0.1), snow, { pos: [x, y - h / 2 + 0.06, z + 0.03], cast: false }));
  };
  windowAt(-0.72, 0.86, 0.46, 0.46);
  windowAt(0.78, 0.86, 0.46, 0.46);
  g.add(mesh(new THREE.BoxGeometry(0.52, 1.06, 0.06), dark, { pos: [0.04, 0.54, D / 2 + R], cast: false }));
  for (let i = -2; i <= 2; i++) g.add(mesh(new THREE.BoxGeometry(0.008, 1.02, 0.01), stone, { pos: [0.04 + i * 0.1, 0.54, D / 2 + R + 0.035], cast: false }));
  g.add(mesh(new THREE.TorusGeometry(0.11, 0.035, 8, 24), new THREE.MeshStandardMaterial({ color: 0x1f5a34, roughness: 0.9 }), { pos: [0.04, 0.82, D / 2 + R + 0.05], cast: false }));
  g.add(mesh(new THREE.SphereGeometry(0.028, 8, 8), new THREE.MeshStandardMaterial({ color: 0xc31f26, emissive: 0x3a0507 }), { pos: [0.04, 0.71, D / 2 + R + 0.08], cast: false }));
  g.add(mesh(new THREE.SphereGeometry(0.03, 10, 8), new THREE.MeshStandardMaterial({ color: 0xd4a24a, metalness: 1, roughness: 0.3 }), { pos: [0.22, 0.55, D / 2 + R + 0.05], cast: false }));
  // porch lantern
  g.add(mesh(new THREE.BoxGeometry(0.07, 0.11, 0.07), glow, { pos: [-0.34, 1.0, D / 2 + R + 0.08], cast: false }));
  g.add(mesh(new THREE.ConeGeometry(0.07, 0.06, 4), dark, { pos: [-0.34, 1.085, D / 2 + R + 0.08], cast: false }));
  // stacked firewood
  for (let row = 0; row < 3; row++) for (let i = 0; i < 6 - row; i++) {
    const geo = new THREE.CylinderGeometry(0.085, 0.085, 0.45, 9).rotateX(Math.PI / 2);
    g.add(mesh(geo, [bark, ends, ends], { pos: [1.52 + i * 0.17 + row * 0.085, 0.09 + row * 0.15, D / 2 - 0.1], cast: false }));
  }
  g.add(mesh(new THREE.BoxGeometry(0.95, 0.07, 0.5), snow, { pos: [1.94, 0.51, D / 2 - 0.1], cast: false }));
  // light spilling over the snow
  const spill = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 2.2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: glowTexture('rgba(255,255,255,0.8)', 'rgba(255,255,255,0.35)'), color: 0xff9a3a, transparent: true, opacity: 0.4, blending: THREE.AdditiveBlending, depthWrite: false }));
  spill.position.set(0, 0.06, D / 2 + 1);
  g.add(spill);
  const haloMap = glowTexture();
  for (const [x, y, s] of [[-0.72, 0.86, 1.3], [0.78, 0.86, 1.3], [-0.34, 1, 0.7]]) {
    const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: haloMap, color: 0xff9c3c, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false }));
    h.position.set(x, y, D / 2 + 0.25);
    h.scale.set(s, s, 1);
    g.add(h);
  }
  return mergeStatic(g);
}

function snowman() {
  const g = new THREE.Group();
  const nm = normalFromHeight(grainCanvas(256, 30, 4, 2), 2.5);
  const snow = new THREE.MeshStandardMaterial({ color: 0xeef4ff, roughness: 0.7, normalMap: nm, emissive: 0x0a1028 });
  const coal = new THREE.MeshStandardMaterial({ color: 0x14141a, roughness: 0.6 });
  g.add(mesh(new THREE.SphereGeometry(0.34, 28, 22), snow, { pos: [0, 0.3, 0], cast: false }));
  g.add(mesh(new THREE.SphereGeometry(0.245, 28, 22), snow, { pos: [0, 0.76, 0], cast: false }));
  g.add(mesh(new THREE.SphereGeometry(0.165, 28, 22), snow, { pos: [0, 1.1, 0], cast: false }));
  g.add(mesh(new THREE.ConeGeometry(0.03, 0.17, 10).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xe8701a }), { pos: [0, 1.1, 0.23], cast: false }));
  for (const x of [-0.055, 0.055]) g.add(mesh(new THREE.SphereGeometry(0.022, 8, 8), coal, { pos: [x, 1.15, 0.15], cast: false }));
  for (let i = 0; i < 3; i++) g.add(mesh(new THREE.SphereGeometry(0.026, 8, 8), coal, { pos: [0, 0.66 + i * 0.1, 0.24], cast: false }));
  const red = new THREE.MeshStandardMaterial({ color: 0xa61b2b, roughness: 0.9 });
  g.add(mesh(new THREE.TorusGeometry(0.16, 0.038, 10, 28).rotateX(Math.PI / 2), red, { pos: [0, 0.97, 0], cast: false }));
  g.add(mesh(new THREE.BoxGeometry(0.08, 0.28, 0.035), red, { pos: [0.09, 0.82, 0.21], rot: [-0.2, 0, 0.12], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.19, 0.19, 0.022, 24), coal, { pos: [0, 1.235, 0], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.115, 0.115, 0.2, 24), coal, { pos: [0, 1.33, 0], cast: false }));
  const twig = new THREE.MeshStandardMaterial({ color: 0x4a3120, roughness: 0.9 });
  for (const s of [-1, 1]) {
    g.add(rod(V(s * 0.2, 0.82, 0), V(s * 0.6, 1.02, 0.03), 0.014, twig, 6, 0.008));
    g.add(rod(V(s * 0.45, 0.94, 0.02), V(s * 0.52, 1.12, 0.05), 0.008, twig, 5));
  }
  return mergeStatic(g);
}

/* Falling snow: a box of flakes that drifts back past the rider and wraps. */
function snowfall(count, box, size, seed) {
  const r = rng(seed);
  const pos = new Float32Array(count * 3), seedA = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    pos.set([r.range(box[0], box[1]), r.range(0, box[3]), r.range(box[4], box[5])], i * 3);
    seedA[i] = r();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('aSeed', new THREE.BufferAttribute(seedA, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: {
      uTime: clock.uTime, uDist: clock.uDist, uSize: { value: size }, uScale: { value: 1000 },
      uW: { value: box[1] - box[0] }, uX0: { value: box[0] }, uH: { value: box[3] },
      uLamp: { value: LAMP_POS.clone() }, uBeam: { value: V(1, -0.36, 0).normalize() },
    },
    vertexShader: `
      attribute float aSeed; uniform float uTime, uDist, uSize, uScale, uW, uX0, uH; uniform vec3 uLamp, uBeam;
      varying float vA; varying vec3 vCol;
      void main(){
        vec3 p = position;
        p.y = mod(p.y - uTime*(0.34 + aSeed*0.42), uH);
        p.x = mod(p.x - uDist*(0.7 + aSeed*0.5) + sin(uTime*(0.6+aSeed) + aSeed*40.0)*0.35 - uX0, uW) + uX0;
        p.z += sin(uTime*0.7 + aSeed*23.0)*0.25;
        vec3 d = p - uLamp; float L = length(d);
        float cone = smoothstep(0.90, 0.975, dot(d/max(L,1e-3), uBeam)) * smoothstep(6.5, 0.3, L);
        vCol = vec3(0.72,0.8,1.0)*(0.42 + aSeed*0.3) + vec3(3.4,2.4,1.2)*cone;
        vA = 0.5 + 0.5*aSeed + cone;
        vec4 mv = modelViewMatrix * vec4(p,1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = uSize*(0.45 + aSeed*aSeed*1.1 + cone*0.35)*uScale / -mv.z;
      }`,
    fragmentShader: `
      varying float vA; varying vec3 vCol;
      void main(){ float d = length(gl_PointCoord - 0.5)*2.0; float a = smoothstep(1.0, 0.15, d);
        if (a < 0.02) discard; gl_FragColor = vec4(vCol, a*min(vA,1.0)*0.9); }`,
    transparent: true, depthWrite: false,
  });
  const pts = new THREE.Points(g, m);
  pts.frustumCulled = false;
  pts.renderOrder = 3;
  return pts;
}

export function createWinter() {
  const group = new THREE.Group();
  const r = rng(4004);
  group.add(sky({ top: 0x050820, mid: 0x111a46, hor: 0x35457a, moon: [-0.1, 0.12], moonOn: 1, stars: 1, aurora: 0.42, cloud: 0.26, cloudLit: 0x3d4c80, cloudDark: 0x151c40 }));

  const height = (x, z) => {
    const drift = (pnoise(x, z, 0.2) - 0.45) * 0.35 * smooth(-1.1, -3, z);
    const near = smooth(-10, -24, z) * (pnoise(x, z, 0.05) - 0.4) * 5;
    const far = smooth(-28, -50, z) * (pnoise(x, z, 0.035) - 0.3) * 8;
    return drift + Math.max(near, -0.2) + Math.max(0, far);
  };
  const maps = groundMaps('snow');
  const s1 = new THREE.Color(0xaabbe6), s2 = new THREE.Color(0xe4eeff), s3 = new THREE.Color(0x7d92c8);
  const ground = terrain({
    z0: -62, height,
    color: (x, y, z, c) => { c.copy(s1).lerp(s2, clamp((pnoise(x, z, 0.16) - 0.4) * 3)).lerp(s3, clamp((pnoise(x + 3, z, 0.3) - 0.55) * 3)); },
    mat: new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.55, sheen: 0.5, sheenColor: new THREE.Color(0x8fa8ff), ...maps, normalScale: new THREE.Vector2(0.45, 0.45) }),
  });
  group.add(ground);
  const track = road('winter');
  group.add(track.mesh);

  // glints on the snow crust
  const glintGeo = new THREE.OctahedronGeometry(1, 0);
  const glintMat = new THREE.ShaderMaterial({
    uniforms: { uTime: clock.uTime, uDist: clock.uDist },
    vertexShader: `uniform float uTime, uDist; varying float vT; void main(){
      mat4 m = instanceMatrix; float ph = m[3].x*91.7 + m[3].z*37.3;
      m[3].x = mod(m[3].x - uDist + 14.0, 28.0) - 14.0;
      vT = pow(max(0.0, sin(uTime*2.2 + ph + uDist*3.0)), 24.0);
      gl_Position = projectionMatrix*modelViewMatrix*m*vec4(position*(0.4+vT),1.0); }`,
    fragmentShader: 'varying float vT; void main(){ gl_FragColor = vec4(vec3(2.2,2.5,3.2)*vT, vT); }',
    transparent: true, depthWrite: false,
  });
  const glints = new THREE.InstancedMesh(glintGeo, glintMat, 500);
  const mm = new THREE.Matrix4();
  for (let i = 0; i < 500; i++) {
    const z = i < 420 ? -r.range(0.9, 8) : r.range(0.9, 3.2);
    mm.makeScale(0.012, 0.012, 0.012).setPosition(r.range(-14, 14), 0.04, z);
    glints.setMatrixAt(i, mm);
  }
  glints.frustumCulled = false;
  group.add(glints);

  // snow peaks under the moon
  const snowPaint = (m, rock, snow, line) => {
    const g = m.geometry, p = g.attributes.position, n = g.attributes.normal, c = g.attributes.color;
    const a = new THREE.Color(rock), b = new THREE.Color(snow), t = new THREE.Color();
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
      const slope = 1 - n.getY(i);
      const k = clamp((y - line) * 0.55 + (pnoise(x, z * 2, 0.5) - 0.5) * 3.2 - smooth(0.32, 0.62, slope) * 1.1 + 0.45);
      t.copy(a).lerp(b, k);
      c.setXYZ(i, t.r, t.g, t.b);
    }
    return m;
  };
  const peaks = [
    snowPaint(range({ z: -98, depth: 30, amp: 14.5, freq: 0.042, seed: 21, colorFn: (x, y, z, c) => c.set(0x333e6a) }), 0x2a3560, 0xb9caf4, 3.4),
    snowPaint(range({ z: -68, depth: 18, amp: 7, freq: 0.06, seed: 27, colorFn: (x, y, z, c) => c.set(0x1c2546) }), 0x172044, 0x7f93c8, 2.3),
  ];
  group.add(...peaks);

  // pine forest
  const protos = [pine(5), pine(17), pine(23)];
  const bough = boughTexture();
  const spots = [];
  for (let i = 0; i < 16; i++) {
    const near = i < 7;
    const z = near ? -r.range(3.6, 8) : -r.range(9, 18);
    const x = near ? -21 + i * 6.4 + r.range(-1, 1) : r.range(-22, 22);
    spots.push({ proto: i % 3, x, z, y: height(x, z) - 0.08, s: near ? r.range(0.62, 0.98) : r.range(0.7, 1.1), ry: r() * TAU });
  }
  const bark = () => barkMaterial(0x3a2a24);
  const leafM = () => softLeaf(foliageMaterial(bough, { emissive: 0x0d1838, emissiveIntensity: 0.5 }));
  forest(group, protos, spots, bark, leafM, { span: 44.8, sway: 0.003 });
  const farSpots = Array.from({ length: 170 }, (_, i) => {
    const x = r.range(-60, 60), z = -r.range(17, 52);
    return { proto: i % 3, x, z, y: height(x, z) - 0.15, s: r.range(0.55, 1.1), ry: r() * TAU };
  });
  forest(group, protos, farSpots, bark, leafM, { span: 120, sway: 0.002 });

  scatter(group, fenceGeo('rail', true), vertexMat(0.8), 28, (i) => ({ x: -22.4 + i * 1.6, z: -2.7 }), { span: 44.8 });
  const mound = new THREE.MeshStandardMaterial({ color: 0xd4e0fb, roughness: 0.65, emissive: 0x0a1330 });
  scatter(group, rockGeo(11), mound, 90, (i, rr) => {
    const z = i < 66 ? -rr.range(0.95, 8) : rr.range(0.98, 3);
    return { x: rr.range(-22, 22), z, y: 0, s: rr.range(0.06, i % 7 === 0 ? 0.34 : 0.16), sy: 0.7, ry: rr() * TAU };
  }, { seed: 61 });
  const dry = tuftGeo(19, { blades: 7, h: 0.2, w: 0.006, bend: 0.1, root: 0x3b3326, tip: 0xc8c0a8 });
  scatter(group, dry, grassMat(), 240, (i, rr) => ({ z: i < 180 ? -rr.range(0.95, 6) : rr.range(0.98, 3), s: rr.range(0.5, 1.1), ry: rr() * TAU }), { sway: 0.4, seed: 62 });

  // lamp posts beside the track
  const postParts = [
    paint(new THREE.CylinderGeometry(0.028, 0.045, 1.55, 10).translate(0, 0.775, 0), 0x171b26),
    paint(new THREE.CylinderGeometry(0.07, 0.09, 0.12, 10).translate(0, 0.06, 0), 0x171b26),
    paint(new THREE.ConeGeometry(0.14, 0.11, 6).translate(0, 1.82, 0), 0x171b26),
    paint(new THREE.SphereGeometry(0.11, 10, 8).scale(1, 0.4, 1).translate(0, 1.87, 0), 0xeaf1ff),
  ];
  scatter(group, merge(postParts), vertexMat(0.5, { metalness: 0.4 }), 4, (i) => ({ x: -19 + i * 11, z: -2.1 }), { span: 44 });
  scatter(group, new THREE.CylinderGeometry(0.085, 0.06, 0.2, 6).translate(0, 1.66, 0), new THREE.MeshBasicMaterial({ color: new THREE.Color(4, 2.3, 0.8) }), 4, (i) => ({ x: -19 + i * 11, z: -2.1 }), { span: 44 });
  const lampGlow = glowTexture();
  const halos = Array.from({ length: 4 }, (_, i) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: lampGlow, color: 0xffae52, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false }));
    s.scale.set(1.25, 1.25, 1);
    group.add(s);
    return { s, x0: -19 + i * 11 };
  });

  const wander = [];
  const cab = cabin(); group.add(cab);
  wanderer(wander, cab, -3.4, -5.6, 44.8);
  cab.rotation.y = 0.2; cab.scale.setScalar(0.95);
  const sm = snowman(); group.add(sm); wanderer(wander, sm, 4.6, -3.6, 44.8); sm.scale.setScalar(0.92);
  const cab2 = cabin(); group.add(cab2); wanderer(wander, cab2, 20, -26, 96); cab2.position.y = 0.35;

  // chimney smoke
  const smokeTex = tex(pixels(128, 128, (u, v) => {
    const d = Math.hypot(u - 0.5, v - 0.5) * 2;
    const n = fbm3(u * 7, v * 7, 1, 4);
    const k = clamp(1 - d - (n - 0.5) * 0.9) * 255;
    return [255, 255, 255, k];
  }));
  const smoke = Array.from({ length: 16 }, (_, i) => {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: smokeTex, color: 0x8b98c4, transparent: true, depthWrite: false }));
    group.add(s);
    return { s, p: i / 16 };
  });

  const flakes = snowfall(2600, [-13, 13, 0, 6.5, -8, 5], 0.034, 7);
  const farFlakes = snowfall(3600, [-34, 24, 0, 11, -30, -8], 0.05, 9);
  group.add(flakes, farFlakes);

  const cabinLight = V();
  function update(dt, t, dist, ctx) {
    scrollTerrain(ground, dist);
    peaks.forEach((h) => scrollTerrain(h, dist));
    track.scroll(dist);
    moveWanderers(wander, dist, t);
    for (const h of halos) h.s.position.set(((((h.x0 - dist + 2.1 * 0.325 + 22) % 44) + 44) % 44) - 22 - 2.1 * 0.325, 1.66, -1.98);
    cabinLight.set(cab.position.x, 0.95, cab.position.z + 1.5);
    for (const q of smoke) {
      const k = (t * 0.16 + q.p) % 1;
      q.s.position.set(cab.position.x + 0.75 - k * k * 2.3 + Math.sin(k * 9 + q.p * 20) * 0.1, 3.05 + k * 1.5, cab.position.z - 0.3);
      q.s.scale.setScalar(0.22 + k * 0.85);
      q.s.material.opacity = Math.sin(k * Math.PI) * 0.4;
      q.s.material.rotation = q.p * 9 + k * 2;
    }
    if (ctx) flakes.material.uniforms.uScale.value = farFlakes.material.uniforms.uScale.value = ctx.pointScale;
  }

  return {
    id: 'winter', title: 'FROSTED ALPINE DUSK', group, update, cabinLight,
    look: {
      sun: { color: 0x9fb4ff, int: 1.75 }, hemi: { sky: 0x4a5a9c, ground: 0x2a3050, int: 1.25 }, rim: { color: 0x7fb6ff, int: 2.6 },
      fog: { color: 0x25305c, density: 0.011 }, exposure: 1.05, lamp: 1,
      env: { zenith: 0x0a1030, horizon: 0x4a5a95, ground: 0x6b7db0, sun: 0xc8d6ff, sunPow: 10, warm: 0xffa04a },
      accent: { frame: 0x17567a, trim: 0xe3e8f2, sheen: 0x9ac4ff, spark: 0xbfe0ff },
      bloom: 0.9, flare: 0,
    },
  };
}
