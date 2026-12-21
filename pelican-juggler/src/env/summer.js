import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, rng, mesh, mergeStatic, merge, paint, canvas, tex, taper, curve, gridGeo } from '../util.js';
import {
  sky, terrain, scrollTerrain, groundMaps, road, pnoise, scatter, tuftGeo, grassMat, rockGeo, vertexMat, softLeaf, wanderer, moveWanderers, clock,
} from './common.js';

const SUN = [-0.015, 0.14];

const oceanFrag = `
uniform float uTime, uDist; uniform vec3 uSun, uFog; uniform float uFogDensity;
varying vec3 vW;
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float waves(vec2 p){
  float h = 0.0;
  h += sin(p.y*1.35 + uTime*1.5 + noise(p*0.35)*3.0)*0.045;
  h += sin(p.y*2.7 + p.x*0.9 + uTime*2.1)*0.016;
  h += (noise(p*1.9 + vec2(uTime*0.45, uTime*0.3))-0.5)*0.09;
  h += (noise(p*5.3 - vec2(uTime*0.7, -uTime*0.5))-0.5)*0.03;
  h += (noise(p*0.42 + vec2(uTime*0.11))-0.5)*0.22;
  return h;
}
void main(){
  vec2 p = vec2(vW.x + uDist, vW.z);
  vec3 V = normalize(cameraPosition - vW);
  float d = length(cameraPosition - vW);
  float e = 0.06 + d*0.004;
  float h0 = waves(p);
  vec3 N = normalize(vec3(h0 - waves(p+vec2(e,0)), e*1.15, h0 - waves(p+vec2(0,e))));
  float off = -(vW.z + 8.9);              // metres beyond the waterline
  vec3 R = reflect(-V, N); R.y = abs(R.y);
  vec3 skyc = mix(vec3(0.62,0.80,0.90), vec3(0.04,0.22,0.55), smoothstep(0.0,0.42,R.y));
  vec3 water = mix(vec3(0.13,0.62,0.56), vec3(0.008,0.23,0.34), smoothstep(0.0,11.0,off));
  water = mix(water, vec3(0.006,0.11,0.25), smoothstep(14.0,70.0,off));
  water += vec3(0.0,0.10,0.07)*clamp(h0*7.0,0.0,1.0)*(1.0-smoothstep(0.0,30.0,off));
  float F = 0.02 + 0.98*pow(1.0-max(dot(N,V),0.0),5.0);
  vec3 col = mix(water, skyc, clamp(F,0.0,0.75));
  float s = max(dot(R, uSun),0.0);
  col += vec3(1.0,0.86,0.58)*(pow(s,500.0)*9.0 + pow(s,40.0)*0.22);
  float tw = step(0.945, noise(p*vec2(9.0,15.0) + uTime*2.3)) * pow(max(dot(R,uSun),0.0), 14.0);
  col += vec3(1.0,0.92,0.7)*tw*6.0;
  // surf: the swash at the shore and breaker lines rolling in
  float wob = noise(vec2(p.x*0.9, uTime*0.25))*0.9 + noise(vec2(p.x*3.7, uTime*0.6))*0.22;
  float swash = sin(uTime*0.85 + noise(vec2(p.x*0.18,0.0))*5.0)*0.4;
  float edge = off + wob - 0.75 + swash;
  float lace = smoothstep(0.34, 0.75, noise(p*vec2(7.0,11.0) + vec2(0.0,uTime*0.8))*0.62 + noise(p*19.0)*0.38);
  float foam = smoothstep(0.55,0.0,edge) * (0.45 + 0.55*lace);
  for (int i=0;i<3;i++){
    float ph = fract(uTime*0.085 + float(i)/3.0);
    float line = (1.0-ph)*8.5;
    float dd = off + wob*0.8 - line;
    foam += smoothstep(0.42,0.0,abs(dd-0.1)) * lace * sin(ph*3.14159) * smoothstep(0.3,0.65,noise(vec2(p.x*0.33+float(i)*9.0, line*0.2)));
  }
  col = mix(col, vec3(0.93,0.97,0.98), clamp(foam,0.0,1.0));
  float alpha = smoothstep(-0.22, 0.06, edge);
  alpha = max(alpha*mix(0.62,1.0,smoothstep(0.0,3.5,off)), clamp(foam,0.0,1.0)*smoothstep(-0.3,0.0,edge));
  float ff = 1.0 - exp(-uFogDensity*uFogDensity*d*d);
  col = mix(col, uFog, ff);
  gl_FragColor = vec4(col, alpha);
}`;

