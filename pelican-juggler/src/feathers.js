import * as THREE from 'three';
import { canvas, tex, rng, V, TAU, basis } from './util.js';

/*
 * Feather textures are drawn once on canvas. They are near-white so that each
 * instance can be tinted; darkness in the texture becomes barbs, margins and
 * root shadow. Alpha cuts the outline, with splits between barb groups.
 */
function drawFeather(kind, seed) {
  const W = 128, H = 256;
  const [c, g] = canvas(W, H);
  const r = rng(seed);
  // v = 0 root (bottom of canvas), v = 1 tip (top)
  const Y = (v) => H - 4 - v * (H - 8);
  const halfW = (v, side) => {
    if (kind === 'contour') return Math.pow(Math.max(0, Math.sin(Math.PI * (0.06 + v * 0.93))), 0.55) * 56;
    if (kind === 'lance') return Math.pow(Math.max(0, Math.sin(Math.PI * (0.05 + v * 0.95))), 0.8) * (1 - v * 0.35) * 56;
    if (kind === 'flight') {
      const t = v < 0.82 ? 1 : Math.sqrt(Math.max(0, 1 - ((v - 0.82) / 0.18) ** 2));
      return t * (side < 0 ? 24 : 52) * (0.35 + 0.65 * Math.min(1, v * 4));
    }
    return Math.sin(Math.PI * (0.1 + v * 0.89)) * 50;
  };
  const cx = W / 2;

  if (kind === 'down') {
    // hair-like strands for head and neck
    for (let i = 0; i < 340; i++) {
      const v0 = r() * 0.55, len = r.range(0.25, 0.55);
      const x0 = cx + r.range(-30, 30) * (1 - v0 * 0.5);
      const x1 = x0 + (x0 - cx) * 0.14 + r.range(-6, 6);
      const l = Math.floor(r.range(165, 255));
      g.strokeStyle = `rgba(${l},${l},${l},1)`;
      g.lineWidth = r.range(1.4, 3.2);
      g.beginPath();
      g.moveTo(x0, Y(v0));
      g.quadraticCurveTo(x0 + r.range(-6, 6), Y(v0 + len * 0.5), x1, Y(Math.min(1, v0 + len)));
      g.stroke();
    }
    return tex(c);
  }

  const path = () => {
    g.beginPath();
    g.moveTo(cx, Y(0));
    for (let i = 0; i <= 40; i++) { const v = i / 40; g.lineTo(cx - halfW(v, -1) - r() * 1.6, Y(v)); }
    for (let i = 40; i >= 0; i--) { const v = i / 40; g.lineTo(cx + halfW(v, 1) + r() * 1.6, Y(v)); }
    g.closePath();
  };
  path();
  const grd = g.createLinearGradient(0, Y(0), 0, Y(1));
  grd.addColorStop(0, 'rgb(105,105,105)');
  grd.addColorStop(0.35, 'rgb(185,185,185)');
  grd.addColorStop(1, 'rgb(222,222,222)');
  g.fillStyle = grd;
  g.fill();
  g.save();
  g.clip();
  // barbs
  for (let side = -1; side <= 1; side += 2) {
    for (let v = 0.02; v < 1; v += 0.0085) {
      const l = Math.floor(r.range(120, 255));
      g.strokeStyle = `rgba(${l},${l},${l},${r.range(0.3, 0.75)})`;
      g.lineWidth = r.range(0.7, 1.7);
      const reach = halfW(Math.min(1, v + 0.1), side) + 8;
      g.beginPath();
      g.moveTo(cx, Y(v));
      g.quadraticCurveTo(cx + side * reach * 0.55, Y(v + 0.045), cx + side * reach, Y(v + (kind === 'flight' ? 0.11 : 0.14)));
      g.stroke();
    }
  }
  // margins
  for (let side = -1; side <= 1; side += 2) {
    g.strokeStyle = kind === 'lance' ? 'rgba(40,40,40,0.55)' : 'rgba(70,70,70,0.4)';
    g.lineWidth = kind === 'lance' ? 16 : 10;
    g.beginPath();
    for (let i = 0; i <= 40; i++) { const v = i / 40; const x = cx + side * halfW(v, side); i ? g.lineTo(x, Y(v)) : g.moveTo(x, Y(v)); }
    g.stroke();
  }
  // shaft
  if (kind === 'lance') {
    g.strokeStyle = 'rgba(255,255,255,0.55)';
    g.lineWidth = 11;
    g.beginPath(); g.moveTo(cx, Y(0.1)); g.lineTo(cx, Y(0.88)); g.stroke();
  }
  g.strokeStyle = kind === 'flight' ? 'rgba(215,215,215,0.9)' : 'rgba(255,255,255,0.95)';
  g.lineWidth = kind === 'flight' ? 3.6 : 2.6;
  g.beginPath(); g.moveTo(cx, Y(0)); g.quadraticCurveTo(cx + 2, Y(0.5), cx, Y(0.93)); g.stroke();
  g.restore();
  // splits between barb groups
  g.globalCompositeOperation = 'destination-out';
  const splits = kind === 'flight' ? 3 : 6;
  for (let i = 0; i < splits; i++) {
    const v = r.range(0.35, 0.92), side = r.sign();
    const e = halfW(v, side);
    g.lineWidth = r.range(1.2, 2.6);
    g.strokeStyle = '#000';
    g.beginPath();
    g.moveTo(cx + side * (e + 6), Y(v + 0.05));
    g.lineTo(cx + side * e * r.range(0.45, 0.75), Y(v - 0.03));
    g.stroke();
  }
  g.globalCompositeOperation = 'source-over';
  return tex(c);
}

