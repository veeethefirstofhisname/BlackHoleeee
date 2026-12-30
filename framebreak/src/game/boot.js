// Everything the game needs in memory before a frame can be drawn: renderer, workshop, effects, cameras, fighters.
import * as THREE from 'three'
import { lean } from '../render/lean.js'
import { Pipeline } from '../render/pipeline.js'
import { loadDetail, shared } from '../render/materials.js'
import { Arena } from '../render/arena.js'
import { VFX } from '../render/vfx.js'
import { FighterAsset } from '../fighter/view.js'
import { Director } from './camera.js'
import { DragonAsset } from '../render/dragon.js'

const texture = async (url, srgb) => { const t = await new THREE.TextureLoader().loadAsync(url); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 4; return t }

/** Bare stage for shader and effect tests without the workshop. */
class StubArena {
  constructor(pipe, scene) {
    this.group = new THREE.Group(); this.boards = { stamp() { }, clear() { }, flush() { } }; this.glows = {}; this.mood = {}
    const room = new THREE.Scene(); room.background = new THREE.Color(.10, .085, .075); for (const [x, y, z, c, s, r] of [[-4, 4, 4, '#ffd9ae', 16, 1.1], [5, 3.5, 3, '#ffe4c4', 7, 1.2], [3, 3, -6, '#9fc4ff', 12, 1.2], [-4, 3, -6, '#a9c9ff', 9, 1.2], [0, -5, 0, '#5a4636', .7, 4]]) { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 16, 12), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(s), toneMapped: false })); m.position.set(x, y, z); room.add(m) }
    this.env = new THREE.PMREMGenerator(pipe.renderer).fromScene(room, .02).texture
    const spot = (c, i, x, y, z, sh) => { const l = new THREE.SpotLight(c, i, 24, .6, .6, 2); l.position.set(x, y, z); l.target.position.set(0, .6, 0); if (sh) { l.castShadow = true; l.shadow.mapSize.setScalar(2048); l.shadow.bias = -.0002; l.shadow.normalBias = .012; l.shadow.camera.near = 2 } this.group.add(l, l.target) }
    spot('#ffd2a0', 420, -4.6, 5.4, 6.6, true); spot('#ffdfc0', 150, 4.6, 5.4, 6.6); spot('#8fb8ff', 300, 4.6, 5.2, -7.6); spot('#9cc2ff', 250, -4.6, 5.2, -7.6)
    const f = new THREE.Mesh(new THREE.CircleGeometry(5.85, 64), new THREE.MeshStandardMaterial({ color: '#6b5443', roughness: .62 })); f.rotation.x = -Math.PI / 2; f.receiveShadow = true; this.group.add(f)
  }
  flash() { } jolt() { } setMood() { } update() { } hitBag() { } quality() { }
}

export async function boot({ canvas, base = '.', quality = 'high', stub = false, fighters = ['outlaw', 'ronin', 'hunter', 'tempest'], size, progress = () => { } }) {
  const pipe = new Pipeline(canvas, quality), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(30, 16 / 9, .08, 70); scene.background = new THREE.Color('#0b0a0b')
  if (size) pipe.size(size[0], size[1], 1, true)
  let done = 0; const total = 6 + fighters.length * 3 + (stub ? 0 : 22), tick = (n = 1) => progress(Math.min(1, (done += n) / total)), step = (p, n) => p.then(v => { tick(n); return v })
  const [atlas, ribbon] = await Promise.all([step(texture(base + '/assets/textures/fx.webp')), step(texture(base + '/assets/textures/ribbon.webp')), step(loadDetail(base + '/assets/textures/detail.webp'), 2)])
  const arena = stub ? new StubArena(pipe, scene) : await Arena.load(pipe, atlas, base + '/assets/arena/', tick)
  scene.add(arena.group); scene.environment = arena.env; scene.environmentIntensity = stub ? 1 : 1.9
  const vfx = new VFX(scene, atlas, ribbon, pipe.q.particles); vfx.arena = arena
  const assets = {}; await Promise.all(fighters.map(async n => { assets[n] = await step(FighterAsset.load(n, base + '/assets/fighters/'), 3) }))
  const cast = Object.values(assets).map(a => a.gltf.scene), light = Object.values(arena.sheets || {}), tiles = Object.values(arena.tiles || {}).flat()
  if (quality === 'low') { await lean(cast, 1024, 512); await lean(light, 1024); await lean(tiles, 512) } else if (quality === 'medium') await lean(cast, 2048, 1024)
  const dragon = fighters.includes('ronin') ? await DragonAsset.load(base + '/assets/fighters/dragon.glb') : null
  const dir = new Director(camera)
  const game = { pipe, scene, camera, arena, vfx, atlas, assets, dir, dragon, time: 0, audio: null, hud: null }
  /** Advance and optionally draw one frame. alpha: position between ticks; dt: real seconds; simDt: slowed seconds. */
  game.frame = (show, alpha, dt, simDt, draw = true, ctx = {}) => {
    game.time += simDt; const u = shared; u.time.value = game.time; u.boil.value = Math.floor(game.time * 12) % 97; u.prev.value = pipe.prev.texture; u.res.value.set(pipe.W, pipe.H)
    camera.aspect = pipe.w / pipe.h
    show?.frame(alpha, dt, simDt)
    dir.update(dt, { world: show?.world, views: show?.views, dir, ...ctx })
    vfx.update(simDt, camera.position); arena.update(dt, game.time)
    const L = pipe.look; L.dof = dir.dof; L.focus = dir.focus; L.range = dir.range; if (show) L.mono = show.look.monoW
    if (draw) pipe.render(scene, camera, game.time)
  }
  return game
}
