# Tempest: how it is built

A storm, two warships and a captain's desk, rendered live on WebGPU with no libraries and no build step. This file is the contract between the people and agents working on it. Read it before touching anything.

## Rules

1. **Everything is made here.** Models, textures, materials, animation and sound come out of code in this folder (JavaScript, WGSL, or Blender/Python scripts in `tools/`). Nothing is downloaded, imported, traced or sampled: no models, scans, photos, HDRIs, textures, fonts, sounds, and no code libraries. The pictures and videos in `docs/refs/` are only to look at and measure; the game never loads them.
2. **The references decide.** The target is that a frame of the game can stand next to `docs/refs/*.jpg` and `docs/refs/video/*.mp4` and hold up. Compare side by side, name the biggest gap, fix it, repeat. Keep what looks better, undo what does not.
3. **Hands are made from scratch**, not MetaHumans: the owner chose this for this game on 2 January 2027, as an exception to the rule in the repository's CLAUDE.md. The ships carry no visible crew.
4. **Realism comes from** weak low-angle light, imperfect surfaces and believable motion. Nothing is clean, straight, evenly coloured or perfectly still.
5. **It must run smoothly** on an ordinary graphics chip. Respect the budgets below.

## One world, one scale

- 1 unit = 1 m on deck = 2.667 mm on the desk (1 : 375). `MM = 0.375` units per millimetre (src/world/bottle.js): model desk things in millimetres, multiply by MM.
- Right-handed, Y up, radians, seconds, kilograms or tonnes as noted. Quaternions `[x,y,z,w]`, matrices column-major. `quat.ypr(yaw, pitch, roll)`: yaw about Y, then pitch about Z, then roll about X; ships and bottle point along their own +X; positive pitch lifts the +X end.
- **World space**: desk top at y = 0, the viewer sits at +Z. Bottle's centre rests at (0, 54, 0), neck to the right (+X) and a little towards the viewer.
- **Bottle space**: X along the axis to the neck, origin in the middle of the body. Outer radius 45, inner 43, base at x = -84, mouth at 132.75. It is an exact solid of revolution: `bottleDistance()` on the CPU, `bottleSdf()` in WGSL.
- **Sea space**: origin at the bottle's centre, level with gravity, X along the bottle (yaw only). Ships, shot, smoke and waves live here. When the bottle tilts, the glass turns round the sea. `world.sea.level` is the mean water height for the present tilt (-10.5 lying level).
- **Ship space**: X forward, Y up, Z starboard, origin amidships at the design waterline. Dimensions in `src/world/ship-spec.js` (hull lines as functions, decks, masts, yards, sails, guns, fittings). Parts that move are nodes in `src/models/ship-nodes.js`.
- Light is physical: cd/m2, lux, candela. A candle is about 13 cd; `F.exposure` maps luminance to the film.

## Two layers and the glass

Everything outside the bottle is layer `E`, everything inside is layer `I`. Each has its own geometry buffers, depth and lit picture, drawn with the same camera. A full-screen pass then follows each pixel's ray through the glass (air, glass, air or water) and looks results up in the two layers. That is why the camera can sit outside, inside, or in the wall itself without a cut. One frame, in order (src/render/renderer.js):

`update` (CPU) → `compute` → shadows → for E, then I: geometry, `pass('geometry')`, light, `pass('lit')`, `forward`, `pass('forward')` → `join` (the glass) → `pass('joined')` → `film`.

## Systems

A system is a module in `src/systems/` with `async create(ctx)`, returning an object with any of the hooks above, listed in `src/systems.js`. `ctx = {gpu, renderer, world, rig, params, canvas}`.

| Hook | When |
| --- | --- |
| `update(world, dt, renderer)` | each frame before drawing: set nodes, uniforms, visibility |
| `compute(enc, world, renderer)` | GPU simulation. Also runs when frames are not drawn, so keep `dt`-correct |
| `shadow(pass, view, index, renderer)` | extra shadow casters; `view.layer`, matrix is `F.shadows[index].mat` |
| `gbuffer(pass, layer, renderer)` | own opaque geometry: output `packSurface()` |
| `forward(pass, layer, renderer)` | blended things over the lit layer, tested against its depth |
| `pass(enc, stage, layer, renderer)` | free passes at a stage |
| `join(enc, renderer)`, `film(enc, outTexture, renderer)` | the glass; the last step |
| `after(world, renderer)`, `settle()` | after submit; `settle` is awaited by the tools (finish read-backs there) |
| `resize(renderer)` | sizes changed |

Ordinary meshes need no hooks: `renderer.addFamily(name, {file: 'x.wgsl'})` with a material file defining `fn material(i: SurfIn) -> Surface` (see `shaders/render/gbuffer.wgsl`, `common/surface.wgsl`), then `renderer.addMesh({family, layer, vertices, indices, nodes, ...})` from a `MeshBuilder`, and `renderer.setNode(mesh.nodeBase + k, matrix)` each frame. Shadows, motion vectors and both layers come free. Bind group 0 is the frame (F, samplers, blue noise, bottle, sea, shadows, hulls, deck water); group 1 is geometry or a pass's own; group 2 a family's own textures.

Limits to respect: 16 sampled textures per stage in total (group 0 already uses 8), 4 storage textures, 8 storage buffers, 4 bind groups, no `f16`/subgroups without a fallback, 32-bit float textures are not filterable everywhere (use 16-bit). Depth is reversed (1 near, 0 infinity).

## World

`src/world/world.js` holds all live state as plain data. Only the owner writes a part; everyone reads.