function palm(seed) {
  const r = rng(seed);
  const lean = r.range(0.25, 0.7) * r.sign(), H = r.range(2.7, 3.4);
  const trunk = new THREE.CatmullRomCurve3([V(0, 0, 0), V(lean * 0.15, H * 0.35, 0), V(lean * 0.55, H * 0.7, 0), V(lean, H, 0)]);
  const tg = taper(trunk, (u) => lerp(0.13, 0.07, u) * (1 + 0.14 * Math.pow(Math.abs(Math.sin(u * 62)), 0.3) - 0.07) + (u < 0.06 ? (0.06 - u) : 0), { nu: 130, nr: 12 });
  {
    const col = new Float32Array(tg.attributes.position.count * 3);
    const c = new THREE.Color();
    for (let i = 0; i < tg.attributes.position.count; i++) {
      const u = tg.attributes.uv.getX(i);
      c.set(0x8a6a48).multiplyScalar(0.7 + 0.45 * Math.abs(Math.sin(u * 62)) + r.range(-0.08, 0.08));
      col.set([c.r, c.g, c.b], i * 3);
    }
    tg.setAttribute('color', new THREE.BufferAttribute(col, 3));
  }
  const top = V(lean, H, 0);
  const pos = [], nor = [], col = [], idx = [];
  const c = new THREE.Color();
  const tri = (a, b, cc, color, n) => {
    const k = pos.length / 3;
    for (const p of [a, b, cc]) { pos.push(p.x, p.y, p.z); nor.push(n.x, n.y, n.z); col.push(color.r, color.g, color.b); }
    idx.push(k, k + 1, k + 2);
  };
  const FR = 12;
  for (let f = 0; f < FR; f++) {
    const a = (f / FR) * TAU + r.range(-0.2, 0.2), len = r.range(1.25, 1.75), rise = r.range(0.1, 0.75);
    const dir = V(Math.cos(a), 0, Math.sin(a));
    const spine = new THREE.QuadraticBezierCurve3(top, top.clone().addScaledVector(dir, len * 0.55).add(V(0, rise, 0)), top.clone().addScaledVector(dir, len).add(V(0, rise - r.range(0.55, 1.05), 0)));
    const green = r() < 0.15 ? 0x87782c : r.pick([0x25601f, 0x327224, 0x1d5222]);
    const side = V(-dir.z, 0, dir.x);
    for (let i = 1; i < 34; i++) {
      const u = i / 34, p = spine.getPoint(u), t = spine.getTangent(u);
      const l = Math.sin(Math.PI * (u * 0.86 + 0.1)) * 0.42;
      for (const s of [-1, 1]) {
        const tip = p.clone().addScaledVector(side, s * l * 0.82).addScaledVector(t, l * 0.55).add(V(0, -l * 0.42, 0));
        c.set(green).multiplyScalar(r.range(0.8, 1.2) * (s > 0 ? 1.1 : 0.85));
        tri(p, p.clone().addScaledVector(t, 0.065), tip, c, V(dir.x * 0.3, 1, dir.z * 0.3).normalize());
      }
    }
    const mid = taper(spine, (u) => lerp(0.022, 0.004, u), { nu: 16, nr: 5 });
    paint(mid, 0x8ea13c);
    const base = pos.length / 3;
    pos.push(...mid.attributes.position.array); nor.push(...mid.attributes.normal.array); col.push(...mid.attributes.color.array);
    for (const q of mid.index.array) idx.push(q + base);
  }
  const fr = new THREE.BufferGeometry();
  fr.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  fr.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  fr.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  fr.setIndex(idx);
  const nuts = [];
  for (let i = 0; i < 5; i++) {
    const a = (i / 5) * TAU;
    const n = new THREE.SphereGeometry(0.085, 14, 12);
    n.translate(top.x + Math.cos(a) * 0.11, top.y - 0.11 - (i % 2) * 0.05, Math.sin(a) * 0.11);
    nuts.push(paint(n, 0x6b4a26));
  }
  return { trunk: merge([tg, ...nuts]), fronds: fr };
}

