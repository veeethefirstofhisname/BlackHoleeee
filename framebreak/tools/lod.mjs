// Lighter copy of the workshop for fights, where the benches are ten metres away: node lod.mjs in.glb out.glb [ratio]
import { NodeIO, PropertyType } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { dedup, prune, meshopt, simplify, weld } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer'
import { statSync } from 'node:fs'
const [src, dst, ratio = '.26'] = process.argv.slice(2); await MeshoptEncoder.ready; await MeshoptSimplifier.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), doc = await io.read(src)
for (const n of doc.getRoot().listNodes()) if (!/^(room|st_[a-z]+|scaffold)$/.test(n.getName())) n.dispose()
const tris = () => doc.getRoot().listMeshes().reduce((s, m) => s + m.listPrimitives().reduce((q, p) => q + (p.getIndices()?.getCount() || 0) / 3, 0), 0)
await doc.transform(prune({ keepAttributes: true }), weld()); const a = tris(); await doc.transform(simplify({ simplifier: MeshoptSimplifier, ratio: +ratio, error: .0016 }), dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH] }), prune({ keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write(dst, doc)
console.log(dst, (statSync(dst).size / 1048576).toFixed(2) + ' MB', a, '->', tris(), 'triangles')
