// The same measurements on our own clips: when the strike point peaks against when the move is active, how far the hips drop, how fast it stops.
import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { ClipPack } from '../../src/fighter/clips.js'
import { FIGHTERS } from '../../src/sim/moves/index.js'
const root = fileURLToPath(new URL('../../', import.meta.url)), out = []
for (const id of Object.keys(FIGHTERS)) {
  const b = readFileSync(`${root}assets/fighters/${id}.anim.bin`), p = new ClipPack(JSON.parse(readFileSync(`${root}assets/fighters/${id}.anim.json`)), b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength))
  for (const [m, d] of Object.entries(FIGHTERS[id].moves)) {
    const h = d.hits[d.hits.length - 1]; if (!h || d.air || !['light_1', 'light_2', 'light_3', 'heavy', 'launcher', 'sweep', 'special', 'counter_hit'].includes(m)) continue
    const c = p.get(d.clip), n = c.n; let best = null
    for (const pt of h.pts) { const v = [0], P = f => { const q = p.point(c, pt, f); return [q[0] + c.root[f * 2], q[1], q[2] + c.root[f * 2 + 1]] }; for (let f = 1; f < n; f++) { const a = P(f - 1), b = P(f); v.push(Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) * 60) } const lo = Math.max(1, h.at[0] - 14), hi = Math.min(n - 1, h.at[1] + 6); let k = lo; for (let f = lo; f <= hi; f++) if (v[f] > v[k]) k = f; if (!best || v[k] > best.peak) { let s = 0; for (let f = h.at[1]; f < n && v[f] > .22 * v[k]; f++) s++; best = { pt, peakAt: k, peak: v[k], slow: s } } }
    const hip = f => c.pelvis[f * 3 + 1], before = Math.max(...Array.from({ length: h.at[0] }, (_, f) => hip(f)))
    out.push({ fighter: id, move: m, active: h.at, peak_frame: best.peakAt, peak_speed: +best.peak.toFixed(1), point: best.pt, hip_before: +before.toFixed(2), hip_at_hit: +hip(h.at[0]).toFixed(2), frames_to_settle_after_active: best.slow })
  }
}
writeFileSync(`${root}docs/research/own_clips.json`, JSON.stringify(out, null, 1)); const inside = out.filter(o => o.peak_frame >= o.active[0] - 3 && o.peak_frame <= o.active[1] + 1).length
for (const o of out) console.log(o.fighter.padEnd(8), o.move.padEnd(12), `active ${o.active}`.padEnd(14), `peak f${o.peak_frame} ${o.peak_speed} m/s (${o.point})`.padEnd(30), `hips ${o.hip_before} -> ${o.hip_at_hit}`.padEnd(22), `settles +${o.frames_to_settle_after_active}`); console.log(`${inside}/${out.length} strikes peak inside or within three frames of their active window`)
