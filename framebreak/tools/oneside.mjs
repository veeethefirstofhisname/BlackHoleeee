// Marks materials single-sided in shipped models whose garments are closed shells, so linings never show through: node oneside.mjs file.glb material ...
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder }), [f, ...names] = process.argv.slice(2), doc = await io.read(f)
for (const m of doc.getRoot().listMaterials()) if (names.includes(m.getName())) { m.setDoubleSided(false); console.log(f, m.getName(), 'single-sided') }
await io.write(f, doc)
