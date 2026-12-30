// Finds parts that are inside out: every closed piece should enclose positive volume. They turn black or vanish in a one-sided renderer.
//   node winding.mjs file.glb ... [--fix]      (also flips stray triangles that disagree with their shading normals)
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), files = process.argv.slice(2).filter(a => !a.startsWith('--')), fix = process.argv.includes('--fix'); let worst = 0
for (const f of files) {
  const doc = await io.read(f), joints = doc.getRoot().listSkins()[0]?.listJoints().map(j => j.getName()) || []; let parts = 0, stray = 0
  for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const A = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), J = p.getAttribute('JOINTS_0'), I = p.getIndices(); if (!N || !I) continue
    const idx = I.getArray().slice(), nv = A.getCount(), P = new Float64Array(nv * 3), W = new Float64Array(nv * 3), e = []; for (let i = 0; i < nv; i++) { A.getElement(i, e); P.set(e.slice(0, 3), i * 3); N.getElement(i, e); W.set(e.slice(0, 3), i * 3) }
    // weld by position, then union-find over triangles
    let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], P[i * 3 + k]); hi[k] = Math.max(hi[k], P[i * 3 + k]) } const q = Math.max(...hi.map((h, k) => h - lo[k])) / 60000, key = new Map(), id = new Int32Array(nv); for (let i = 0; i < nv; i++) { const s = `${Math.round(P[i * 3] / q)},${Math.round(P[i * 3 + 1] / q)},${Math.round(P[i * 3 + 2] / q)}`; if (!key.has(s)) key.set(s, key.size); id[i] = key.get(s) }
    const par = Int32Array.from({ length: key.size }, (_, i) => i), find = a => { while (par[a] !== a) { par[a] = par[par[a]]; a = par[a] } return a }; for (let t = 0; t < idx.length; t += 3) { const a = find(id[idx[t]]); par[find(id[idx[t + 1]])] = a; par[find(id[idx[t + 2]])] = a }
    const C = new Map(); for (let t = 0; t < idx.length; t += 3) { const [a, b, c] = [idx[t], idx[t + 1], idx[t + 2]], r = find(id[a]); let o = C.get(r); if (!o) C.set(r, o = { v: 0, area: 0, t: [], ed: new Map() }); const x = [0, 1, 2].map(k => P[a * 3 + k]), y = [0, 1, 2].map(k => P[b * 3 + k]), z = [0, 1, 2].map(k => P[c * 3 + k]); o.v += (x[0] * (y[1] * z[2] - y[2] * z[1]) - x[1] * (y[0] * z[2] - y[2] * z[0]) + x[2] * (y[0] * z[1] - y[1] * z[0])) / 6; o.t.push(t); for (const [u, w] of [[id[a], id[b]], [id[b], id[c]], [id[c], id[a]]]) { if (u === w) continue; const k = u < w ? u * 1e7 + w : w * 1e7 + u; o.ed.set(k, (o.ed.get(k) || 0) + 1) } }
    for (const o of C.values()) { let open = 0; for (const n of o.ed.values()) if (n === 1) open++; if (o.v < 0 && open <= o.ed.size * .02 && o.t.length >= 8) { parts++; if (J) { J.getElement(idx[o.t[0]], e); o.j = joints[e[0]] } console.log(`  ${m.getName()}: inside-out piece of ${o.t.length} triangles at ${o.j ?? '?'}`); if (fix) for (const t of o.t) { const s = idx[t + 1]; idx[t + 1] = idx[t + 2]; idx[t + 2] = s; for (let k = 0; k < 3; k++) (o.vs ||= new Set()).add(idx[t + k]) } if (fix) for (const i of o.vs) for (let k = 0; k < 3; k++) W[i * 3 + k] *= -1 } }
    for (let t = 0; t < idx.length; t += 3) { const g = i => [0, 1, 2].map(k => P[idx[t + i] * 3 + k]), [a, b, c] = [g(0), g(1), g(2)], u = b.map((v, i) => v - a[i]), v = c.map((v, i) => v - a[i]), n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], s = [0, 1, 2].map(k => W[idx[t] * 3 + k] + W[idx[t + 1] * 3 + k] + W[idx[t + 2] * 3 + k]), l = Math.hypot(...n) * Math.hypot(...s); if (l > 0 && (n[0] * s[0] + n[1] * s[1] + n[2] * s[2]) / l < -.25) { stray++; if (fix) { const x = idx[t + 1]; idx[t + 1] = idx[t + 2]; idx[t + 2] = x } } }
    if (fix) { I.setArray(idx); for (let i = 0; i < nv; i++) { N.getElement(i, e); e[0] = W[i * 3]; e[1] = W[i * 3 + 1]; e[2] = W[i * 3 + 2]; N.setElement(i, e) } }
  }
  console.log(f.split('/').pop(), `${parts} inside-out pieces, ${stray} stray triangles`, fix ? 'fixed' : ''); worst += parts; if (fix) await io.write(f, doc)
}
process.exitCode = worst && !fix ? 1 : 0
