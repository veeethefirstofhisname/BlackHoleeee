import * as THREE from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'
import { clone } from 'three/addons/utils/SkeletonUtils.js'
import { ClipPack, Pose } from './clips.js'

const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder)

export class FighterAsset {
  static async load(name, base = './assets/fighters/') {
    const a = new FighterAsset()
    a.name = name
    const [gltf, meta, pack] = await Promise.all([loader.loadAsync(base + name + '.glb'), fetch(base + name + '.json').then(r => r.json()), ClipPack.load(base + name)])
    Object.assign(a, { gltf, meta, pack })
    return a
  }
}

/** One on-screen fighter: skinned model + pose application. Simulation of cloth, face and effects layer on top. */
export class FighterView {
  constructor(asset) {
    this.asset = asset; this.pack = asset.pack; this.meta = asset.meta
    this.group = new THREE.Group(); this.group.name = asset.name
    this.model = clone(asset.gltf.scene)
    this.group.add(this.model)
    this.bones = {}; this.meshes = {}
    this.model.traverse(o => {
      if (o.isBone) this.bones[o.name] = o
      if (o.isMesh) { o.frustumCulled = false; o.castShadow = o.receiveShadow = true; this.meshes[o.name] = o }
    })
    this.rest = Object.fromEntries(Object.entries(this.bones).map(([k, b]) => [k, { p: b.position.clone(), q: b.quaternion.clone() }]))
    this.list = this.pack.bones.map(b => this.bones[b])
    this.slides = this.pack.slides.map(b => this.bones[b])
    this.pose = new Pose(this.pack)
    this.morphs = []
    this.model.traverse(o => { if (o.isMesh && o.morphTargetInfluences) this.morphs.push([o, this.pack.face.map(f => o.morphTargetDictionary[f] ?? -1)]) })
  }
  apply(pose = this.pose) {
    const q = pose.q
    for (let i = 0; i < this.list.length; i++) { const b = this.list[i]; if (b) b.quaternion.set(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3]) }
    this.bones.root.position.set(0, 0, 0)
    this.bones.pelvis.position.set(pose.p[0], pose.p[1], pose.p[2])
    for (let i = 0; i < this.slides.length; i++) {
      const b = this.slides[i]; if (!b) continue
      const r = this.rest[b.name]
      b.position.copy(r.p).add(_v.set(0, pose.s[i], 0).applyQuaternion(r.q))
    }
    for (const [m, idx] of this.morphs) for (let i = 0; i < idx.length; i++) if (idx[i] >= 0) m.morphTargetInfluences[idx[i]] = pose.f[i]
  }
}
const _v = new THREE.Vector3()
