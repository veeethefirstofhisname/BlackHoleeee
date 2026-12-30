// GLB post-process: WebP textures, meshopt-compressed quantised geometry. node optimize.mjs in.glb out.glb [texture quality]
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { PropertyType } from '@gltf-transform/core'
import { dedup, prune, textureCompress, meshopt, resample } from '@gltf-transform/functions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
import sharp from 'sharp'

const [src, dst, quality = '88'] = process.argv.slice(2)
await MeshoptEncoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(src)
await doc.transform(
  dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH, PropertyType.TEXTURE, PropertyType.SKIN] }),   // materials keep their names
  prune({ keepAttributes: true, keepLeaves: true }),
  textureCompress({ encoder: sharp, targetFormat: 'webp', quality: Number(quality), slots: /^(?!normalTexture)/ }),
  textureCompress({ encoder: sharp, targetFormat: 'webp', quality: Math.min(95, Number(quality) + 5), slots: /^normalTexture/ }),
  meshopt({ encoder: MeshoptEncoder, level: 'medium' })
)
await io.write(dst, doc)
const { statSync } = await import('node:fs')
let tris = 0
for (const m of doc.getRoot().listMeshes()) for (const p of m.listPrimitives()) tris += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3
console.log(dst, (statSync(dst).size / 1048576).toFixed(2) + ' MB', tris + ' triangles')