| Part | Writer | What |
| --- | --- | --- |
| `bottle` | play | pose, velocity, acceleration, `held` |
| `sea.storm`, `sea.wind`, `sea.impulses` | play, air | strength 0..1.6; impulses `{x, z, r, push, foam, spray}` are consumed by the sea |
| `sea.height(x,z)`, `.normal`, `.velocity` | sea | surface under sea-space x,z for physics and effects |
| `ships[i]` | play | see `shipState()`; `hullTable`, `deckWater` come from hull and sea |
| `balls`, `player`, `view` | play | |
| `candles[]`, `draught` | light | wick position, flame height, power, tilt |
| `flashes[]`, `lightning` | air | short lights in sea space `{p, color, lux (at 1 m), radius, life, age, range}` |
| `camera` | lead (camera.js) | position, `t` 0 desk .. 1 deck |

**Events** (`world.emit(type, data)`, `world.on(type or '*', fn)`), positions in sea space unless noted: `gun.fire {ship, gun, p, dir}` · `gun.step {ship, gun, step}` (sponge, load, ram, prime, runout) · `gun.recoil {ship, gun}` · `splash {p, r, v}` · `hit.hull {ship, p (ship space), n, v, under}` · `hit.mast {ship, mast, p}` · `hit.sail {ship, sail, u, v}` · `hit.rig {ship, p}` · `mast.crack`, `mast.fall`, `mast.down {ship, mast, part}` · `wave.deck {ship, p, power}` · `bow.slam {ship, power}` · `bottle.grab`, `bottle.release`, `bottle.jolt {power}`, `bottle.flip` · `glass.hit {p, v}` · `glass.pass {inward}` · `lightning {p, power}` · `rope.haul`, `pump.stroke`, `wheel.turn`, `step.foot {p}` · `ship.sinking`, `ship.sunk {ship}` · `fight.won`, `fight.lost`, `fight.restart`.

## Who owns what

| System | Files | Shots to match |
| --- | --- | --- |
| lead | core/, render/renderer.js, render/gbuffer.wgsl, common/frame, math, surface, world/world.js, camera.js, bottle.js, systems.js, shots.js, main.js, tools/browser, serve, shot, film | all |
| sea | systems/sea.js, shaders/sim/sea*, render/water*, common/sea.wgsl, sim/deck-water.js | sea, hero, helm, wave |
| glass | systems/glass.js, shaders/render/glass*, common/bottle.wgsl, caustics | hero, glass, wall, flip |
| light | systems/light.js, systems/flames.js, render/light.wgsl, common/light.wgsl, common/brdf.wgsl, shadows, ambient and bounce light | all |
| air | systems/air.js, shaders/sim/air*, render/air*: storm cloud, rain, lightning, gun smoke and flash, spray, mist, dust | broadside, wave, helm |
| film | systems/film.js, shaders/render/film*: anti-aliasing and upscaling, focus, motion blur, bloom, grain, exposure; speed: quality levels, timings | all |
| hull | world/ship-spec.js, models/ship/, systems/ships.js, materials/ship.wgsl, common/ship.wgsl: hulls, decks, fittings, carving, shot holes | player, enemy, helm, hole, pump |
| rig | models/rig/, systems/rig.js, materials/rig*.wgsl, shaders/sim/cloth*: masts, spars, sails, ropes, blocks, knots; falling masts | player, up, rigging, mast |
| guns | models/guns/, systems/guns.js, materials/guns.wgsl: guns, carriages, tackle, tools, shot; debris and splinters | gun, broadside |
| desk | models/desk/, systems/desk.js, materials/desk.wgsl: desk, chart, instruments, candles' wax and sticks, cradle, cork and wax, cabin | hero, desk |
| hands | models/hand/, systems/hands.js, materials/skin.wgsl: both pairs of hands (holder's, and the sailor's on deck) | grip, shake, flip, up, pump |
| play | game.js, sim/: bottle in the hands, ship physics, sailing, gunnery, flooding, the enemy captain, the player, prompts, input | |
| sound | audio/, systems/sound.js | videos' sound |

Shared files belong to the lead. If you need something there, make the smallest additive change yourself: re-read the file first, edit, test, commit at once with a message that names the file. Never rewrite another owner's file; write to them (SendMessage) or to `main`.

## Budgets (1080p, mid-range card, high quality: 16 ms in all)

Sea simulation 1, water 1.5, geometry 2, shadows 2, light 2.5, bounce and occlusion 1.5, glass 2, air 2, film 2 ms. Triangles near the camera: a hull 350 k, a rig 300 k, guns 15 k each at close range and 2 k far, desk 400 k, a hand 60 k; give every mesh at least one coarse level (`lods`) at about a tenth. `renderer.q.level`: 0 low, 1 medium, 2 high, 3 ultra. Loading: under 10 s on an ordinary laptop; build heavy geometry in parts so the page stays alive.

## Testing

There is no graphics card here. `tools/shot.mjs` runs the real game on Chromium's software GPU, a few seconds per frame.

```
node tools/shot.mjs helm --side --w 960 --h 540          # picture, with the reference beside it (src/shots.js lists the names)
node tools/shot.mjs hero --q "only=sea,glass" --t 4 --frames 8
```

`only=` uses your detailed systems and stand-ins for the rest: build that way, then check with everything on. Look at every picture you make (Read tool). Three test browsers may run at once; the tools queue for you. Keep test pictures small (640x360) while iterating and full size (1280x720) for judging. Put temporary files in the scratch folder, never in the repository. Before each commit: `node tools/check.mjs` (starts the game, both views, no errors) and commit only your own paths: `git add <paths> && git commit -m "Tempest <system>: ..."` ending with the two attribution lines used in the log. If git is locked, wait a second and retry. Do not push, do not change branches.

Write plain code: short names that say what they hold, comments that say why, compact but readable lines.
