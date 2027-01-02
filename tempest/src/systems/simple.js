// The stand-in world: simple shapes, simple sea, simple flames. Each part steps aside when its detailed system is present (see src/systems.js).
import { simpleShip, simpleDesk, simpleHand } from '../models/simple.js';
import { E, I } from '../render/renderer.js';
import { m4, quat, v3, rng, TAU } from '../core/math.js';
import { poseShip } from '../models/ship-nodes.js';
import { BOTTLE } from '../world/bottle.js';

export async function plainFamily({ renderer }) { if (!renderer.families.has('plain')) await renderer.addFamily('plain', { file: 'plain.wgsl', cull: 'none' }); }

/** Waves as a sum of twelve, the same on the CPU (for ships) and the GPU (for the picture). */
export const sea = { name: 'sea', async create({ gpu, renderer, world }) {
  const d = gpu.device, n = 512, disp = gpu.texture('sea', n, n, 'rgba16float', 'sw'), info = gpu.texture('sea info', n, n, 'rgba16float', 'sw'), r = rng(4); renderer.setGlobals({ sea: disp, seaInfo: info });
  const st = { access: 'write-only', format: 'rgba16float' }, L1 = d.createBindGroupLayout({ entries: [{ binding: 0, visibility: 4, storageTexture: st }, { binding: 1, visibility: 4, storageTexture: st }, { binding: 2, visibility: 4, buffer: {} }] }), buf = gpu.buffer('waves', 192, 'ud'), g = gpu.bind(L1, [disp, info, buf]);
  const pipe = await gpu.compute('sim/simple-sea.wgsl', { layouts: [renderer.L0, L1] }), draw = await gpu.render('render/simple-water.wgsl', { layouts: [renderer.L0, renderer.Lgeo], targets: ['rgba16float'], depth: { format: 'depth32float', depthWriteEnabled: true, depthCompare: 'greater-equal' } });
  const waves = Array.from({ length: 12 }, (_, i) => { const len = 52 * Math.pow(0.74, i), a = 0.35 + (r() - 0.5) * 1.7, k = TAU / len; return { kx: k * Math.cos(a), kz: k * Math.sin(a), k, amp: len * 0.028 * (i < 3 ? 1 : 0.8), ph: r() * TAU, w: Math.sqrt(9.81 * k) }; });
  const at = (x, z) => { const o = [0, 0, 0, 0, 0, 0]; for (const w of waves) { const A = w.amp * world.sea.storm, t = w.kx * x + w.kz * z - w.w * world.time + w.ph, c = Math.cos(t), s = Math.sin(t); o[0] -= (w.kx / w.k) * s * A; o[1] += c * A; o[2] -= (w.kz / w.k) * s * A; o[3] += A * w.w * s; o[4] += w.kx * A * s; o[5] += w.kz * A * s; } return o; };
  const surf = (x, z) => { let qx = x, qz = z, o; for (let i = 0; i < 3; i++) { o = at(qx, qz); qx = x - o[0]; qz = z - o[2]; } return o; };
  world.sea.height = (x, z) => world.sea.level + surf(x, z)[1]; world.sea.velocity = (x, z) => [0, surf(x, z)[3], 0]; world.sea.normal = (x, z) => { const o = surf(x, z); return v3.norm([o[4], 1, o[5]]); };
  return { compute(enc) { const f = new Float32Array(48); waves.forEach((w, i) => f.set([w.kx, w.kz, w.amp * world.sea.storm, (w.ph - w.w * world.time) % TAU], i * 4)); gpu.write(buf, f); const p = enc.beginComputePass({ label: 'sea' }); p.setPipeline(pipe); p.setBindGroup(0, renderer.g0pre); p.setBindGroup(1, g); p.dispatchWorkgroups(n / 8, n / 8); p.end(); world.sea.impulses.length = 0; },
    forward(pass, layer) { if (layer !== I) return; pass.setPipeline(draw); pass.draw(360 * 360 * 6); } };
} };

export const ships = { name: 'ships', async create(ctx) {
  const { renderer, world, gpu } = ctx; await plainFamily(ctx); let hull = null;
  const list = world.ships.map((s, i) => { const g = simpleShip(s.spec), m = renderer.addMesh({ family: 'plain', layer: I, ship: i, nodes: g.nodes.list.length, vertices: g.vertices, indices: g.indices, tint: [...s.spec.sailColor, 1] }); s.hullTable = s.spec.lines.table(); hull = renderer.upload('hull table', s.hullTable.nx, s.hullTable.ny, s.hullTable.data, 'r16float', i, hull, 2); return m; });
  renderer.setGlobals({ hull });
  return { update() { world.ships.forEach((s, i) => { poseShip(s); const root = m4.mul(m4.rt(world.sea.p, world.sea.q), m4.rt(s.p, s.q)); s.nodes.matrices(root).forEach((m, k) => renderer.setNode(list[i].nodeBase + k, m)); }); } };
} };

export const desk = { name: 'desk', async create(ctx) {
  const { renderer, world, gpu } = ctx; await plainFamily(ctx); const g = simpleDesk(world), m = renderer.addMesh({ family: 'plain', layer: E, nodes: 2 + world.candles.length, ...g });
  return { update() { renderer.setNode(m.nodeBase + 1, m4.rt(world.bottle.p, world.bottle.q)); world.candles.forEach((c, i) => renderer.setNode(m.nodeBase + 2 + i, m4.rt(c.p, quat.id()))); } };
} };

export const flames = { name: 'flames', async create({ gpu, renderer, world }) {
  const pipe = await gpu.render('render/simple-flame.wgsl', { layouts: [renderer.L0, renderer.Lgeo], targets: [{ format: 'rgba16float', blend: { color: { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' }, alpha: { srcFactor: 'one', dstFactor: 'one' } } }], depth: { format: 'depth32float', depthWriteEnabled: false, depthCompare: 'greater-equal' } });
  return { forward(pass, layer) { if (layer === E) { pass.setPipeline(pipe); pass.draw(6, world.candles.length); } } };
} };

/** Hands at the two ends of the bottle, following it when it is held. */
export const hands = { name: 'hands', async create(ctx) {
  const { renderer, world } = ctx; await plainFamily(ctx); const m = [1, -1].map((s) => renderer.addMesh({ family: 'plain', layer: E, nodes: 1, ...simpleHand(s) }));
  return { update() { const b = world.bottle, k = b.held; m.forEach((h, i) => { h.visible = k > 0.01; const s = i ? -1 : 1; // i = 0 right hand at the neck end, i = 1 left hand at the base end
    const grip = [s > 0 ? 63 : -62, -12, 34], q = quat.mul(quat.axis([0, 1, 0], s > 0 ? 1.9 : 1.25), quat.axis([1, 0, 0], s * 0.5)), p = v3.add(b.p, quat.rot(b.q, grip)); renderer.setNode(h.nodeBase, m4.rt(v3.add(p, v3.scale([s * 45, -82, 142], 1 - k)), quat.mul(b.q, quat.mul(q, quat.axis([0, 0, 1], 0.9))))); }); } };
} };
export const all = { sea, ships, desk, flames, hands };
export { TAU, BOTTLE };
