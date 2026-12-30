// One way to load a GLB, wherever its bytes come from.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { bytes } from '../core/files.js'

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)
export const model = async url => loader.parseAsync(await bytes(url), '')
