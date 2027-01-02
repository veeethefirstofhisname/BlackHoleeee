// Thin layer over WebGPU: device start-up, shader files with #include, struct layouts read from WGSL, and resource helpers.

const WANT_FEATURES = ['timestamp-query', 'float32-filterable', 'rg11b10ufloat-renderable', 'indirect-first-instance', 'subgroups', 'bgra8unorm-storage', 'shader-f16'];
const WANT_LIMITS = { maxStorageBufferBindingSize: 512 << 20, maxBufferSize: 512 << 20, maxColorAttachmentBytesPerSample: 64, maxTextureDimension2D: 8192, maxStorageBuffersPerShaderStage: 10, maxSampledTexturesPerShaderStage: 16, maxStorageTexturesPerShaderStage: 8, maxComputeWorkgroupStorageSize: 32768, maxComputeInvocationsPerWorkgroup: 256, maxInterStageShaderVariables: 16 };

export class NoWebGPU extends Error {}

export async function initGPU(canvas) {
  if (!navigator.gpu) throw new NoWebGPU('This browser has no WebGPU.');
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
  if (!adapter) throw new NoWebGPU('WebGPU is switched off or this graphics card is not supported.');
  const requiredFeatures = WANT_FEATURES.filter((f) => adapter.features.has(f)), requiredLimits = {};
  for (const [k, v] of Object.entries(WANT_LIMITS)) if (adapter.limits[k] !== undefined) requiredLimits[k] = Math.min(v, adapter.limits[k]);
  const device = await adapter.requestDevice({ requiredFeatures, requiredLimits });
  const gpu = new GPU(device, adapter, canvas);
  device.addEventListener('uncapturederror', (e) => gpu.fail(e.error.message));
  device.lost.then((i) => { if (i.reason !== 'destroyed') gpu.fail('GPU device lost: ' + i.message); });
  return gpu;
}

