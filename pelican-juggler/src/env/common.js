import * as THREE from 'three';
import {
  V, TAU, lerp, clamp, smooth, rng, taper, merge, paint, gridGeo, mesh, canvas, tex, pixels, normalFromHeight, noise3, fbm3, grainCanvas,
} from '../util.js';

/** tan(camera yaw): far layers are centred left of the rider because the camera looks across. */
export const SKEW = 0.325;
export const clock = { uDist: { value: 0 }, uTime: { value: 0 } };

export const wrapX = (x, span, z) => {
  const c = z * SKEW;
  return ((((x - c + span / 2) % span) + span) % span) - span / 2 + c;
};

/**
 * Make an instanced material scroll with the road and wrap around.
 * sway: metres of wind movement at local height 1.
 */
export function wrapMat(mat, span, { sway = 0, flutter = 0 } = {}) {
  const prev = mat.onBeforeCompile;
  mat.onBeforeCompile = (s, renderer) => {
    prev?.call(mat, s, renderer);
    s.uniforms.uDist = clock.uDist; s.uniforms.uTime = clock.uTime;
    s.uniforms.uSpan = { value: span };
    s.vertexShader = `uniform float uDist, uTime, uSpan;
#ifdef USE_INSTANCING
mat4 wrapInst() {
  mat4 m = instanceMatrix;
  float c = m[3].z * ${SKEW.toFixed(3)};
  m[3].x = mod(m[3].x - uDist - c + uSpan * 0.5, uSpan) - uSpan * 0.5 + c;
  return m;
}
#endif
` + s.vertexShader;
    s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      #ifdef USE_INSTANCING
        float ph = instanceMatrix[3].x * 1.7 + instanceMatrix[3].z * 2.3;
        float hh = max(position.y, 0.0);
        transformed.x += (sin(uTime * 1.7 + ph + position.y * 1.3) * 0.7 + sin(uTime * 3.9 + ph * 1.9 + position.x * 6.0) * 0.3) * ${sway.toFixed(4)} * hh * hh;
        transformed.y += sin(uTime * 5.0 + ph + position.x * 17.0 + position.z * 13.0) * ${flutter.toFixed(4)} * step(0.35, hh);
      #endif`);
    s.vertexShader = s.vertexShader.replace('void main() {', `#ifdef USE_INSTANCING
#define instanceMatrix wrapInst()
#endif
void main() {`);
  };
  mat.customProgramCacheKey = () => `wrap${span}_${sway}_${flutter}_${mat.userData.key || ''}`;
  return mat;
}

/** InstancedMesh that scrolls. place(i, r) returns {x, y, z, s, sx, sy, sz, ry, rx, rz, color} */
export function scatter(group, geo, mat, count, place, { span = 44, sway = 0, flutter = 0, seed = 1 } = {}) {
  const r = rng(seed);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), p = V(), s = V();
  const im = new THREE.InstancedMesh(geo, wrapMat(mat, span, { sway, flutter }), count);
  for (let i = 0; i < count; i++) {
    const o = place(i, r);
    e.set(o.rx || 0, o.ry || 0, o.rz || 0, 'YXZ');
    q.setFromEuler(e);
    p.set(o.x ?? r.range(-span / 2, span / 2), o.y || 0, o.z || 0);
    const k = o.s ?? 1;
    s.set(k * (o.sx ?? 1), k * (o.sy ?? 1), k * (o.sz ?? 1));
    im.setMatrixAt(i, m.compose(p, q, s));
    if (o.color) im.setColorAt(i, o.color);
  }
  im.frustumCulled = false;
  im.receiveShadow = false;
  group.add(im);
  return im;
}

/* ================================================================ terrain */
export const PERIOD = 96;
/** Noise that repeats every PERIOD metres along x. */
export function pnoise(x, z, freq = 1, oct = 4) {
  const a = (x / PERIOD) * TAU, k = (PERIOD / TAU) * freq;
  return fbm3(Math.cos(a) * k + 31, Math.sin(a) * k + 17, z * freq + 5, oct);
}

export function terrain({ z0 = -100, z1 = 9, height, color, mat, nx = 300, nz = 84, x0 = -190, x1 = 112 }) {
  const c = new THREE.Color();
  // rows are packed towards the camera
  const zAt = (v) => lerp(z1, z0, Math.pow(v, 1.7));
  const pos = new Float32Array((nx + 1) * (nz + 1) * 3);
  const col = new Float32Array((nx + 1) * (nz + 1) * 3);
  const uv = new Float32Array((nx + 1) * (nz + 1) * 2);
  const idx = [];
  let k = 0;
  for (let j = 0; j <= nz; j++) {
    const z = zAt(j / nz);
    for (let i = 0; i <= nx; i++, k++) {
      const x = lerp(x0, x1, i / nx);
      const y = height(x, z);
      pos.set([x, y, z], k * 3);
      uv.set([x / 4, -z / 4], k * 2);
      color(x, y, z, c);
      col.set([c.r, c.g, c.b], k * 3);
    }
  }
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const a = j * (nx + 1) + i, b = a + nx + 1;
    idx.push(a, a + 1, b, b, a + 1, b + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, mat);
  m.receiveShadow = true;
  m.frustumCulled = false;
  return m;
}
export const scrollTerrain = (m, dist) => { m.position.x = -(dist % PERIOD); };