function sailboat(sail, hullColor) {
  const g = new THREE.Group();
  const hull = new THREE.MeshPhysicalMaterial({ color: hullColor, roughness: 0.35, clearcoat: 0.8 });
  const wood = new THREE.MeshStandardMaterial({ color: 0x7b5433, roughness: 0.7 });
  const cloth = new THREE.MeshStandardMaterial({ color: sail, roughness: 0.8, side: THREE.DoubleSide, emissive: sail, emissiveIntensity: 0.16 });
  const hg = gridGeo(30, 16, (u, v, out) => {
    const x = lerp(-1.3, 1.5, u), a = lerp(-Math.PI / 2, Math.PI / 2, v);
    const w = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(u * 2 - 0.9) / 1.1, 2.4)), 0.7) * 0.45;
    out.set(x, 0.32 - Math.cos(a) * 0.42 * Math.sqrt(w / 0.45) + (u > 0.8 ? (u - 0.8) * 0.5 : 0), Math.sin(a) * w);
  });
  hg.computeVertexNormals();
  const h = mesh(hg, hull, { cast: false }); h.material.side = THREE.DoubleSide; g.add(h);
  g.add(mesh(new THREE.BoxGeometry(2.3, 0.05, 0.62), wood, { pos: [0, 0.3, 0], cast: false }));
  g.add(mesh(new THREE.CylinderGeometry(0.025, 0.035, 3, 8), wood, { pos: [0.1, 1.8, 0], cast: false }));
  const main = gridGeo(12, 12, (u, v, out) => {
    const y = lerp(0.5, 3.2, u), w = (1 - u) * 1.3 * v;
    out.set(0.06 - w, y, Math.sin(v * Math.PI) * Math.sin(u * Math.PI * 0.9) * 0.28);
  });
  const jib = gridGeo(12, 12, (u, v, out) => {
    const y = lerp(0.5, 2.9, u), w = (1 - u) * 1.15 * v;
    out.set(0.16 + w, y, Math.sin(v * Math.PI) * Math.sin(u * Math.PI) * 0.2);
  });
  g.add(mesh(main, cloth, { cast: false }), mesh(jib, cloth, { cast: false }));
  g.add(mesh(new THREE.ConeGeometry(0.07, 0.3, 3).rotateZ(Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xd8352a }), { pos: [-0.05, 3.3, 0], cast: false }));
  return mergeStatic(g);
}