/** A curved, cupped card. Root at origin, tip toward +Z, outward normal +Y. Unit length/width. */
export function featherGeo({ curl = 0.08, cup = 0.14, nl = 4, nw = 2 } = {}) {
  const pos = [], uv = [], nor = [], idx = [];
  for (let i = 0; i <= nl; i++) {
    const v = i / nl;
    for (let j = 0; j <= nw; j++) {
      const u = j / nw;
      const x = u - 0.5;
      const y = curl * v * v - cup * (x * x * 4) * 0.5;
      pos.push(x, y, v);
      uv.push(u, v);
      const n = V(x * cup * 2.2, 1, -curl * v * 0.9).normalize();
      nor.push(n.x, n.y, n.z);
    }
  }
  for (let i = 0; i < nl; i++) {
    for (let j = 0; j < nw; j++) {
      const a = i * (nw + 1) + j, b = a + nw + 1;
      idx.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setIndex(idx);
  return g;
}

let TEX = null;
export function featherTextures() {
  if (!TEX) {
    TEX = {
      contour: drawFeather('contour', 11),
      lance: drawFeather('lance', 23),
      flight: drawFeather('flight', 37),
      down: drawFeather('down', 41),
    };
  }
  return TEX;
}

export function featherMaterial(kind, { rough = 0.62, sheen = 0.35 } = {}) {
  const m = new THREE.MeshPhysicalMaterial({
    map: featherTextures()[kind],
    alphaTest: 0.42,
    alphaToCoverage: true,
    side: THREE.DoubleSide,
    roughness: rough,
    metalness: 0,
    sheen,
    sheenRoughness: 0.45,
    sheenColor: new THREE.Color(0x8d8a84),
    specularIntensity: 0.35,
    envMapIntensity: 0.85,
  });
  // Feather cards keep the normal of the surface they lie on even when seen from behind.
  m.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace(
      '#include <normal_fragment_begin>',
      '#include <normal_fragment_begin>\n  normal *= faceDirection;\n  nonPerturbedNormal = normal;',
    );
  };
  m.customProgramCacheKey = () => 'feather';
  return m;
}

/**
 * Collects feathers, then builds instanced meshes (one per texture kind).
 * add(kind, position, dir, normal, length, width, color)
 */
export class FeatherBatch {
  constructor(seed = 5) {
    this.lists = {};
    this.r = rng(seed);
  }

  add(kind, pos, dir, nrm, len, wid, color, extra) {
    const Z = V().copy(dir).normalize();
    const Y = V().copy(nrm).addScaledVector(Z, -nrm.dot(Z)).normalize();
    const X = V().crossVectors(Y, Z).normalize();
    const m = basis(new THREE.Matrix4(), pos, X, Y, Z, wid, len, len);
    (this.lists[kind] ||= []).push({ m, color: color.clone(), extra });
    return this;
  }

  build(parent, { jitter = 0.09, geo = {}, material, cast = false, attr } = {}) {
    const out = [];
    for (const kind of Object.keys(this.lists)) {
      const list = this.lists[kind];
      const g = featherGeo(geo[kind] || (kind === 'flight' ? { curl: 0.06, cup: 0.07, nl: 6 } : {}));
      const mat = material ? material(kind) : featherMaterial(kind);
      const im = new THREE.InstancedMesh(g, mat, list.length);
      const c = new THREE.Color();
      list.forEach((f, i) => {
        im.setMatrixAt(i, f.m);
        const k = 1 + (this.r() - 0.5) * jitter * 2;
        c.copy(f.color).multiplyScalar(k);
        im.setColorAt(i, c);
      });
      if (attr) attr(g, list, mat);
      im.castShadow = cast;
      im.receiveShadow = true;
      im.computeBoundingSphere();
      im.boundingSphere.radius += 0.12;
      parent.add(im);
      out.push(im);
    }
    return out;
  }
}