/** Fine detail texture for ground, tiles every 4 m. */
export function groundMaps(kind) {
  const r = rng(kind.length * 13 + 1);
  const S = 512;
  const [c, g] = canvas(S, S);
  const [h, hg] = canvas(S, S);
  const base = { grass: '#c9c9c9', sand: '#e6e6e6', leaf: '#c4c4c4', snow: '#f2f2f2' }[kind];
  g.fillStyle = base; g.fillRect(0, 0, S, S);
  hg.fillStyle = '#777'; hg.fillRect(0, 0, S, S);
  const wrapDraw = (ctx, x, y, rad, fn) => {
    for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {
      if (x + ox < -rad || x + ox > S + rad || y + oy < -rad || y + oy > S + rad) continue;
      ctx.save(); ctx.translate(x + ox, y + oy); fn(ctx); ctx.restore();
    }
  };
  for (let i = 0; i < 260; i++) {
    const x = r() * S, y = r() * S, rad = r.range(12, 60);
    const l = r() < 0.5 ? '255,255,255' : '80,80,80';
    const a = kind === 'snow' ? 0.09 : 0.16;
    for (const [ctx, al] of [[g, a], [hg, 0.2]]) {
      wrapDraw(ctx, x, y, rad, (k) => {
        const gr = k.createRadialGradient(0, 0, 0, 0, 0, rad);
        gr.addColorStop(0, `rgba(${l},${al})`); gr.addColorStop(1, `rgba(${l},0)`);
        k.fillStyle = gr; k.fillRect(-rad, -rad, rad * 2, rad * 2);
      });
    }
  }
  if (kind === 'grass' || kind === 'leaf') {
    for (let i = 0; i < 9000; i++) {
      const x = r() * S, y = r() * S, a = r() * TAU, len = r.range(4, 13), l = Math.floor(r.range(90, 255));
      wrapDraw(g, x, y, len, (k) => { k.strokeStyle = `rgb(${l},${l},${l})`; k.lineWidth = r.range(1, 2.4); k.beginPath(); k.moveTo(0, 0); k.lineTo(Math.cos(a) * len, Math.sin(a) * len); k.stroke(); });
      wrapDraw(hg, x, y, len, (k) => { k.strokeStyle = `rgba(${l},${l},${l},0.8)`; k.lineWidth = 2; k.beginPath(); k.moveTo(0, 0); k.lineTo(Math.cos(a) * len, Math.sin(a) * len); k.stroke(); });
    }
  } else if (kind === 'sand') {
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x += 2) {
      const w = Math.sin((y / S) * TAU * 17 + Math.sin((x / S) * TAU * 3) * 2.2 + Math.sin((x / S) * TAU * 7 + 1) * 0.6);
      const v = 119 + w * 55;
      hg.fillStyle = `rgba(${v},${v},${v},0.65)`; hg.fillRect(x, y, 2, 1);
    }
    for (let i = 0; i < 16000; i++) {
      const l = r() < 0.55 ? 90 : 255;
      g.fillStyle = `rgba(${l},${l},${l},${r.range(0.2, 0.6)})`; g.fillRect(r() * S, r() * S, r.range(1, 2.5), r.range(1, 2.5));
      hg.fillStyle = `rgb(${l},${l},${l})`; hg.fillRect(r() * S, r() * S, 2, 2);
    }
  } else {
    for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(255,255,255,${r.range(0.4, 1)})`; g.fillRect(r() * S, r() * S, 1.6, 1.6); }
    for (let i = 0; i < 2500; i++) { const l = r() < 0.5 ? 70 : 190; hg.fillStyle = `rgb(${l},${l},${l})`; hg.fillRect(r() * S, r() * S, 2, 2); }
  }
  const map = tex(c, { repeat: true });
  return { map, normalMap: normalFromHeight(h, kind === 'snow' ? 1.6 : 2.6) };
}

/* ================================================================ road */
const ROAD_LEN = 6;
export function road(kind) {
  const W = 1536, H = 384;
  const [c, g] = canvas(W, H);
  const [h, hg] = canvas(W, H);
  const r = rng(kind.length * 7 + 3);
  const fill = (ctx, s) => { ctx.fillStyle = s; ctx.fillRect(0, 0, W, H); };
  const tileX = (x, rad, fn) => { for (const o of [-W, 0, W]) if (x + o > -rad && x + o < W + rad) fn(x + o); };
  const speck = (n, cols, s0, s1, bump = true) => {
    for (let i = 0; i < n; i++) {
      const x = r() * W, y = r() * H, s = r.range(s0, s1), col = r.pick(cols), a = r() * TAU;
      tileX(x, s * 2, (xx) => {
        g.fillStyle = col; g.beginPath(); g.ellipse(xx, y, s, s * r.range(0.55, 0.9), a, 0, TAU); g.fill();
        if (bump) {
          const gr = hg.createRadialGradient(xx, y, 0, xx, y, s);
          gr.addColorStop(0, 'rgba(255,255,255,0.8)'); gr.addColorStop(1, 'rgba(90,90,90,0)');
          hg.fillStyle = gr; hg.beginPath(); hg.arc(xx, y, s, 0, TAU); hg.fill();
        }
      });
    }
  };
  fill(hg, '#666');
  let rough = 0.9, edgeFade = true;
  if (kind === 'spring') {
    fill(g, '#a88a66');
    speck(9000, ['#8f7354', '#bda07c', '#cdb592', '#7d654a', '#9a8a70'], 1.2, 4);
    speck(120, ['#d9d2c2', '#a39a8b'], 5, 10);
    speck(180, ['#f6d5de', '#efc0d0', '#fdeef2'], 3, 7, false);
    for (let i = 0; i < 2600; i++) {
      const x = r() * W, edge = r() < 0.5, y = edge ? r() ** 2 * 62 : H - r() ** 2 * 62;
      g.strokeStyle = r.pick(['#5d8f34', '#79a944', '#48702a']); g.lineWidth = 2;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + r.range(-7, 7), y + r.range(-9, 9)); g.stroke();
    }
  } else if (kind === 'summer') {
    const PW = W / 32;
    for (let i = 0; i < 32; i++) {
      const x = i * PW, tone = r.range(-14, 14);
      g.fillStyle = `rgb(${186 + tone},${150 + tone},${108 + tone})`; g.fillRect(x, 0, PW, H);
      hg.fillStyle = '#999'; hg.fillRect(x + 2, 0, PW - 4, H);
      for (let k = 0; k < 26; k++) {
        const gx = x + r.range(3, PW - 3);
        g.strokeStyle = `rgba(90,62,38,${r.range(0.12, 0.45)})`; g.lineWidth = r.range(0.6, 2);
        g.beginPath(); g.moveTo(gx, 0);
        for (let y = 0; y <= H; y += 48) g.lineTo(gx + Math.sin(y * 0.02 + k) * 2.5, y);
        g.stroke();
      }
      g.fillStyle = 'rgba(40,25,12,0.8)'; g.fillRect(x, 0, 2.6, H);
      for (const y of [34, H - 34]) { g.fillStyle = '#5b5552'; g.beginPath(); g.arc(x + PW / 2, y, 4, 0, TAU); g.fill(); }
      if (r() < 0.35) { const ky = r.range(70, H - 70); g.fillStyle = 'rgba(80,50,28,0.6)'; g.beginPath(); g.ellipse(x + PW / 2, ky, 6, 12, 0, 0, TAU); g.fill(); }
    }
    speck(2600, ['rgba(240,214,160,0.8)', 'rgba(222,190,135,0.7)'], 0.8, 2.4, false);
    rough = 0.72; edgeFade = false;
  } else if (kind === 'autumn') {
    fill(g, '#3b3735');
    speck(16000, ['#4c4744', '#2b2826', '#5d554f', '#353130', '#6b625a'], 0.8, 2.8);
    
    g.fillStyle = 'rgba(214,160,60,0.75)';
    for (let x = 30; x < W; x += 256) g.fillRect(x, H / 2 - 6, 130, 9);
    for (let i = 0; i < 26; i++) { // wet patches
      const x = r() * W, y = r() * H, rad = r.range(30, 110);
      tileX(x, rad, (xx) => { const gr = g.createRadialGradient(xx, y, 0, xx, y, rad); gr.addColorStop(0, 'rgba(10,10,14,0.55)'); gr.addColorStop(1, 'rgba(10,10,14,0)'); g.fillStyle = gr; g.fillRect(xx - rad, y - rad, rad * 2, rad * 2); });
    }
    for (let i = 0; i < 260; i++) {
      const x = r() * W, y = r() < 0.6 ? (r() < 0.5 ? r() * 110 : H - r() * 110) : r() * H, s = r.range(6, 13), a = r() * TAU;
      const col = r.pick(['#c4501d', '#e08a24', '#a52d17', '#d9a62e', '#7d3a17']);
      tileX(x, s * 2, (xx) => {
        g.save(); g.translate(xx, y); g.rotate(a); leafPath(g, s); g.fillStyle = col; g.fill();
        g.strokeStyle = 'rgba(50,20,5,0.5)'; g.lineWidth = 1; g.beginPath(); g.moveTo(-s, 0); g.lineTo(s, 0); g.stroke(); g.restore();
        hg.save(); hg.translate(xx, y); hg.rotate(a); leafPath(hg, s); hg.fillStyle = '#bbb'; hg.fill(); hg.restore();
      });
    }
    rough = 0.74; edgeFade = false;
  } else {
    fill(g, '#cfdbee');
    speck(2400, ['rgba(255,255,255,0.7)', 'rgba(160,182,214,0.5)'], 2, 9);
    for (const y0 of [120, 250]) {
      g.fillStyle = 'rgba(96,120,160,0.4)'; g.fillRect(0, y0 - 16, W, 32);
      hg.fillStyle = '#333'; hg.fillRect(0, y0 - 16, W, 32);
      for (let x = 0; x < W; x += 24) {
        g.fillStyle = 'rgba(238,244,255,0.75)';
        hg.fillStyle = '#aaa';
        for (const ctx of [g, hg]) { ctx.beginPath(); ctx.moveTo(x, y0 - 13); ctx.lineTo(x + 12, y0); ctx.lineTo(x, y0 + 13); ctx.lineTo(x + 6, y0 + 13); ctx.lineTo(x + 18, y0); ctx.lineTo(x + 6, y0 - 13); ctx.closePath(); ctx.fill(); }
      }
    }
    for (let i = 0; i < 2000; i++) { g.fillStyle = 'rgba(255,255,255,0.95)'; g.fillRect(r() * W, r() * H, 2, 2); }
    rough = 0.55;
  }
  let alphaMap = null;
  if (edgeFade) {
    // ragged verge so the path melts into the landscape
    const a = pixels(512, 128, (u, v) => {
      const d = Math.min(v, 1 - v);
      const n = fbm3(Math.cos(u * TAU) * 9, Math.sin(u * TAU) * 9, v * 9, 4);
      const k = clamp((d * 7 + (n - 0.5) * 2.4) * 1.4) * 255;
      return [k, k, k];
    });
    alphaMap = tex(a, { srgb: false, repeat: true });
  }
  const map = tex(c, { repeat: true, aniso: 16 });
  const normalMap = normalFromHeight(h, 2.2);
  normalMap.anisotropy = 16;
  const mat = new THREE.MeshPhysicalMaterial({
    map, normalMap, roughness: rough, metalness: 0,
    clearcoat: kind === 'autumn' ? 0.16 : 0, clearcoatRoughness: 0.3,
    alphaMap, transparent: !!alphaMap, depthWrite: true,
  });
  const len = 130;
  const geo = new THREE.PlaneGeometry(len, 1.75);
  geo.rotateX(-Math.PI / 2);
  for (const t of [map, normalMap, alphaMap]) if (t) t.repeat.set(len / ROAD_LEN, 1);
  const m = new THREE.Mesh(geo, mat);
  m.position.set(-28, 0.006, 0.02);
  m.receiveShadow = true;
  return {
    mesh: m,
    scroll(dist) { const o = (dist / ROAD_LEN) % 1; map.offset.x = o; normalMap.offset.x = o; if (alphaMap) alphaMap.offset.x = o; },
  };
}

export function leafPath(g, s) {
  g.beginPath();
  const pts = [[1.1, 0], [0.45, 0.18], [0.62, 0.68], [0.12, 0.42], [-0.12, 0.95], [-0.32, 0.4], [-0.82, 0.55], [-0.68, 0.14], [-1.05, 0]];
  pts.forEach(([x, y], i) => (i ? g.lineTo(x * s, y * s) : g.moveTo(x * s, y * s)));
  for (let i = pts.length - 2; i > 0; i--) g.lineTo(pts[i][0] * s, -pts[i][1] * s);
  g.closePath();
}

/* ================================================================ sky */
const skyVert = `varying vec3 vDir; void main(){ vDir = (modelMatrix * vec4(position,1.0)).xyz - cameraPosition; gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position,1.0); }`;
const skyFrag = `
uniform vec3 uTop, uMid, uHor, uSunDir, uSunCol, uCloudLit, uCloudDark, uMoonDir;
uniform float uCloud, uCirrus, uStars, uMoon, uAurora, uSunDisk, uTime, uDist;
varying vec3 vDir;
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float s=0.0,a=0.5; for(int i=0;i<6;i++){ s+=a*noise(p); p=p*2.03+vec2(1.7,9.2); a*=0.5; } return s; }
void main(){
  vec3 d = normalize(vDir);
  float h = d.y;
  vec3 col = mix(uHor, uMid, smoothstep(-0.01, 0.09, h));
  col = mix(col, uTop, smoothstep(0.07, 0.34, h));
  float sd = max(dot(d, uSunDir), 0.0);
  col += uSunCol * (pow(sd, 6.0)*0.16 + pow(sd, 60.0)*0.38 + pow(sd, 600.0)*0.6);
  // stars
  if (uStars > 0.0) {
    vec2 sp = vec2(atan(d.x, -d.z), h) * 190.0;
    vec2 id = floor(sp); float r = hash(id);
    vec2 off = vec2(hash(id+3.1), hash(id+7.7)) - 0.5;
    float m = smoothstep(0.34, 0.0, length(fract(sp)-0.5-off*0.5));
    float tw = 0.65 + 0.35*sin(uTime*(1.0+r*4.0) + r*40.0);
    col += uStars * step(0.9, r) * m * tw * (0.35 + 2.4*pow(hash(id+1.3), 6.0)) * mix(vec3(0.75,0.83,1.0), vec3(1.0,0.9,0.75), hash(id+9.0)) * smoothstep(0.0, 0.05, h);
    // milky way
    float band = exp(-pow((h - 0.13 - d.x*0.22)*11.0, 2.0));
    col += uStars * band * fbm(sp*0.06) * vec3(0.04,0.05,0.09) * smoothstep(0.0,0.05,h);
  }
  if (uAurora > 0.0) {
    float az = atan(d.x, -d.z);
    float base = 0.085 + 0.035*sin(az*3.1 + uTime*0.06) + 0.05*noise(vec2(az*2.0 + uTime*0.02, 0.0));
    float up = h - base;
    float ray = 0.45 + 0.55*noise(vec2(az*38.0 + uTime*0.25, uTime*0.12));
    float a = smoothstep(-0.008, 0.008, up) * exp(-max(up,0.0)*17.0) * ray * noise(vec2(az*3.3 - uTime*0.04, 4.0));
    col += uAurora * a * mix(vec3(0.1,0.95,0.55), vec3(0.45,0.25,0.85), smoothstep(0.0,0.11,up));
  }
  // crescent moon
  if (uMoon > 0.0) {
    vec3 right = normalize(cross(uMoonDir, vec3(0,1,0))), up = cross(right, uMoonDir);
    vec2 q = vec2(dot(d,right), dot(d,up)) / 0.022;
    if (dot(d,uMoonDir) > 0.9) {
      float disk = smoothstep(1.0, 0.94, length(q));
      float bite = smoothstep(0.9, 1.0, length(q - vec2(-0.48, 0.24)));
      float maria = 0.72 + 0.4*fbm(q*3.0+5.0);
      col = mix(col, col*1.5, disk*(1.0-bite));       // earthshine
      col += uMoon * disk * bite * maria * vec3(2.3, 2.25, 2.05);
      col += uMoon * vec3(0.3,0.36,0.55) * exp(-length(q)*0.75) * 0.55;
    }
  }
  // clouds: cumulus low on the horizon plus high cirrus, lit from the sun side
  float az = atan(d.x, -d.z);
  vec2 uv = vec2(az*3.2 + uDist*0.0032 + uTime*0.0035, h*13.0);
  if (uCloud > 0.0) {
    vec2 w = vec2(fbm(uv*1.3+3.0), fbm(uv*1.3+11.0));
    float n = fbm(uv + w*0.9);
    float cov = smoothstep(1.0-uCloud, 1.0-uCloud+0.2, n) * smoothstep(0.012, 0.055, h) * (1.0 - smoothstep(0.2, 0.34, h));
    vec2 toSun = vec2(sign(uSunDir.x - d.x)*0.16, 0.22);
    float n2 = fbm(uv + toSun + w*0.9);
    float lit = clamp((n - n2)*4.2 + 0.52, 0.0, 1.0);
    vec3 cc = mix(uCloudDark, uCloudLit, lit) + uSunCol * pow(sd, 8.0) * (1.0-cov) * 0.9;
    col = mix(col, cc, cov*0.96);
  }
  if (uCirrus > 0.0) {
    float c = fbm(vec2(uv.x*0.55 + fbm(uv*0.7)*1.4, uv.y*2.6 + uv.x*0.25));
    col = mix(col, uCloudLit, smoothstep(0.52, 0.86, c) * uCirrus * smoothstep(0.04, 0.12, h));
  }
  if (uSunDisk > 0.0) col += uSunCol * smoothstep(0.99962, 0.99978, dot(d,uSunDir)) * uSunDisk;
  col += (hash(gl_FragCoord.xy)-0.5) * 0.004;
  gl_FragColor = vec4(col, 1.0);
}`;

export function sky(o) {
  const dir = (az, el) => V(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el));
  const uniforms = {
    uTop: { value: new THREE.Color(o.top) }, uMid: { value: new THREE.Color(o.mid) }, uHor: { value: new THREE.Color(o.hor) },
    uSunDir: { value: dir(...(o.sun || [0.6, 0.6])) }, uSunCol: { value: new THREE.Color(o.sunColor || 0x000000) },
    uCloudLit: { value: new THREE.Color(o.cloudLit || 0xffffff) }, uCloudDark: { value: new THREE.Color(o.cloudDark || 0x999999) },
    uMoonDir: { value: dir(...(o.moon || [0, 0.2])) },
    uCloud: { value: o.cloud || 0 }, uCirrus: { value: o.cirrus || 0 }, uStars: { value: o.stars || 0 },
    uMoon: { value: o.moonOn || 0 }, uAurora: { value: o.aurora || 0 }, uSunDisk: { value: o.disk || 0 },
    uTime: clock.uTime, uDist: clock.uDist,
  };
  const m = new THREE.Mesh(
    new THREE.SphereGeometry(400, 48, 32),
    new THREE.ShaderMaterial({ uniforms, vertexShader: skyVert, fragmentShader: skyFrag, side: THREE.BackSide, depthWrite: false, fog: false }),
  );
  m.renderOrder = -10;
  m.frustumCulled = false;
  return m;
}

/* ================================================================ mountains */
export function range({ z, depth = 14, base = -1, amp, freq = 0.045, colorFn, seed = 1, ridged = true, mat }) {
  const height = (x, zz) => {
    const t = (zz - z) / depth; // -0.5..0.5
    const prof = Math.pow(Math.max(0, 1 - Math.abs(t) * 2), 0.8);
    let n = pnoise(x + seed * 13.1, seed * 7, freq, 3);
    if (ridged) n = 1 - Math.abs(pnoise(x + seed * 5.7, zz * 0.25 + seed, freq * 2.2, 4) - 0.5) * 3.2;
    const big = clamp((pnoise(x + seed * 29, seed * 3, freq, 2) - 0.3) * 2.2);
    const fine = (pnoise(x, zz, 0.35, 4) - 0.5) * amp * 0.16;
    return base + (amp * (0.32 + 0.68 * big) * (0.45 + 0.55 * clamp(n)) + fine) * prof;
  };
  return terrain({ z0: z - depth / 2, z1: z + depth / 2, nx: 420, nz: 24, x0: -260, x1: 190, height, color: colorFn, mat: mat || new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }) });
}

/* ================================================================ trees */
function card(w, h, center, normal, spin, color, outward) {
  const g = new THREE.PlaneGeometry(w, h);
  const q = new THREE.Quaternion().setFromUnitVectors(V(0, 0, 1), normal);
  q.multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), spin));
  g.applyQuaternion(q);
  g.translate(center.x, center.y, center.z);
  // shade leaves as if they sat on one soft crown
  const n = g.attributes.normal;
  for (let i = 0; i < n.count; i++) n.setXYZ(i, outward.x, outward.y, outward.z);
  paint(g, color);
  return g;
}
export { card };

/** Recursive broadleaf tree. Returns merged wood and foliage geometry. */
export function tree(seed, { trunk = 1.1, radius = 0.17, levels = 4, colors, cards = 9, size = 0.42, spread = 0.75 }) {
  const r = rng(seed);
  const wood = [], leaves = [], tips = [];
  const grow = (p, dir, len, rad, lv) => {
    const mid = p.clone().addScaledVector(dir, len * 0.5).add(V(r.range(-1, 1), r.range(-0.4, 0.6), r.range(-1, 1)).multiplyScalar(len * 0.09));
    const end = p.clone().addScaledVector(dir, len);
    const curveB = new THREE.CatmullRomCurve3([p, mid, end]);
    const r1 = rad * 0.66;
    wood.push(taper(curveB, (u) => lerp(rad * (lv === levels && u < 0.2 ? 1.5 - u * 2.5 : 1), r1, u), { nu: lv > levels - 2 ? 8 : 4, nr: lv > levels - 2 ? 10 : 5, cap: false }));
    if (lv <= 1) { tips.push(end, mid); }
    if (lv === 0) return;
    const n = lv === levels ? 3 : r() < 0.4 ? 3 : 2;
    const a0 = r() * TAU;
    for (let i = 0; i < n; i++) {
      const a = a0 + (i / n) * TAU + r.range(-0.4, 0.4);
      const d = dir.clone().multiplyScalar(1 - spread * 0.45).add(V(Math.cos(a) * spread, r.range(0.15, 0.65), Math.sin(a) * spread)).normalize();
      grow(i === 0 ? end : p.clone().addScaledVector(dir, len * r.range(0.7, 1)), d, len * r.range(0.66, 0.82), r1 * (n === 3 ? 0.82 : 0.9), lv - 1);
    }
  };
  grow(V(0, 0, 0), V(r.range(-0.1, 0.1), 1, r.range(-0.1, 0.1)).normalize(), trunk, radius, levels);
  const center = tips.reduce((a, t) => a.add(t), V()).divideScalar(tips.length);
  const c = new THREE.Color(), tone = new THREE.Color();
  for (const t of tips) {
    tone.set(r.pick(colors));
    for (let i = 0; i < cards; i++) {
      const p = t.clone().add(V(r.range(-1, 1), r.range(-0.8, 0.8), r.range(-1, 1)).multiplyScalar(size * 0.85));
      const out = p.clone().sub(center).normalize().add(V(0, 0.5, 0.35)).normalize();
      const depth = clamp(p.distanceTo(center) / 1.7);
      c.copy(tone).multiplyScalar(lerp(0.62, 1.12, depth) * r.range(0.9, 1.1));
      const nrm = V(r.range(-0.6, 0.6), r.range(-0.4, 0.6), r.range(0.3, 1)).normalize();
      const s = size * r.range(0.7, 1.25);
      leaves.push(card(s, s, p, nrm, r() * TAU, c, out));
    }
  }
  return { wood: merge(wood), leaves: merge(leaves) };
}

export function barkMaterial(color = 0x4b362b) {
  const h = pixels(128, 256, (u, v) => {
    const n = fbm3(Math.cos(u * TAU) * 7, Math.sin(u * TAU) * 7, v * 6, 4);
    const crack = Math.abs(n - 0.5);
    const k = clamp(crack * 7) * 190 + 50 + (fbm3(u * 40, v * 40, 2, 2) - 0.5) * 70;
    return [k, k, k];
  });
  const map = tex(h, { repeat: true });
  map.repeat.set(2, 2);
  const nm = normalFromHeight(h, 3);
  nm.repeat.set(2, 2);
  return new THREE.MeshStandardMaterial({ color, map, normalMap: nm, roughness: 0.93 });
}

export function foliageTexture(kind) {
  const S = 256;
  const [c, g] = canvas(S, S);
  const r = rng(kind.length * 31);
  const n = kind === 'blossom' ? 46 : 52;
  for (let i = 0; i < n; i++) {
    const a = r() * TAU, d = Math.sqrt(r()) * 96;
    const x = 128 + Math.cos(a) * d, y = 128 + Math.sin(a) * d;
    g.save(); g.translate(x, y); g.rotate(r() * TAU);
    if (kind === 'blossom') {
      if (r() < 0.14) { g.fillStyle = '#7ba24a'; g.beginPath(); g.ellipse(0, 0, 17, 7, 0, 0, TAU); g.fill(); g.restore(); continue; }
      const s = r.range(13, 20);
      for (let p = 0; p < 5; p++) {
        g.rotate(TAU / 5);
        const gr = g.createRadialGradient(0, 0, 0, 0, -s * 0.6, s);
        gr.addColorStop(0, '#d9879f'); gr.addColorStop(0.5, '#f7d3dd'); gr.addColorStop(1, '#ffffff');
        g.fillStyle = gr;
        g.beginPath(); g.moveTo(0, 0);
        g.bezierCurveTo(-s * 0.75, -s * 0.35, -s * 0.6, -s * 1.15, -s * 0.12, -s);
        g.lineTo(0, -s * 0.87); g.lineTo(s * 0.12, -s);
        g.bezierCurveTo(s * 0.6, -s * 1.15, s * 0.75, -s * 0.35, 0, 0);
        g.fill();
      }
      for (let p = 0; p < 7; p++) { g.fillStyle = '#e8b530'; g.beginPath(); g.arc(r.range(-4, 4), r.range(-4, 4), 1.5, 0, TAU); g.fill(); }
    } else {
      const s = r.range(17, 27), l = Math.floor(r.range(170, 255));
      if (kind === 'maple') leafPath(g, s);
      else { g.beginPath(); g.moveTo(-s, 0); g.quadraticCurveTo(0, -s * 0.62, s, 0); g.quadraticCurveTo(0, s * 0.62, -s, 0); }
      const gr = g.createLinearGradient(-s, -s * 0.5, s, s * 0.5);
      gr.addColorStop(0, `rgb(${l * 0.72},${l * 0.72},${l * 0.72})`); gr.addColorStop(1, `rgb(${l},${l},${l})`);
      g.fillStyle = gr; g.fill();
      g.strokeStyle = 'rgba(60,40,20,0.45)'; g.lineWidth = 1.4;
      g.beginPath(); g.moveTo(-s * 1.15, 0); g.lineTo(s * 0.8, 0);
      for (let k = -0.5; k < 0.6; k += 0.35) { g.moveTo(k * s, 0); g.lineTo((k + 0.3) * s, -0.3 * s); g.moveTo(k * s, 0); g.lineTo((k + 0.3) * s, 0.3 * s); }
      g.stroke();
    }
    g.restore();
  }
  return tex(c);
}

export function foliageMaterial(map, extra = {}) {
  return new THREE.MeshStandardMaterial({
    map, vertexColors: true, alphaTest: 0.45, alphaToCoverage: true, side: THREE.DoubleSide, roughness: 0.75, ...extra,
  });
}
/** Keep the authored crown normals on both faces. */
export function softLeaf(mat) {
  mat.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\n normal *= faceDirection; nonPerturbedNormal = normal;');
  };
  mat.userData.key = 'soft';
  return mat;
}

/** Plant a set of tree prototypes. spots: list of {x,z,s,ry,proto} */
export function forest(group, protos, spots, woodMat, leafMatFn, { span, sway = 0.006 }) {
  protos.forEach((p, k) => {
    const mine = spots.filter((s) => s.proto === k);
    if (!mine.length) return;
    scatter(group, p.wood, woodMat(), mine.length, (i) => mine[i], { span, sway: sway * 0.35 });
    scatter(group, p.leaves, leafMatFn(), mine.length, (i) => mine[i], { span, sway, flutter: 0.008 });
  });
}

/* ================================================================ grass */
export function tuftGeo(seed, { blades = 11, h = 0.2, w = 0.014, bend = 0.11, root = 0x2c4a17, tip = 0x9cc04a, spread = 0.08 }) {
  const r = rng(seed);
  const a = new THREE.Color(root), b = new THREE.Color(tip), c = new THREE.Color();
  const pos = [], nor = [], col = [], idx = [];
  let base = 0;
  for (let k = 0; k < blades; k++) {
    const x = r.range(-spread, spread), z = r.range(-spread, spread), ang = r() * TAU, len = h * r.range(0.55, 1.25), bd = bend * r.range(0.2, 1.2);
    const dx = Math.cos(ang), dz = Math.sin(ang), SEG = 3;
    for (let i = 0; i <= SEG; i++) {
      const t = i / SEG, wd = w * (1 - t * 0.92);
      const cx = x + dx * bd * t * t, cy = len * t * (1 - 0.22 * t * t), cz = z + dz * bd * t * t;
      pos.push(cx - dz * wd, cy, cz + dx * wd, cx + dz * wd, cy, cz - dx * wd);
      nor.push(dx * 0.3, 1, dz * 0.3, dx * 0.3, 1, dz * 0.3);
      c.copy(a).lerp(b, Math.pow(t, 0.8));
      col.push(c.r, c.g, c.b, c.r, c.g, c.b);
    }
    for (let i = 0; i < SEG; i++) { const q = base + i * 2; idx.push(q, q + 1, q + 2, q + 1, q + 3, q + 2); }
    base += (SEG + 1) * 2;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  return g;
}
export const grassMat = () => softLeaf(new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.8 }));

export function rockGeo(seed, detail = 3) {
  const g = new THREE.IcosahedronGeometry(1, detail);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const k = 0.62 + fbm3(x * 1.6 + seed, y * 1.6, z * 1.6, 4) * 0.8;
    p.setXYZ(i, x * k, y * k * 0.66, z * k);
  }
  g.computeVertexNormals();
  return g;
}

/** Wooden fence panel 1.6 m long, origin at ground. */
export function fenceGeo(style = 'rail', snow = false) {
  const r = rng(style.length * 9);
  const parts = [];
  const wood = () => new THREE.Color(0x7a5638).multiplyScalar(r.range(0.75, 1.15));
  const box = (w, h, d, x, y, z, rz = 0, color) => {
    const g = new THREE.BoxGeometry(w, h, d, 4, 1, 1);
    const p = g.attributes.position;
    for (let i = 0; i < p.count; i++) p.setY(i, p.getY(i) + (noise3(p.getX(i) * 7, y * 9, z * 3) - 0.5) * h * 0.25);
    g.rotateZ(rz); g.translate(x, y, z);
    parts.push(paint(g, color || wood()));
  };
  if (style === 'picket') {
    for (let x = -0.72; x < 0.8; x += 0.2) {
      box(0.075, 0.5, 0.03, x, 0.27, 0.02, r.range(-0.03, 0.03), new THREE.Color(0xe9e4d8));
      const tip = new THREE.ConeGeometry(0.053, 0.08, 4); tip.rotateY(Math.PI / 4); tip.scale(1, 1, 0.4); tip.translate(x, 0.56, 0.02);
      parts.push(paint(tip, 0xe9e4d8));
    }
    for (const y of [0.16, 0.42]) box(1.62, 0.05, 0.03, 0, y, -0.01, 0, new THREE.Color(0xd8d1c2));
  } else {
    box(0.11, 0.78, 0.11, -0.8, 0.39, 0);
    for (const y of [0.28, 0.52, 0.72]) {
      const tilt = r.range(-0.02, 0.02);
      box(1.64, 0.065, 0.045, 0, y - 0.02, 0.05, tilt);
      if (snow) box(1.6, 0.035, 0.07, 0, y + 0.032, 0.052, tilt, new THREE.Color(0xeef4ff));
    }
    if (snow) { const cap = new THREE.SphereGeometry(0.085, 10, 8); cap.scale(1, 0.55, 1); cap.translate(-0.8, 0.79, 0); parts.push(paint(cap, 0xeef4ff)); }
  }
  return merge(parts);
}
export const vertexMat = (rough = 0.85, extra = {}) => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: rough, ...extra });

/** Non-instanced scenery that must wrap (houses, boats...). */
export function wanderer(list, obj, x0, z, span, extra) {
  list.push({ obj, x0, z, span, extra });
  obj.position.z = z;
  return obj;
}
export function moveWanderers(list, dist, t) {
  for (const w of list) {
    w.obj.position.x = wrapX(w.x0 - dist, w.span, w.z);
    w.extra?.(w.obj, t);
  }
}