function umbrella(a, b) {
  const parts = [];
  const canopy = new THREE.ConeGeometry(0.8, 0.34, 48, 6, true).toNonIndexed();
  const p = canopy.attributes.position, col = new Float32Array(p.count * 3);
  const ca = new THREE.Color(a), cb = new THREE.Color(b);
  for (let i = 0; i < p.count; i += 3) {
    const cx = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3, cz = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;
    const c = Math.floor(((Math.atan2(cz, cx) + Math.PI) / TAU) * 12 + 0.001) % 2 ? ca : cb;
    for (let k = 0; k < 3; k++) col.set([c.r, c.g, c.b], (i + k) * 3);
  }
  for (let i = 0; i < p.count; i++) {
    const rad = Math.hypot(p.getX(i), p.getZ(i)) / 0.8;
    const ang = Math.atan2(p.getZ(i), p.getX(i));
    p.setY(i, p.getY(i) + Math.sin(rad * Math.PI) * 0.07 - rad * Math.pow(Math.abs(Math.sin(ang * 6)), 0.5) * 0.04);
  }
  canopy.setAttribute('color', new THREE.BufferAttribute(col, 3));
  canopy.computeVertexNormals();
  canopy.translate(0, 1.42, 0);
  parts.push(canopy);
  const pole = new THREE.CylinderGeometry(0.018, 0.018, 1.6, 8); pole.translate(0, 0.8, 0); parts.push(paint(pole, 0xd8d8da));
  const knob = new THREE.SphereGeometry(0.04, 8, 8); knob.translate(0, 1.62, 0); parts.push(paint(knob, 0xe0a63a));
  return merge(parts);
}

