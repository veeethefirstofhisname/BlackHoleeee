// Draws one frame. Two layers are drawn separately, everything outside the bottle (E) and everything inside (I), then joined through the glass.
// Systems (sea, ships, smoke, desk, hands, film ...) plug in through hooks; see DESIGN.md, "Systems".
import { structs, StructView } from '../core/gpu.js';
import { VERTEX_LAYOUT, SKIN_LAYOUT } from '../core/mesh.js';
import { m4, v3, clamp } from '../core/math.js';
import { distanceTable, BOTTLE } from '../world/bottle.js';

export const E = 0, I = 1;
const MAX_NODES = 2048, MAX_DRAWS = 512, NODE = 96, DRAW = 32;

export class Renderer {
  constructor(gpu, quality = {}) {
    this.gpu = gpu; this.q = { scale: 1, shadow: 4096, ...quality }; this.systems = []; this.families = new Map(); this.meshes = []; this.time = 0; this.index = 0; this.views = [];
    this.nodesData = new Float32Array(MAX_NODES * NODE / 4); this.nodeCount = 0; this.drawsData = new ArrayBuffer(MAX_DRAWS * DRAW); this.drawCount = 0;
  }

  async init() {
    const { gpu } = this, d = gpu.device, V = GPUShaderStage.VERTEX, Fr = GPUShaderStage.FRAGMENT, C = GPUShaderStage.COMPUTE, all = V | Fr | C;
    this.layoutOf = structs(await gpu.source('common/frame.wgsl')); this.F = new StructView(this.layoutOf('Frame')); this.frameBuf = gpu.buffer('frame', this.F.layout.size, 'ud');
    const tex = (binding, sampleType = 'float', viewDimension = '2d') => ({ binding, visibility: all, texture: { sampleType, viewDimension } }), smp = (binding, type) => ({ binding, visibility: all, sampler: { type } });
    this.L0 = d.createBindGroupLayout({ label: 'frame', entries: [{ binding: 0, visibility: all, buffer: { type: 'uniform' } }, smp(1, 'filtering'), smp(2, 'filtering'), smp(3, 'non-filtering'), smp(4, 'comparison'), tex(5), tex(6), tex(7), tex(8), tex(9, 'depth'), tex(10, 'float', '2d-array'), tex(11, 'float', '2d-array')] });
    this.Lgeo = d.createBindGroupLayout({ label: 'geometry', entries: [0, 1].map((binding) => ({ binding, visibility: V | Fr, buffer: { type: 'read-only-storage' } })) });
    this.nodeBuf = gpu.buffer('nodes', MAX_NODES * NODE, 'sd'); this.drawBuf = gpu.buffer('draws', MAX_DRAWS * DRAW, 'sd'); this.geo = gpu.bind(this.Lgeo, [this.nodeBuf, this.drawBuf]);
    // shared textures; the sea and the hull tables are put in place by their systems through setGlobals
    this.globals = { blue: await this.blueNoise(), bottle: this.bottleTexture(), sea: gpu.texture('no sea', 4, 4, 'rgba16float', 's'), seaInfo: gpu.texture('no sea', 4, 4, 'rgba16float', 's'), hull: gpu.texture('no hull', 4, 4, 'r16float', 's', { layers: 2 }), deck: gpu.texture('dry deck', 4, 4, 'rgba16float', 's', { layers: 2 }) };
    this.noSea = [this.globals.sea, this.globals.seaInfo]; this.shadowTex = gpu.texture('shadows', this.q.shadow, this.q.shadow, 'depth32float', 'rs'); this.noShadow = gpu.texture('no shadow', 4, 4, 'depth32float', 'rs');
    this.setGlobals({});
    this.Lfull = (list) => d.createBindGroupLayout({ entries: list.map((t, binding) => ({ binding, visibility: Fr | C, texture: { sampleType: t } })) });
    this.Llight = this.Lfull(['float', 'float', 'float', 'depth']); this.Ljoin = this.Lfull(['float', 'depth', 'float', 'depth']); this.Lfilm = this.Lfull(['float']);
    const full = { primitive: { topology: 'triangle-list' }, vs: 'vsFull', layouts: [this.L0, this.Llight], targets: ['rgba16float'] };
    [this.pLightE, this.pLightI] = await Promise.all([0, 1].map((LAYER) => gpu.render('render/light.wgsl', { ...full, label: 'light ' + LAYER, fsConstants: { LAYER } })));
    this.pJoin = gpu.render('render/composite.wgsl', { ...full, layouts: [this.L0, this.Ljoin] }); this.pFilm = gpu.render('render/film.wgsl', { ...full, layouts: [this.L0, this.Lfilm], targets: [gpu.format] });
    [this.pJoin, this.pFilm] = await Promise.all([this.pJoin, this.pFilm]);
  }

