// Runs the game's own cloth, hair and cord solver over every clip and writes the bone rotations it finds,
// so the Actions in the Blender files move the way the game does.
//   node tools/clothbake.mjs <out folder> ronin outlaw hunter tempest      -> <out>/<name>.cloth.json + .cloth.bin
import { registerHooks } from 'node:module'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'
const three = new URL('../vendor/three/three.module.js', import.meta.url).href
registerHooks({ resolve: (s, c, next) => s === 'three' ? { url: three, format: 'module', shortCircuit: true } : next(s, c) })
const THREE = await import('three'), { Chains } = await import('../src/fighter/chains.js'), { ClipPack, Pose, sample } = await import('../src/fighter/clips.js')
await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder })
const [out, ...who] = process.argv.slice(2).filter(a => !a.startsWith('--')), dir = new URL('../assets/fighters/', import.meta.url); mkdirSync(out, { recursive: true })
const SETTLE = 50, LOOPS = 3, SEAM = 12

async function body(name) {                                        // the bare skeleton, wearing just enough of a FighterView for the solver
  const doc = await io.read(new URL(name + '.glb', dir).pathname), model = new THREE.Group(), bones = {}
  const walk = (n, parent) => { const o = new THREE.Object3D(); o.name = n.getName(); o.position.fromArray(n.getTranslation()); o.quaternion.fromArray(n.getRotation()); o.scale.fromArray(n.getScale()); parent.add(o); bones[o.name] = o; n.listChildren().forEach(c => walk(c, o)) }
  doc.getRoot().listScenes()[0].listChildren().forEach(n => walk(n, model)); model.updateMatrixWorld(true)
  const rest = Object.fromEntries(Object.entries(bones).map(([k, b]) => [k, { p: b.position.clone(), q: b.quaternion.clone() }]))
  return { name, model, bones, rest, meta: JSON.parse(readFileSync(new URL(name + '.json', dir))) }
}
for (const name of who) {
  const raw = readFileSync(new URL(name + '.anim.bin', dir)), pack = new ClipPack(JSON.parse(readFileSync(new URL(name + '.anim.json', dir))), raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength))
  const V = await body(name), C = new Chains(V), pose = new Pose(pack), v = new THREE.Vector3(), list = C.chains.flatMap(c => c.list), put = [], clips = []; let offset = 0, worst = 0
  const set = (c, t) => {
    const N = c.frames, turns = c.loop ? Math.floor(t / N) : 0, f = c.loop ? t - turns * N : Math.min(t, N); sample(pack, c, f, pose)
    pack.bones.forEach((b, i) => V.bones[b]?.quaternion.set(pose.q[i * 4], pose.q[i * 4 + 1], pose.q[i * 4 + 2], pose.q[i * 4 + 3])); V.bones.root.position.set(0, 0, 0); V.bones.pelvis.position.fromArray(pose.p)
    pack.slides.forEach((b, i) => { const r = V.rest[b]; V.bones[b].position.copy(r.p).add(v.set(0, pose.s[i], 0).applyQuaternion(r.q)) })
    const r = i => [c.root[i * 2], c.root[i * 2 + 1]], [df, dl] = [0, 1].map(k => r(N)[k] - r(0)[k]), at = r(f); V.model.position.set(at[1] + turns * dl, 0, at[0] + turns * df); V.model.updateMatrixWorld(true)
  }
  for (const c of Object.values(pack.clips)) {
    const N = c.frames, Q = new Float32Array((N + 1) * list.length * 4), probe = []; C.reset(); set(c, 0); for (let i = 0; i < SETTLE; i++) C.step(1 / 60)
    let t0 = 0; if (c.loop) { const n = Math.max(LOOPS, Math.ceil(90 / N)); for (let t = 1; t < n * N; t++) { set(c, t); C.step(1 / 60) } t0 = n * N }
    for (let f = 0; f <= N; f++) { set(c, t0 + f); if (c.loop || f) C.step(1 / 60); else C.solve(); list.forEach((b, i) => b.quaternion.toArray(Q, (f * list.length + i) * 4)); if (f === N >> 1) { V.model.updateMatrixWorld(true); const o = V.model.position; for (const h of C.chains) { const b = h.list.at(-1); b.getWorldPosition(v).sub(o); probe.push([b.name, +v.x.toFixed(5), +(-v.z).toFixed(5), +v.y.toFixed(5)]) } } }
    if (c.loop) {                                                  // close the seam: ease the last frames onto the first
      const a = new THREE.Quaternion(), b = new THREE.Quaternion(), d = new THREE.Quaternion(), e = new THREE.Quaternion(), S = Math.min(SEAM, N >> 1)
      for (let i = 0; i < list.length; i++) { a.fromArray(Q, i * 4); b.fromArray(Q, (N * list.length + i) * 4); if (a.angleTo(b) * 57.3 > 20 && process.argv.includes('--seams')) console.log('  ', name, c.name, N, list[i].name, (a.angleTo(b) * 57.3).toFixed(0)); worst = Math.max(worst, a.angleTo(b)); d.copy(b).invert().multiply(a); for (let f = N - S; f <= N; f++) { const u = (f - N + S) / S, k = (f * list.length + i) * 4; e.identity().slerp(d, u * u * (3 - 2 * u)); b.fromArray(Q, k).multiply(e).toArray(Q, k) } }
    }
    const I = new Int16Array(Q.length); for (let i = 0; i < Q.length; i++) I[i] = Math.round(Q[i] * 32767)
    put.push(Buffer.from(I.buffer)); clips.push({ name: c.name, frames: N, offset, probe: { frame: N >> 1, joints: probe } }); offset += I.byteLength
  }
  writeFileSync(`${out}/${name}.cloth.bin`, Buffer.concat(put)); writeFileSync(`${out}/${name}.cloth.json`, JSON.stringify({ fighter: name, bones: list.map(b => b.name), clips }))
  console.log(name, clips.length, 'clips', list.length, 'bones', (offset / 1e6).toFixed(1) + ' MB', 'largest loop seam', (worst * 57.3).toFixed(1) + ' deg before easing')
}