export function createSummer() {
  const group = new THREE.Group();
  const r = rng(2002);
  group.add(sky({ top: 0x0b5fc4, mid: 0x4fa8e6, hor: 0xc9e8ee, sun: SUN, sunColor: 0xffdc9a, cloud: 0.33, cirrus: 0.3, cloudLit: 0xfffaf0, cloudDark: 0x9ec0dd, disk: 14 }));

  const height = (x, z) => {
    const dune = (pnoise(x, z, 0.16) - 0.5) * 0.35 * smooth(-1.2, -3.5, z) * (1 - smooth(-6, -8, z));
    return dune - smooth(-7.2, -11, z) * 0.55 - smooth(-11, -18, z) * 1.5;
  };
  const maps = groundMaps('sand');
  const dry = new THREE.Color(0xedc987), pale = new THREE.Color(0xf6dca6), wet = new THREE.Color(0x9d7c50);
  const ground = terrain({
    z0: -20, height, nz: 90,
    color: (x, y, z, c) => {
      c.copy(dry).lerp(pale, clamp((pnoise(x, z, 0.2) - 0.4) * 3));
      c.lerp(wet, smooth(-7.6, -9.1, z + (pnoise(x, 0, 0.3) - 0.5) * 0.9));
    },
    mat: new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: 0.9, ...maps, normalScale: new THREE.Vector2(0.55, 0.55) }),
  });
  group.add(ground);
  const walk = road('summer');
  group.add(walk.mesh);

  const sunDir = V(Math.sin(SUN[0]) * Math.cos(SUN[1]), Math.sin(SUN[1]), -Math.cos(SUN[0]) * Math.cos(SUN[1]));
  const ocean = new THREE.Mesh(
    new THREE.PlaneGeometry(700, 320, 1, 1).rotateX(-Math.PI / 2),
    new THREE.ShaderMaterial({
      uniforms: { uTime: clock.uTime, uDist: clock.uDist, uSun: { value: sunDir }, uFog: { value: new THREE.Color(0xbfe0e8) }, uFogDensity: { value: 0.0055 } },
      vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix*vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix*viewMatrix*w; }',
      fragmentShader: oceanFrag, transparent: true, depthWrite: true,
    }),
  );
  ocean.position.set(0, -0.3, -168);
  ocean.renderOrder = 1;
  group.add(ocean);

  // palms
  const trunkMat = () => vertexMat(0.85);
  const frondMat = () => softLeaf(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.55, emissive: 0x0c1c06 }));
  [palm(3), palm(8), palm(21)].forEach((p, k) => {
    const spots = Array.from({ length: 3 }, (_, i) => {
      const x = -20 + (i * 3 + k) * 4.9 + r.range(-1, 1), z = -r.range(3.6, 7.4);
      return { x, z, y: height(x, z) - 0.05, s: r.range(0.82, 1.08), ry: r.range(-0.6, 0.6) };
    });
    scatter(group, p.trunk, trunkMat(), 3, (i) => spots[i], { span: 44.1, sway: 0.0015 });
    scatter(group, p.fronds, frondMat(), 3, (i) => spots[i], { span: 44.1, sway: 0.006, flutter: 0.012 });
  });

  // beach furniture
  [[0xe8483b, 0xfff3df], [0x1e8fc4, 0xfff6e8], [0xf2a81d, 0x2f9e8f]].forEach(([a, b], k) => {
    scatter(group, umbrella(a, b), vertexMat(0.55, { side: THREE.DoubleSide }), 2, (i, rr) => {
      const x = -19 + (i * 3 + k) * 6.3, z = -rr.range(3, 6.6);
      return { x, z, y: height(x, z), s: rr.range(0.75, 0.92), rz: rr.range(-0.16, 0.16), rx: rr.range(0.05, 0.18) };
    }, { span: 40, seed: 50 + k });
    const [c, g] = canvas(64, 128);
    g.fillStyle = `#${new THREE.Color(b).getHexString()}`; g.fillRect(0, 0, 64, 128);
    g.fillStyle = `#${new THREE.Color(a).getHexString()}`;
    for (let y = 8; y < 128; y += 22) g.fillRect(0, y, 64, 10);
    const towel = new THREE.PlaneGeometry(0.55, 1.05).rotateX(-Math.PI / 2);
    scatter(group, towel, new THREE.MeshStandardMaterial({ map: tex(c), roughness: 0.95 }), 2, (i, rr) => {
      const x = -18.2 + (i * 3 + k) * 6.3, z = -rr.range(3, 5.6);
      return { x, z, y: height(x, z) + 0.035, ry: rr.range(-0.5, 0.5) };
    }, { span: 40, seed: 70 + k });
  });
  // shells, pebbles, starfish
  const shell = new THREE.SphereGeometry(1, 16, 8, 0, TAU, 0, Math.PI / 2);
  {
    const p = shell.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + Math.sin(a * 18) * 0.07;
      p.setXYZ(i, p.getX(i) * k, p.getY(i) * 0.42 * k, p.getZ(i) * k);
    }
    shell.computeVertexNormals();
  }
  const near = (rr) => (rr() < 0.72 ? -rr.range(1, 6.8) : rr.range(1, 3));
  scatter(group, shell, new THREE.MeshPhysicalMaterial({ color: 0xf7e2d0, roughness: 0.35, clearcoat: 0.6, iridescence: 0.4 }), 130, (i, rr) => {
    const z = near(rr);
    return { z, y: height(0, z) + 0.008, s: rr.range(0.018, 0.045), ry: rr() * TAU, rz: rr.range(-0.3, 0.3) };
  }, { seed: 8 });
  const star = new THREE.Shape();
  for (let i = 0; i <= 10; i++) { const a = (i / 10) * TAU, rr = i % 2 ? 0.38 : 1; i ? star.lineTo(Math.cos(a) * rr, Math.sin(a) * rr) : star.moveTo(rr, 0); }
  const sg = new THREE.ExtrudeGeometry(star, { depth: 0.06, bevelThickness: 0.16, bevelSize: 0.12, bevelSegments: 3 }).rotateX(-Math.PI / 2);
  scatter(group, sg, new THREE.MeshStandardMaterial({ color: 0xe2683a, roughness: 0.75 }), 22, (i, rr) => {
    const z = near(rr);
    return { z, y: 0.012, s: rr.range(0.05, 0.085), ry: rr() * TAU };
  }, { seed: 12 });
  scatter(group, rockGeo(7), new THREE.MeshStandardMaterial({ color: 0x8d7f70, roughness: 0.85 }), 46, (i, rr) => {
    const z = -rr.range(1.2, 8.6);
    return { z, y: height(0, z) + 0.02, s: rr.range(0.05, i % 9 === 0 ? 0.36 : 0.13), ry: rr() * TAU };
  }, { seed: 13 });
  const beachgrass = tuftGeo(31, { blades: 16, h: 0.46, w: 0.009, bend: 0.22, root: 0x6d7b34, tip: 0xe0cd82, spread: 0.06 });
  scatter(group, beachgrass, grassMat(), 150, (i, rr) => {
    const c = Math.floor(i / 10);
    const x = -22 + (c * 3.07) % 44 + rr.range(-0.5, 0.5), z = -(2.3 + ((c * 1.9) % 4)) + rr.range(-0.3, 0.3);
    return { x, z, y: height(x, z) - 0.02, s: rr.range(0.6, 1), ry: rr() * TAU };
  }, { sway: 0.28, seed: 14 });
  scatter(group, beachgrass, grassMat(), 36, (i, rr) => ({ z: rr.range(1.15, 3.2), s: rr.range(0.25, 0.42), ry: rr() * TAU }), { sway: 0.3, seed: 15, span: 28 });
  const post = new THREE.CylinderGeometry(0.055, 0.07, 0.62, 10).translate(0, 0.28, 0);
  scatter(group, post, new THREE.MeshStandardMaterial({ color: 0x8c6a48, roughness: 0.85 }), 16, (i) => ({ x: -22 + i * 2.75, z: -1.12 }), { span: 44 });
  const rope = new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(V(0, 0.5, 0), V(1.375, 0.24, 0), V(2.75, 0.5, 0)), 24, 0.016, 6);
  scatter(group, rope, new THREE.MeshStandardMaterial({ color: 0xc9ac79, roughness: 0.9 }), 16, (i) => ({ x: -22 + i * 2.75, z: -1.12 }), { span: 44 });

  const wander = [];
  [[0xfffaf0, 0x23507a, -6, -26], [0xf3f0e6, 0xa8362c, 10, -48], [0xff8a4c, 0xf4efe2, -26, -38], [0xfffaf0, 0x2d7d6c, 22, -82]].forEach(([s, h, x, z], i) => {
    const b = sailboat(s, h);
    group.add(b);
    b.scale.setScalar(1.05);
    wanderer(wander, b, x, z, 90 + Math.abs(z), (o, t) => {
      o.position.y = -0.34 + Math.sin(t * 1.3 + i * 2) * 0.05;
      o.rotation.z = Math.sin(t * 1.1 + i) * 0.045;
      o.rotation.x = Math.sin(t * 0.8 + i * 1.7) * 0.03;
    });
  });

  // lighthouse on a rocky headland
  const head = new THREE.Group();
  const rockMat = new THREE.MeshStandardMaterial({ color: 0x7a6b58, roughness: 0.95 });
  for (let i = 0; i < 9; i++) head.add(mesh(rockGeo(i + 3, 4), rockMat, { pos: [r.range(-5, 5), r.range(-0.5, 0.4), r.range(-2, 2)], scale: [r.range(2, 3.6), r.range(1.4, 2.6), r.range(1.5, 3)], cast: false }));
  for (let i = 0; i < 6; i++) head.add(mesh(rockGeo(i + 20, 3), new THREE.MeshStandardMaterial({ color: 0x4d7b3a, roughness: 0.9 }), { pos: [r.range(-4, 4), r.range(1, 1.5), r.range(-1, 1)], scale: [1.4, 0.8, 1.2], cast: false }));
  const white = new THREE.MeshStandardMaterial({ color: 0xf5f1e8, roughness: 0.6 });
  const redm = new THREE.MeshStandardMaterial({ color: 0xc2392d, roughness: 0.55 });
  for (let i = 0; i < 6; i++) {
    const r0 = 0.72 - i * 0.055;
    head.add(mesh(new THREE.CylinderGeometry(r0 - 0.055, r0, 0.85, 24), i % 2 ? redm : white, { pos: [0, 2 + i * 0.85, 0], cast: false }));
  }
  head.add(mesh(new THREE.CylinderGeometry(0.58, 0.58, 0.1, 24), redm, { pos: [0, 6.72, 0], cast: false }));
  head.add(mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.55, 12), new THREE.MeshStandardMaterial({ color: 0xbfe8ff, emissive: 0xffe39a, emissiveIntensity: 1.4 }), { pos: [0, 7.05, 0], cast: false }));
  head.add(mesh(new THREE.ConeGeometry(0.5, 0.55, 20), redm, { pos: [0, 7.6, 0], cast: false }));
  group.add(mergeStatic(head));
  wanderer(wander, head, -16, -62, 190);
  head.position.y = -0.9;

  const isle = new THREE.Group();
  const green = new THREE.MeshStandardMaterial({ color: 0x3f7350, roughness: 1 });
  for (let i = 0; i < 7; i++) isle.add(mesh(rockGeo(i + 40, 4), green, { pos: [r.range(-14, 14), 0, r.range(-4, 4)], scale: [r.range(7, 12), r.range(3, 6), 5], cast: false }));
  group.add(mergeStatic(isle));
  wanderer(wander, isle, 34, -150, 420);
  isle.position.y = -0.8;

  // gulls
  const gullWhite = new THREE.MeshStandardMaterial({ color: 0xf6f6f2, roughness: 0.7, side: THREE.DoubleSide, emissive: 0x30343a });
  const wingShape = (tip) => {
    const s = new THREE.Shape();
    s.moveTo(0, 0.06); s.quadraticCurveTo(0.26, 0.13, tip, -0.02); s.quadraticCurveTo(0.26, -0.01, 0, -0.08); s.closePath();
    return new THREE.ShapeGeometry(s, 10).rotateX(-Math.PI / 2);
  };
  const wg = wingShape(0.55);
  const gulls = Array.from({ length: 7 }, (_, i) => {
    const b = new THREE.Group();
    b.add(mesh(new THREE.CapsuleGeometry(0.055, 0.2, 6, 10).rotateX(Math.PI / 2), gullWhite, { cast: false }));
    const l = new THREE.Mesh(wg, gullWhite), rr = new THREE.Mesh(wg, gullWhite);
    rr.scale.x = -1;
    b.add(l, rr);
    b.add(mesh(new THREE.ConeGeometry(0.018, 0.09, 6).rotateX(Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0xf0a020 }), { pos: [0, 0, 0.19], cast: false }));
    group.add(b);
    return { b, l, rr, p: i * 2.3 };
  });

  function update(dt, t, dist) {
    scrollTerrain(ground, dist);
    walk.scroll(dist);
    moveWanderers(wander, dist, t);
    gulls.forEach((q, i) => {
      const x = ((q.p * 7 + t * (0.5 + (i % 3) * 0.2)) % 44) - 30;
      q.b.position.set(x, 3.3 + Math.sin(t * 0.5 + q.p) * 0.7 + (i % 4) * 0.45, -15 - (i % 4) * 6);
      const glide = smooth(-0.2, 0.4, Math.sin(t * 0.7 + q.p));
      const a = Math.sin(t * 6 + q.p * 3) * 0.55 * glide + 0.12;
      q.l.rotation.z = a; q.rr.rotation.z = -a;
      q.b.rotation.set(0.12, 1.35, Math.sin(t * 0.5 + q.p) * 0.2);
    });
  }

  return {
    id: 'summer', title: 'GOLDEN SUMMER SHORE', group, update,
    look: {
      sun: { color: 0xffe2ab, int: 3.5 }, hemi: { sky: 0xb8e4ff, ground: 0xd9b377, int: 1.0 }, rim: { color: 0xffd28a, int: 2.1 },
      fog: { color: 0xcde6ea, density: 0.0055 }, exposure: 0.8, lamp: 0.05,
      env: { zenith: 0x2a7fd0, horizon: 0xe6f4f2, ground: 0xd9b37a, sun: 0xffe0a0, sunPow: 24 },
      accent: { frame: 0x0aa6b4, trim: 0xfff0cf, sheen: 0xffb457, spark: 0xffe9a0 },
      bloom: 0.62, flare: 1, sunDir,
    },
  };
}