  setGlobals(g) {
    Object.assign(this.globals, g); const { gpu, globals: G } = this, s = gpu.samplers, mk = (sea, info, sh, label) => gpu.bind(this.L0, [this.frameBuf, s.aniso, s.linear, s.point, s.compare, G.blue, G.bottle, sea, info, sh.createView({ aspect: 'depth-only' }), G.hull.createView({ dimension: '2d-array' }), G.deck.createView({ dimension: '2d-array' })], label);
    this.g0 = mk(G.sea, G.seaInfo, this.shadowTex, 'frame'); this.g0pre = mk(...this.noSea, this.noShadow, 'frame, before sea and shadows'); this.g0sea = mk(G.sea, G.seaInfo, this.noShadow, 'frame, before shadows');
  }
  bottleTexture() {
    const t = distanceTable(), { nx, nr } = BOTTLE, h = new Float32Array(nx * nr * 4); for (let i = 0; i < nx * nr; i++) { h[i * 4] = t[i * 2]; h[i * 4 + 1] = t[i * 2 + 1]; }
    return this.upload('bottle', nx, nr, h);
  }
  /** Float data to an rgba16float (or r16float) texture, converting to half precision. */
  upload(label, w, h, data, format = 'rgba16float', layer = 0, tex = null, layers = 1) {
    const ch = format.startsWith('rgba') ? 4 : 1, out = new Uint16Array(data.length); for (let i = 0; i < data.length; i++) out[i] = half(data[i]);
    tex ??= this.gpu.texture(label, w, h, format, 'sd', { layers }); this.gpu.queue.writeTexture({ texture: tex, origin: [0, 0, layer] }, out, { bytesPerRow: w * ch * 2 }, [w, h]); return tex;
  }
  async blueNoise() {
    const n = 128; let px; try { const r = await fetch(new URL('../../assets/blue128.bin', import.meta.url)); if (!r.ok) throw 0; px = new Uint8Array(await r.arrayBuffer()); } catch { px = new Uint8Array(n * n * 4); let s = 1; for (let i = 0; i < px.length; i++) { s = Math.imul(s, 48271) % 2147483647; px[i] = s & 255; } }
    const t = this.gpu.texture('blue noise', n, n, 'rgba8unorm', 'sd'); this.gpu.queue.writeTexture({ texture: t }, px, { bytesPerRow: n * 4 }, [n, n]); return t;
  }

