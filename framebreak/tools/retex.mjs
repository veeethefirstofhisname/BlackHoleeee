// Swaps re-baked textures into a finished game model by name: node tools/retex.mjs model.glb folder-of-pngs [quality]
import { NodeIO } from '@gltf-transform/core'
import { ALL_EXTENSIONS } from '@gltf-transform/extensions'
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'
import { existsSync, readFileSync, statSync } from 'node:fs'
import sharp from 'sharp'
await MeshoptEncoder.ready
const [file, dir, quality = '88'] = process.argv.slice(2), io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const doc = await io.read(file), was = statSync(file).size; let n = 0
for (const t of doc.getRoot().listTextures()) {
  const name = t.getName(), png = `${dir}/${name}.png`; if (!/_(orm|normal)$/.test(name) || !existsSync(png)) continue
  const img = sharp(readFileSync(png)), meta = await img.metadata(), [w] = t.getSize(); if (meta.width !== w) img.resize(w)
  t.setImage(new Uint8Array(await img.webp({ quality: Math.min(95, +quality + (/_normal$/.test(name) ? 5 : 0)) }).toBuffer())).setMimeType('image/webp'); n++
}
await io.write(file, doc); console.log(file.split('/').pop(), n, 'textures,', (was / 1e6).toFixed(1), '->', (statSync(file).size / 1e6).toFixed(1), 'MB')
