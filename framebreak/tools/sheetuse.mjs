// How much of each texture sheet the model really uses, and how much is claimed twice: node sheetuse.mjs file.glb ...   exits 1 if a sheet is nearly empty or pieces overlap
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptDecoder } from 'meshoptimizer'

await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder })
const N = 1024
let bad = 0
for (const file of process.argv.slice(2)) {
  const doc = await io.read(file), sheets = new Map()
  for (const mesh of doc.getRoot().listMeshes()) for (const p of mesh.listPrimitives()) {
    const name = p.getMaterial()?.getName() ?? '', uv = p.getAttribute('TEXCOORD_0')
    if (!uv || !p.getMaterial()?.getBaseColorTexture() || /lash|hair_face|eye/.test(name)) continue            // lashes and stubble share one strip on purpose
    if (!sheets.has(name)) sheets.set(name, new Uint16Array(N * N))
    const c = sheets.get(name), idx = p.getIndices().getArray(), a = [], b = [], d = []
    for (let i = 0; i < idx.length; i += 3) {
      uv.getElement(idx[i], a); uv.getElement(idx[i + 1], b); uv.getElement(idx[i + 2], d)
      const area = (b[0] - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (b[1] - a[1]); if (Math.abs(area) < 1e-12) continue
      const x0 = Math.max(0, Math.ceil(Math.min(a[0], b[0], d[0]) * N - .5)), x1 = Math.min(N - 1, Math.floor(Math.max(a[0], b[0], d[0]) * N - .5)), y0 = Math.max(0, Math.ceil(Math.min(a[1], b[1], d[1]) * N - .5)), y1 = Math.min(N - 1, Math.floor(Math.max(a[1], b[1], d[1]) * N - .5))
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
        const px = (x + .5) / N, py = (y + .5) / N, u = ((px - a[0]) * (d[1] - a[1]) - (d[0] - a[0]) * (py - a[1])) / area, v = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / area
        if (u > 1e-3 && v > 1e-3 && u + v < .999) c[y * N + x]++
      }
    }
  }
  for (const [name, c] of sheets) {
    let used = 0, twice = 0; for (const n of c) { used += n > 0; twice += n > 1 }
    const ok = used / c.length > .3 && twice / used < .01; bad += !ok
    console.log(`${name}: ${(used / c.length * 100).toFixed(0)}% of the sheet used, ${(twice / used * 100).toFixed(2)}% claimed twice${ok ? '' : '   <-- wrong'}`)
  }
}
process.exit(bad ? 1 : 0)