  // ---- meshes ------------------------------------------------------------------------------------------------
  /**
   * A family is a group of meshes that share one material file (src/shaders/materials/<file>).
   * opts: skin, cutout (file defines cutout()), cull ('back' default, 'none'), layout + group (bind group 2 with the family's own textures), flags.
   */
  async addFamily(name, { file = name + '.wgsl', skin = false, cutout = false, cull = 'back', layout, group, flags = {} } = {}) {
    const { gpu } = this, paths = ['render/gbuffer.wgsl', 'materials/' + file], fl = { ...flags, SKIN: skin, CUTOUT: cutout }, buffers = skin ? [VERTEX_LAYOUT, SKIN_LAYOUT] : [VERTEX_LAYOUT], layouts = [this.L0, this.Lgeo, ...(layout ? [layout] : [])], primitive = { topology: 'triangle-list', cullMode: cull };
    const fam = { name, group, skin }; this.families.set(name, fam);
    [fam.pipe, fam.shadow] = await Promise.all([
      gpu.render(paths, { label: name, flags: fl, buffers, layouts, primitive, fs: cutout ? 'fsCut' : 'fs', targets: ['rgba8unorm', 'rgba16float', 'rgba8unorm', 'rg16float'], depth: { format: 'depth32float', depthWriteEnabled: true, depthCompare: 'greater-equal' } }),
      gpu.render(paths, { label: name + ' shadow', flags: fl, buffers, layouts, primitive: { ...primitive, cullMode: 'none' }, vs: cutout ? 'vsShadowCut' : 'vsShadow', fs: cutout ? 'fsShadowCut' : null, depth: { format: 'depth32float', depthWriteEnabled: true, depthCompare: 'greater-equal', depthBias: -1, depthBiasSlopeScale: -1.5 } }),
    ]); return fam;
  }
  /** Reserve n node matrices; returns the index of the first. */
  allocNodes(n) { const b = this.nodeCount; this.nodeCount += n; if (this.nodeCount > MAX_NODES) throw new Error('too many nodes'); for (let i = b; i < b + n; i++) this.setNode(i, m4.id(), true); return b; }
  /** Model-to-world matrix of one node. Call once per frame for anything that moves; the last value is kept for motion blur. */
  setNode(i, m, reset = false) { const o = i * 24, d = this.nodesData; if (reset) for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) d[o + 12 + r * 4 + c] = m[c * 4 + r]; else d.copyWithin(o + 12, o, o + 12); for (let r = 0; r < 3; r++) for (let c = 0; c < 4; c++) d[o + r * 4 + c] = m[c * 4 + r]; }
  /**
   * Add a mesh. o: family, layer (E or I), vertices, indices, skin (bytes), nodes (how many, or nodeBase to share), ship (-1, 0, 1), tint, shadow (default true),
   * lods [{first, count, dist}] sorted near to far, bounds {c, r} in node 0's space.
   */
  addMesh(o) {
    const { gpu } = this, id = this.drawCount++; if (id >= MAX_DRAWS) throw new Error('too many meshes');
    const m = { id, family: o.family, layer: o.layer ?? E, nodeBase: o.nodeBase ?? this.allocNodes(o.nodes ?? 1), ship: o.ship ?? -1, tint: o.tint ?? [1, 1, 1, 1], flags: o.flags ?? 0, seed: o.seed ?? 0, visible: true, shadow: o.shadow ?? true, lods: o.lods ?? [{ first: 0, count: o.indices.length, dist: Infinity }], bounds: o.bounds, dirty: true };
    m.vb = gpu.buffer(o.family + ' vertices', o.vertices, 'vd'); m.ib = gpu.buffer(o.family + ' indices', o.indices, 'id'); if (o.skin) m.sb = gpu.buffer(o.family + ' skin', o.skin, 'vd'); this.meshes.push(m); return m;
  }
  _writeDraws() {
    const f = new Float32Array(this.drawsData), u = new Uint32Array(this.drawsData), i = new Int32Array(this.drawsData); let any = false;
    for (const m of this.meshes) if (m.dirty) { const o = m.id * 8; u[o] = m.nodeBase; u[o + 1] = m.flags; i[o + 2] = m.ship; f[o + 3] = m.seed; f.set(m.tint, o + 4); m.dirty = false; any = true; }
    if (any) this.gpu.write(this.drawBuf, new Uint8Array(this.drawsData, 0, this.drawCount * DRAW));
  }
  _lod(m) { if (m.lods.length === 1) return m.lods[0]; const o = m.nodeBase * 24, d = this.nodesData, c = m.bounds?.c ?? [0, 0, 0], p = [0, 1, 2].map((r) => d[o + r * 4] * c[0] + d[o + r * 4 + 1] * c[1] + d[o + r * 4 + 2] * c[2] + d[o + r * 4 + 3]), dist = v3.dist(p, this.cam.p); return m.lods.find((l) => dist <= l.dist) ?? m.lods[m.lods.length - 1]; }
  _draw(pass, kind, layer, view = 0) {
    for (const [name, fam] of this.families) {
      let set = false; for (const m of this.meshes) {
        if (m.family !== name || !m.visible || (layer !== null && m.layer !== layer) || (kind === 'shadow' && !m.shadow)) continue;
        if (!set) { pass.setPipeline(kind === 'shadow' ? fam.shadow : fam.pipe); if (fam.group) pass.setBindGroup(2, fam.group); set = true; }
        const l = kind === 'shadow' ? m.lods[m.shadowLod ?? 0] ?? m.lods[0] : this._lod(m); pass.setVertexBuffer(0, m.vb); if (m.sb) pass.setVertexBuffer(1, m.sb); pass.setIndexBuffer(m.ib, 'uint32'); pass.drawIndexed(l.count, 1, l.first, 0, m.id | (view << 16));
      }
    }
  }

  // ---- targets -----------------------------------------------------------------------------------------------
  resize(w, h) {
    const { gpu } = this, rw = Math.max(16, Math.round(w * this.q.scale)), rh = Math.max(16, Math.round(h * this.q.scale)); if (this.w === w && this.h === h && this.rw === rw) return; this.w = w; this.h = h; this.rw = rw; this.rh = rh;
    for (const t of this.targets ?? []) t.destroy(); this.targets = []; const T = (label, f, u = 'rs') => { const t = gpu.texture(label, rw, rh, f, u); this.targets.push(t); return t; };
    this.layers = ['outside', 'inside'].map((n) => ({ a: T(n + ' albedo', 'rgba8unorm'), b: T(n + ' normal', 'rgba16float'), c: T(n + ' params', 'rgba8unorm'), m: T(n + ' motion', 'rg16float'), depth: T(n + ' depth', 'depth32float', 'rsc'), lit: T(n + ' lit', 'rgba16float', 'rswc') }));
    this.hdr = T('hdr', 'rgba16float', 'rswc');
    for (const L of this.layers) L.group = gpu.bind(this.Llight, [L.a, L.b, L.c, L.depth]);
    this.joinGroup = gpu.bind(this.Ljoin, [this.layers[E].lit, this.layers[E].depth, this.layers[I].lit, this.layers[I].depth]); this.filmGroup = gpu.bind(this.Lfilm, [this.hdr]);
    for (const s of this.systems) s.resize?.(this);
  }

  // ---- one frame ---------------------------------------------------------------------------------------------
  /** cam: {p, m (camera-to-world matrix), fovY, near, exposure}. lights, flames, shadows, and the rest come from world. */
  frame(world, cam, dt, target = null) {
    const { gpu } = this, d = gpu.device; this.cam = cam; this.time += dt; this.index++; for (const s of this.systems) s.update?.(world, dt, this);
    this._frameUniforms(world, cam, dt); this._writeDraws(); gpu.write(this.nodeBuf, new Uint8Array(this.nodesData.buffer, 0, this.nodeCount * NODE));
    const enc = d.createCommandEncoder(); for (const s of this.systems) s.compute?.(enc, world, this);
    // shadows
    this.views.forEach((v, i) => {
      const S = this.q.shadow, pass = enc.beginRenderPass({ label: 'shadow ' + i, colorAttachments: [], depthStencilAttachment: { view: this.shadowTex.createView(), depthLoadOp: i ? 'load' : 'clear', depthClearValue: 0, depthStoreOp: 'store' } });
      pass.setViewport(v.rect[0] * S, v.rect[1] * S, v.rect[2] * S, v.rect[3] * S, 0, 1); pass.setScissorRect(v.rect[0] * S, v.rect[1] * S, v.rect[2] * S, v.rect[3] * S); pass.setBindGroup(0, this.g0sea); pass.setBindGroup(1, this.geo);
      this._draw(pass, 'shadow', v.layer === E ? E : null, i); for (const s of this.systems) s.shadow?.(pass, v, i, this); pass.end();
    });
    // geometry and light, outside then inside
    for (const k of [E, I]) {
      const L = this.layers[k], load = { loadOp: 'clear', storeOp: 'store' }; let pass = enc.beginRenderPass({ label: 'geometry ' + k, colorAttachments: [L.a, L.b, L.c, L.m].map((t) => ({ view: t.createView(), ...load })), depthStencilAttachment: { view: L.depth.createView(), depthLoadOp: 'clear', depthClearValue: 0, depthStoreOp: 'store' } });
      pass.setBindGroup(0, this.g0); pass.setBindGroup(1, this.geo); this._draw(pass, 'gbuffer', k); for (const s of this.systems) s.gbuffer?.(pass, k, this); pass.end(); for (const s of this.systems) s.pass?.(enc, 'geometry', k, this);
      pass = enc.beginRenderPass({ label: 'light ' + k, colorAttachments: [{ view: L.lit.createView(), ...load }] }); pass.setPipeline(k ? this.pLightI : this.pLightE); pass.setBindGroup(0, this.g0); pass.setBindGroup(1, L.group); pass.draw(3); pass.end();
      for (const s of this.systems) s.pass?.(enc, 'lit', k, this);
      if (this.systems.some((s) => s.forward)) { pass = enc.beginRenderPass({ label: 'forward ' + k, colorAttachments: [{ view: L.lit.createView(), loadOp: 'load', storeOp: 'store' }], depthStencilAttachment: { view: L.depth.createView(), depthLoadOp: 'load', depthStoreOp: 'store' } }); pass.setBindGroup(0, this.g0); pass.setBindGroup(1, this.geo); for (const s of this.systems) s.forward?.(pass, k, this); pass.end(); }
      for (const s of this.systems) s.pass?.(enc, 'forward', k, this);
    }
    // through the glass, then the film
    const glass = this.systems.find((s) => s.join); if (glass) glass.join(enc, this); else this.fullscreen(enc, this.pJoin, this.joinGroup, this.hdr.createView(), 'join');
    for (const s of this.systems) s.pass?.(enc, 'joined', null, this);
    const out = target ?? gpu.context.getCurrentTexture(), film = this.systems.find((s) => s.film); if (film) film.film(enc, out, this); else this.fullscreen(enc, this.pFilm, this.filmGroup, out.createView(), 'film');
    gpu.queue.submit([enc.finish()]); for (const s of this.systems) s.after?.(world, this); this.prev = { clean: this.cur.clean, p: cam.p.slice(), bottle: this.cur.bottle, sea: this.cur.sea, ships: this.cur.ships, jitter: this.cur.jitter };
  }
  /** Move simulations that live on the GPU on by dt without drawing (used by the test tools). */
  tick(world, cam, dt) {
    this.cam = cam; this.time += dt; this.index++; for (const s of this.systems) s.update?.(world, dt, this); this._frameUniforms(world, cam, dt); this._writeDraws(); this.gpu.write(this.nodeBuf, new Uint8Array(this.nodesData.buffer, 0, this.nodeCount * NODE));
    const enc = this.gpu.device.createCommandEncoder(); for (const s of this.systems) s.compute?.(enc, world, this); this.gpu.queue.submit([enc.finish()]); for (const s of this.systems) s.after?.(world, this); this.prev = { clean: this.cur.clean, p: cam.p.slice(), bottle: this.cur.bottle, sea: this.cur.sea, ships: this.cur.ships, jitter: this.cur.jitter };
  }
  fullscreen(enc, pipe, group, view, label, load = 'clear') { const p = enc.beginRenderPass({ label, colorAttachments: [{ view, loadOp: load, storeOp: 'store' }] }); p.setPipeline(pipe); p.setBindGroup(0, this.g0); p.setBindGroup(1, group); p.draw(3); p.end(); }

  _frameUniforms(w, cam, dt) {
    const F = this.F, as = this.rw / this.rh, near = cam.near ?? 0.05, jit = this.jitter ? this.jitter(this.index, this.rw, this.rh) : [0, 0], view = m4.invRigid(cam.m), clean = m4.mul(m4.perspInfRev(cam.fovY, as, near), view), vp = m4.mul(m4.perspInfRev(cam.fovY, as, near, jit[0], jit[1]), view);
    const B = m4.rt(w.bottle.p, w.bottle.q), S = m4.rt(w.sea.p, w.sea.q), ships = w.ships.map((s) => m4.mul(S, m4.rt(s.p, s.q))), P = this.prev ?? { clean, p: cam.p, bottle: B, sea: S, ships, jitter: jit }; this.cur = { clean, bottle: B, sea: S, ships, jitter: jit };
    F.setAll({
      viewProj: vp, viewProjClean: clean, prevViewProjClean: P.clean, invViewProj: m4.inv(vp), view, invView: cam.m, camPos: cam.p, time: w.time, prevCamPos: P.p, dt, res: [this.rw, this.rh, 1 / this.rw, 1 / this.rh], outRes: [this.w, this.h, 1 / this.w, 1 / this.h],
      jitter: [...jit, ...P.jitter], near, tanY: Math.tan(cam.fovY / 2), aspect: as, index: this.index, bottle: B, invBottle: m4.invRigid(B), prevBottle: P.bottle, sea: S, invSea: m4.invRigid(S), prevSea: P.sea, seaLevel: w.sea.level, storm: w.sea.storm, seaSize: w.sea.size, camIn: w.camInside ? 1 : 0,
      wind: [Math.cos(w.sea.wind.angle), Math.sin(w.sea.wind.angle), w.sea.wind.speed, w.sea.wind.gust], exposure: cam.exposure, ambientE: [...w.ambientE, 0], ambientI: [...w.ambientI, 0], lightning: [...(w.lightning?.p ?? [0, 40, 0]), w.lightning?.power ?? 0], flags: 0,
    });
    w.ships.forEach((s, i) => { const v = F.at('ships', i), t = s.hullTable; v.setAll({ toWorld: ships[i], fromWorld: m4.invRigid(ships[i]), prevToWorld: P.ships[i], hull: t ? [t.x0, t.w, t.y0, t.h] : [-20, 40, -4, 9], deck: s.deckTable ?? [-17, 34, -4.5, 9], state: [s.wet ?? 1, s.fire ?? 0, s.flooded ?? 0, i] }); });
    // lights: candles first (they also have a visible flame), then whatever burns on the ships
    const lights = w.lights(), flames = w.flames(); this.views = []; F.set('lightCount', Math.min(lights.length, 20)); F.set('flameCount', Math.min(flames.length, 6));
    flames.slice(0, 6).forEach((f, i) => F.at('flames', i).setAll(f)); const slots = atlas();
    lights.slice(0, 20).forEach((l, i) => {
      const sh = { shadowE: -1, shadowI: -1 }; for (const [layer, key, want] of [[I, 'shadowI', l.castI], [E, 'shadowE', l.castE]]) if (want && this.views.length < 10) { const v = this._shadowView(l, layer, w, slots); if (v) { sh[key] = this.views.length; this.views.push(v); } }
      F.at('lights', i).setAll({ pos: l.pos, kind: l.kind, color: l.color, radius: l.radius ?? 1, axis: l.axis ?? [0, 1, 0], halfLen: l.halfLen ?? 0, range: l.range ?? 1e5, inside: l.inside ? 1 : 0, ...sh });
    });
    this.views.forEach((v, i) => F.at('shadows', i).setAll({ mat: v.mat, rect: v.rect, pos: v.pos, lightSize: v.size, texel: v.texel, near: v.near, far: v.far, kind: v.layer }));
    gpu_write(this.gpu, this.frameBuf, F.buffer);
  }
  /** Perspective view from a light towards what it must shadow: the bottle (inside), or the desk around it (outside). */
  _shadowView(l, layer, w, slots) {
    const c = layer === I ? w.bottle.p : [0, 22, 0], R = layer === I ? 90 : l.reach ?? 200, dist = v3.dist(l.pos, c); if (dist < R * 0.5) return null; const s = slots(layer === I && l.key ? 2 : 1); if (!s) return null;
    const half = Math.asin(clamp(R / dist, 0, 0.94)), near = Math.max(4, dist - R * 1.35), far = dist + R * 1.3, fov = 2 * half, V = m4.lookAt(l.pos, c, Math.abs(l.pos[1] - c[1]) > dist * 0.95 ? [1, 0, 0] : [0, 1, 0]), px = s[2] * this.q.shadow;
    return { layer, light: l, mat: m4.mul(m4.perspRev(fov, 1, near, far), V), rect: s, pos: l.pos, size: (l.shadowSize ?? 2 * (l.radius ?? 1) + (l.halfLen ?? 0)), texel: 2 * Math.tan(half) / px, near, far };
  }
}
const gpu_write = (gpu, buf, ab) => gpu.queue.writeBuffer(buf, 0, ab);
/** Hands out square tiles of the shadow atlas: big = half its width, small = a quarter. */
function atlas() { let small = 0, big = 0; return (n) => { if (n === 2 && big < 2) return [0.5 * big++, 0, 0.5, 0.5]; if (small < 8) { const i = small++; return [(i % 4) * 0.25, 0.5 + Math.floor(i / 4) * 0.25, 0.25, 0.25]; } return null; }; }
const fb = new Float32Array(1), ib = new Int32Array(fb.buffer);
/** float32 to float16 bits. */
export function half(v) { fb[0] = v; const x = ib[0], s = (x >> 16) & 0x8000, m = (x >> 12) & 0x07ff, e = (x >> 23) & 0xff; if (e < 103) return s; if (e > 142) return s | 0x7bff; if (e < 113) return s | (((m | 0x0800) >> (114 - e)) + (((m | 0x0800) >> (113 - e)) & 1)); return (s | ((e - 112) << 10) | (m >> 1)) + (m & 1); }
