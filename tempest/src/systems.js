// Which systems run, in order. A detailed system replaces the stand-in of the same name as soon as its file is listed here.
// In the address: ?only=sea,glass runs just these detailed systems and stand-ins for the rest (use it while building, so that others' half-finished work cannot
// disturb yours); ?simple=hands puts one stand-in back; ?simple=all uses stand-ins only; ?off=hands leaves a system out.
import * as simple from './systems/simple.js';

const LIST = [
  // name, detailed module (or null while only the stand-in exists)
  ['sea', null], ['ships', null], ['desk', null], ['hands', null], ['flames', null],
];
export async function createSystems(ctx) {
  const off = new Set((ctx.params.get('off') ?? '').split(',')), plain = new Set((ctx.params.get('simple') ?? '').split(',')), only = ctx.params.has('only') ? new Set(ctx.params.get('only').split(',')) : null;
  for (const [name, load] of LIST) {
    if (off.has(name)) continue; const mod = load && !plain.has(name) && !plain.has('all') && (!only || only.has(name)) ? await load() : simple.all[name]; if (!mod) continue;
    const s = await (mod.create ?? mod.default.create)(ctx); s.name = name; ctx.renderer.systems.push(s);
  }
}