export class GPU {
  constructor(device, adapter, canvas) {
    this.device = device; this.adapter = adapter; this.canvas = canvas; this.features = device.features; this.limits = device.limits; this.queue = device.queue;
    this.errors = []; this.pending = []; this.sources = new Map(); this.software = /swiftshader|llvmpipe|basic render/i.test(`${adapter.info?.vendor} ${adapter.info?.architecture} ${adapter.info?.description}`);
    this.hdrFormat = device.features.has('rg11b10ufloat-renderable') ? 'rg11b10ufloat' : 'rgba16float';
    if (canvas) { this.context = canvas.getContext('webgpu'); this.format = navigator.gpu.getPreferredCanvasFormat(); this.context.configure({ device, format: this.format, alphaMode: 'opaque' }); }
    const s = (o) => device.createSampler(o);
    this.samplers = {
      aniso: s({ addressModeU: 'repeat', addressModeV: 'repeat', addressModeW: 'repeat', magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear', maxAnisotropy: this.software ? 1 : 8 }),
      linear: s({ magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' }),
      point: s({}), compare: s({ compare: 'greater-equal', magFilter: 'linear', minFilter: 'linear' }),
    };
  }
  fail(msg) { if (this.errors.length < 40) { this.errors.push(msg); console.error('[gpu] ' + msg); } }

  // ---- shaders -------------------------------------------------------------------------------------------------
  /** Text of one .wgsl file below src/shaders (or several, joined), with #include resolved (each file once) and #if FLAG / #else / #endif applied. */
  async source(path, flags = {}) {
    const seen = new Set();
    const load = async (p) => {
      if (seen.has(p)) return ''; seen.add(p);
      if (!this.sources.has(p)) this.sources.set(p, fetch(new URL(`../shaders/${p}`, import.meta.url)).then((r) => { if (!r.ok) throw new Error(`Shader ${p}: HTTP ${r.status}`); return r.text(); }));
      const out = [], stack = [];
      for (const line of (await this.sources.get(p)).split('\n')) {
        const m = line.match(/^\s*#(include|if|else|endif)\b\s*(.*)$/);
        if (!m) { if (stack.every(Boolean)) out.push(line); continue; }
        if (m[1] === 'if') { const neg = m[2].trim().startsWith('!'), k = m[2].trim().replace(/^!/, ''); stack.push(neg ? !flags[k] : !!flags[k]); }
        else if (m[1] === 'else') stack.push(!stack.pop());
        else if (m[1] === 'endif') stack.pop();
        else if (stack.every(Boolean)) out.push(await load(m[2].replace(/["<>]/g, '').trim()));
      }
      return out.join('\n');
    };
    let text = ''; for (const p of [path].flat()) text += (await load(p)) + '\n';
    for (const [k, v] of Object.entries(flags)) if (typeof v !== 'boolean') text = text.replaceAll('${' + k + '}', String(v));
    return text;
  }
  async module(path, flags = {}, extra = '') {
    const code = (await this.source(path, flags)) + '\n' + extra, module = this.device.createShaderModule({ label: String(path), code });
    const check = module.getCompilationInfo().then((info) => {
      for (const m of info.messages) if (m.type === 'error') { const L = code.split('\n'); this.fail(`${path}:${m.lineNum}:${m.linePos} ${m.message}\n${L.slice(Math.max(0, m.lineNum - 3), m.lineNum + 1).map((l, i) => `   ${Math.max(0, m.lineNum - 3) + i + 1}| ${l}`).join('\n')}`); }
    });
    this.pending.push(check); return module;
  }
  /** Compute pipeline from a file. Resolves to the pipeline; also tracked by ready(). */
  compute(path, { entry = 'main', flags, layouts, constants, extra } = {}) {
    const p = this.module(path, flags, extra).then((module) => this.device.createComputePipelineAsync({ label: `${path}:${entry}`, layout: this.layout(layouts), compute: { module, entryPoint: entry, constants } }));
    p.catch((e) => this.fail(`${path}:${entry} ${e.message}`)); this.pending.push(p.catch(() => {})); return p;
  }
  /** Render pipeline from a file. `targets` is a list of formats or GPUColorTargetState. */
  render(path, { vs = 'vs', fs = 'fs', flags, layouts, targets = [], buffers = [], depth, primitive = {}, constants, fsConstants, extra, label } = {}) {
    const p = this.module(path, flags, extra).then((module) => this.device.createRenderPipelineAsync({
      label: label ?? `${path}:${fs}`, layout: this.layout(layouts), vertex: { module, entryPoint: vs, buffers, constants },
      fragment: fs ? { module, entryPoint: fs, constants: fsConstants ?? constants, targets: targets.map((t) => (typeof t === 'string' ? { format: t } : t)) } : undefined,
      primitive: { topology: 'triangle-list', cullMode: 'none', ...primitive }, depthStencil: depth,
    }));
    p.catch((e) => this.fail(`${path}:${fs} ${e.message}`)); this.pending.push(p.catch(() => {})); return p;
  }
  layout(l) { return l ? this.device.createPipelineLayout({ bindGroupLayouts: l }) : 'auto'; }
  /** Wait until everything asked for so far has compiled. */
  async ready() { while (this.pending.length) await Promise.all(this.pending.splice(0)); }

  // ---- resources -----------------------------------------------------------------------------------------------
  texture(label, width, height, format, usage = 'rs', o = {}) {
    const U = GPUTextureUsage, flag = { r: U.RENDER_ATTACHMENT, s: U.TEXTURE_BINDING, w: U.STORAGE_BINDING, c: U.COPY_SRC, d: U.COPY_DST };
    return this.device.createTexture({ label, size: [Math.max(1, width | 0), Math.max(1, height | 0), o.layers ?? o.depth ?? 1], dimension: o.dimension ?? '2d', format, mipLevelCount: o.mips ?? 1, usage: [...usage].reduce((a, c) => a | flag[c], 0) });
  }
  buffer(label, sizeOrData, usage = 'sd') {
    const U = GPUBufferUsage, flag = { s: U.STORAGE, u: U.UNIFORM, v: U.VERTEX, i: U.INDEX, d: U.COPY_DST, c: U.COPY_SRC, n: U.INDIRECT, m: U.MAP_READ }, data = typeof sizeOrData === 'number' ? null : sizeOrData;
    const size = Math.max(16, Math.ceil((data ? data.byteLength : sizeOrData) / 4) * 4), b = this.device.createBuffer({ label, size, usage: [...usage].reduce((a, c) => a | flag[c], 0), mappedAtCreation: !!data });
    if (data) { new Uint8Array(b.getMappedRange()).set(new Uint8Array(data.buffer, data.byteOffset, data.byteLength)); b.unmap(); }
    return b;
  }
  write(buffer, data, offset = 0) { this.queue.writeBuffer(buffer, offset, data.buffer ?? data, data.byteOffset ?? 0, data.byteLength); }
  /** Bind group from a layout and a list of resources: buffer, texture, view or sampler, in binding order (or [binding, resource] pairs). */
  bind(layout, list, label) {
    return this.device.createBindGroup({ label, layout, entries: list.map((r, i) => { let b = i; if (Array.isArray(r)) [b, r] = r; return { binding: b, resource: r instanceof GPUBuffer ? { buffer: r } : r instanceof GPUTexture ? r.createView() : r }; }) });
  }
  /** Read a buffer back to the CPU (waits for the GPU). */
  async read(buffer, size = buffer.size, offset = 0) {
    const s = this.buffer('readback', size, 'dm'), e = this.device.createCommandEncoder(); e.copyBufferToBuffer(buffer, offset, s, 0, size); this.queue.submit([e.finish()]);
    await s.mapAsync(GPUMapMode.READ); const out = s.getMappedRange().slice(0); s.destroy(); return out;
  }
  /** Read an 8-bit RGBA texture back as tightly packed bytes. */
  async readPixels(tex) {
    const w = tex.width, h = tex.height, stride = Math.ceil(w * 4 / 256) * 256, b = this.buffer('pixels', stride * h, 'dm'), e = this.device.createCommandEncoder();
    e.copyTextureToBuffer({ texture: tex }, { buffer: b, bytesPerRow: stride }, [w, h]); this.queue.submit([e.finish()]); await b.mapAsync(GPUMapMode.READ);
    const src = new Uint8Array(b.getMappedRange()), out = new Uint8Array(w * h * 4); for (let y = 0; y < h; y++) out.set(src.subarray(y * stride, y * stride + w * 4), y * w * 4); b.destroy(); return out;
  }
}

// ---- struct layouts --------------------------------------------------------------------------------------------
const SCALAR = { f32: [4, 4], i32: [4, 4], u32: [4, 4], vec2f: [8, 8], vec2u: [8, 8], vec2i: [8, 8], vec3f: [12, 16], vec3u: [12, 16], vec3i: [12, 16], vec4f: [16, 16], vec4u: [16, 16], vec4i: [16, 16], mat4x4f: [64, 16], mat3x4f: [48, 16] };
const INT = /^(u32|vec\du)$/, SINT = /^(i32|vec\di)$/;
/** Reads `struct Name {...}` blocks out of WGSL and returns a function that lays one out, following WGSL's alignment rules. */
export function structs(wgsl) {
  const defs = {}, text = wgsl.replace(/\/\/[^\n]*/g, '').replace(/\/\*[\s\S]*?\*\//g, '');
  for (const m of text.matchAll(/struct\s+(\w+)\s*\{([^}]*)\}/g)) {
    const fields = []; let depth = 0, cur = ''; for (const ch of m[2] + ',') { if (ch === '<') depth++; if (ch === '>') depth--; if (ch === ',' && !depth) { const f = cur.trim().replace(/@\w+(\([^)]*\))?\s*/g, '').match(/^(\w+)\s*:\s*(.+)$/s); if (f) fields.push([f[1], f[2].replace(/\s+/g, '')]); cur = ''; } else cur += ch; }
    defs[m[1]] = fields;
  }
  const consts = {}; for (const m of text.matchAll(/const\s+(\w+)\s*(?::\s*\w+)?\s*=\s*(\d+)u?\s*;/g)) consts[m[1]] = +m[2];
  const memo = {};
  const info = (t) => {
    if (SCALAR[t]) return { size: SCALAR[t][0], align: SCALAR[t][1], type: t };
    const a = t.match(/^array<(.+),(\w+?)u?>$/); if (a) { const e = info(a[1]), n = consts[a[2]] ?? parseInt(a[2]), stride = Math.ceil(e.size / e.align) * e.align; return { size: stride * n, align: e.align, stride, count: n, elem: e }; }
    return layout(t);
  };
  const layout = (name) => {
    if (memo[name]) return memo[name]; if (!defs[name]) throw new Error(`WGSL struct ${name} not found`);
    let off = 0, align = 4; const fields = {};
    for (const [f, t] of defs[name]) { const i = info(t); off = Math.ceil(off / i.align) * i.align; fields[f] = { offset: off, ...i }; off += i.size; align = Math.max(align, i.align); }
    return (memo[name] = { name, fields, align, size: Math.ceil(off / align) * align });
  };
  return layout;
}
/** Writes named fields of a laid-out struct into an ArrayBuffer. */
export class StructView {
  constructor(layout, buffer = new ArrayBuffer(layout.size), offset = 0) { this.layout = layout; this.buffer = buffer; this.offset = offset; this.f = new Float32Array(buffer); this.u = new Uint32Array(buffer); this.i = new Int32Array(buffer); this.bytes = new Uint8Array(buffer); }
  set(name, v) {
    const d = this.layout.fields[name]; if (!d) throw new Error(`No field ${name} in ${this.layout.name}`);
    const t = d.type ?? '', a = INT.test(t) ? this.u : SINT.test(t) ? this.i : this.f, o = (this.offset + d.offset) >> 2;
    if (typeof v === 'number') a[o] = v; else for (let k = 0; k < v.length; k++) a[o + k] = v[k]; return this;
  }
  setAll(o) { for (const k in o) this.set(k, o[k]); return this; }
  /** View of element i of an array-of-struct field. */
  at(name, i) { const d = this.layout.fields[name]; return new StructView(d.elem, this.buffer, this.offset + d.offset + i * d.stride); }
}
