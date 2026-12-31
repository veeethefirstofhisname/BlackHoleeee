// Drives the real page in headless Chromium: node --test test/ui.test.mjs   (needs playwright and a running or free port 8099)
import test, { before, after } from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const require = createRequire(import.meta.url), root = fileURLToPath(new URL('..', import.meta.url)), PORT = 8099
let chromium; try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
let srv, b, p, errors = []
const adv = (n = 1) => p.evaluate(n => { fb.drawing = false; for (let i = 0; i < n; i++) fb.advance(1 / 60) }, n)
const ev = f => p.evaluate(f), key = async (k, n = 2) => { await p.keyboard.press(k); await adv(n) }
const until = (expr, max = 6000) => p.evaluate(([e, m]) => { const f = new Function('return ' + e); fb.drawing = false; let i = 0; while (i < m && !f()) { fb.advance(1 / 60); i++ } return f() ? i : -1 }, [expr, max])
before(async () => {
  srv = spawn(process.execPath, ['tools/serve.mjs', String(PORT)], { cwd: root, stdio: 'ignore' }); await new Promise(r => setTimeout(r, 500))
  b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }); p = await b.newPage({ viewport: { width: 480, height: 270 } })
  p.on('pageerror', e => errors.push(e.message)); p.on('console', m => { if (m.type() === 'error' || (m.type() === 'warning' && /^fb:|^THREE/.test(m.text()))) errors.push(m.text().slice(0, 300)) })
  await p.goto(`http://localhost:${PORT}/index.html?manual=1&q=low`); await p.waitForFunction('window.ready===true', null, { timeout: 90000 })
}, { timeout: 120000 })
after(async () => { await b?.close(); srv?.kill() })

test('gate, opening, skip, menu', async () => {
  assert.equal(await ev(() => fb.s), 'gate'); await key('Enter', 3); assert.equal(await ev(() => fb.s), 'opening'); await adv(200); await key('Enter', 3); assert.equal(await ev(() => fb.s), 'menu')
  assert.ok(await ev(() => fb.opt.seen), 'the opening is remembered as seen'); assert.deepEqual(errors, [])
})
test('the opening plays to its end on its own and hands over to the menu', async () => { await ev(() => fb.go('opening')); const n = await until("fb.s==='menu'", 1400); assert.ok(n > 60 * 15 && n < 60 * 20, `${(n / 60).toFixed(1)} s`); assert.deepEqual(errors, []) })
test('every menu entry opens and backs out', async () => {
  for (const [i, want] of [[4, 'HOW TO FIGHT'], [5, 'OPTIONS'], [6, 'CREDITS']]) { await p.evaluate(i => { fb.sel(i) }, i); await key('Enter', 4); assert.equal(await ev(() => fb.slate.open && fb.slate.menu.title), want); await key('Escape', 4); assert.equal(await ev(() => fb.slate.open), false) }
  assert.deepEqual(errors, [])
})
test('forty trips between menu, benches and stage leak nothing', async () => {
  const mem = () => ev(() => ({ g: fb.pipe.renderer.info.memory.geometries, t: fb.pipe.renderer.info.memory.textures, n: (() => { let k = 0; fb.scene.traverse(() => k++); return k })(), trails: fb.vfx.trails.size }))
  const trip = async m => { await ev(m => fb.go('pick', { mode: m }), m); await adv(20); await key('ArrowRight', 20); await key('Enter', 80); await key('ArrowLeft', 10); await key('Enter', 80); assert.equal(await ev(() => fb.s), 'walkon'); await adv(20); await key('Enter', 6); assert.equal(await ev(() => fb.s), 'fight'); await adv(30); await key('Escape', 3); assert.ok(await ev(() => fb.paused)); await ev(() => { fb.slate.hide(); fb.paused = false; fb.go('menu') }); await adv(4) }
  await trip('cpu'); await trip('versus'); const a = await mem(); for (let i = 0; i < 38; i++) await trip(['cpu', 'versus', 'training'][i % 3]); const c = await mem()
  assert.equal(c.n, a.n, `scene objects ${a.n} -> ${c.n}`); assert.equal(c.trails, a.trails); assert.ok(c.g <= a.g + 4, `geometries ${a.g} -> ${c.g}`); assert.ok(c.t <= a.t + 4, `textures ${a.t} -> ${c.t}`); assert.deepEqual(errors, [])
}, { timeout: 110000 })
test('versus keeps the two seats apart on one keyboard', async () => {
  await ev(() => fb.go('fight', { ids: ['ronin', 'outlaw'], mode: 'versus' })); await until("fb.world.phase==='fight'"); const x = await ev(() => fb.world.fighters.map(f => f.x))
  await p.keyboard.down('KeyD'); await adv(20); await p.keyboard.up('KeyD'); const y = await ev(() => fb.world.fighters.map(f => f.x)); assert.ok(y[0] > x[0] + .15, 'player one walked'); assert.ok(Math.abs(y[1] - x[1]) < .02, 'player two did not')
  await p.keyboard.press('Comma'); await adv(3); assert.equal(await ev(() => fb.world.fighters[1].moveId), 'light_1'); assert.equal(await ev(() => fb.world.fighters[0].moveId), null)
})
test('a controller plays, unplugging pauses, plugging back resumes', async () => {
  await ev(() => { const B = () => Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })); window.pad = { index: 0, id: 'Test Pad', axes: [0, 0, 0, 0], buttons: B(), connected: true }; window.plug = true; fb.input.source = () => window.plug ? [window.pad] : []; const e = new Event('gamepadconnected'); e.gamepad = window.pad; dispatchEvent(e); fb.go('fight', { ids: ['hunter', 'tempest'], mode: 'cpu' }); fb.match.brains[1] = null })
  await until("fb.world.phase==='fight'"); await ev(() => { pad.axes[0] = 1 }); await adv(15); await ev(() => { pad.axes[0] = 0; pad.buttons[2] = { pressed: true, value: 1 } }); await adv(2); assert.equal(await ev(() => fb.world.fighters[0].moveId), 'light_1'); await ev(() => { pad.buttons[2] = { pressed: false, value: 0 } }); await adv(60)
  await ev(() => { window.plug = false; const e = new Event('gamepaddisconnected'); e.gamepad = window.pad; dispatchEvent(e) }); await adv(2); assert.ok(await ev(() => fb.paused && fb.slate.open)); const t = await ev(() => fb.world.tick); await adv(30); assert.equal(await ev(() => fb.world.tick), t, 'time stands still')
  await ev(() => { window.plug = true; const e = new Event('gamepadconnected'); e.gamepad = window.pad; dispatchEvent(e); pad.buttons[0] = { pressed: true, value: 1 } }); await adv(2); await ev(() => { pad.buttons[0] = { pressed: false, value: 0 } }); await adv(10); assert.ok(!(await ev(() => fb.paused)), 'A resumes'); assert.ok(await ev(() => fb.world.tick) > t)
  await ev(() => { pad.buttons[7] = { pressed: true, value: 1 } }); await adv(1); const bits = await ev(() => fb.input.read()[0]); assert.equal(bits & 96, 96, 'the right trigger is Super'); await ev(() => { fb.input.source = () => []; const e = new Event('gamepaddisconnected'); e.gamepad = window.pad; fb.slate.hide(); fb.paused = false; fb.go('menu') }); await adv(3); assert.deepEqual(errors, [])
})
test('all six pairings run a full match, reach results, rematch, and replay to the same ending', async () => {
  const F = ['outlaw', 'ronin', 'hunter', 'tempest']; let k = 0
  for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) {
    await p.evaluate(([a, b, s]) => fb.go('fight', { ids: [a, b], mode: 'demo', cpu: 'hard,normal', seed: s }), [F[i], F[j], 40 + k++]); assert.ok(await until('fb.over', 60 * 240) > 0, `${F[i]} v ${F[j]} never ended`); assert.ok(await ev(() => fb.slate.open)); const h = await ev(() => fb.reel[0].hash)
    if (k === 1) { await key('Enter', 4); assert.equal(await ev(() => fb.s), 'fight'); assert.equal(await ev(() => fb.world.round), 1) }
    await ev(() => { fb.slate.hide(); fb.go('replay', { rec: fb.reel[0] }) }); assert.ok(await until('fb.rep.done', 60 * 400) > 0); if (k !== 1) assert.equal(await ev(() => fb.rep.world.hash()), h, 'replay drifted'); await ev(() => { fb.slate.hide(); fb.go('menu') }); await adv(2)
  }
  assert.deepEqual(errors, [])
}, { timeout: 110000 })
test('training: reset, dummy modes, frame data and hit volumes', async () => {
  await ev(() => fb.go('fight', { ids: ['ronin', 'hunter'], mode: 'training' })); await adv(10); await p.keyboard.down('KeyD'); await adv(80); await p.keyboard.up('KeyD'); await key('KeyJ', 60); const l = await ev(() => fb.training.last); assert.equal(l.id, 'light_1'); assert.equal(l.start, 6); assert.equal(l.res, 'hit'); assert.ok(Number.isFinite(l.adv), 'advantage measured'); assert.ok(await ev(() => fb.training.n > 100), 'volumes drawn')
  for (const m of ['crouch', 'guard', 'jump', 'cpu', 'stand']) { await p.evaluate(m => { fb.training.set.dummy = m; fb.training.sync() }, m); await adv(40) } await key('Backspace', 2); const q = await ev(() => fb.world.fighters.map(f => +f.x.toFixed(2))); assert.deepEqual(q, [-1.35, 1.35]); await ev(() => fb.go('menu')); assert.deepEqual(errors, [])
})
test("the Ronin's frame-skip and Dragon Stroke are held drawings, and showing hit volumes turns that off", async () => {
  // what would be on screen after each tick: the bone matrices the renderer would upload
  const film = (keys, clip, gap, boxes) => p.evaluate(([keys, clip, gap, boxes]) => {
    fb.go('fight', { ids: ['ronin', 'outlaw'], mode: 'training' }); fb.drawing = false; fb.training.set.boxes = boxes; const [A, B] = fb.world.fighters, V = fb.show.views, out = [], read = fb.input.read, pic = v => { v.skels.forEach(s => s.update()); let h = 0; const m = v.skels[0].boneMatrices; for (let i = 0; i < m.length; i++) h = (h * 31 + Math.round(m[i] * 1e5)) | 0; return h }
    A.x = A.px = -gap / 2; B.x = B.px = gap / 2; A.z = A.pz = B.z = B.pz = 0; fb.world.meter[0] = 100; A.res = 100; let last = [0, 0], t = 0; fb.input.read = () => [t > 3 && t < 8 ? keys : 0, 0]
    for (; t < 320 && !(out.length && A.clipName !== clip); t++) { fb.advance(1 / 60); if (A.clipName !== clip) continue; const h = V.map(pic); out.push([A.f, h[0] !== last[0], h[1] !== last[1], V[0].group.visible]); last = h }
    fb.input.read = read; return out
  }, [keys, clip, gap, boxes])
  const drawn = (r, who, from, to) => [...new Set(r.filter(x => x[who] && x[0] >= from && x[0] < to).map(x => x[0]))]
  const { IN } = await import('../src/sim/input.js'), skip = await film(IN.RIGHT | IN.S, 'dash_slash', 2.8, false)
  assert.deepEqual(drawn(skip, 1, 9, 40), [9, 18, 21, 25]); assert.deepEqual([...new Set(skip.filter(x => !x[3]).map(x => x[0]))], [15, 16, 17], 'three frames show nobody'); assert.ok(drawn(skip, 1, 40, 58).length > 14, 'then he moves freely')
  const free = await film(IN.RIGHT | IN.S, 'dash_slash', 2.8, true); assert.ok(drawn(free, 1, 9, 40).length > 24, 'with hit volumes on show the picture follows every tick')
  const sup = await film(IN.H | IN.S, 'super', 1.8, false), a = drawn(sup, 1, 0, 126), b = drawn(sup, 2, 0, 110); assert.deepEqual(a.filter(f => f < 110), b, 'inside the painting both bodies are on the same drawings'); for (const hit of [14, 39, 66, 106]) assert.ok(a.includes(hit), `the blow on ${hit} has its own drawing`); assert.ok(a.length > 24 && a.length < 36, `${a.length} drawings`)
  assert.deepEqual(errors, [])
})
test('throws keep the two bodies out of each other', async () => {
  const r = await p.evaluate(async F => {
    const { sink } = await import('./src/fighter/apart.js'), { IN } = await import('./src/sim/input.js'), out = []; fb.drawing = false
    for (const me of F) for (const foe of F) if (me !== foe) {
      fb.go('fight', { ids: [me, foe], mode: 'training' }); fb.training.set.boxes = false; const [A, B] = fb.world.fighters, [a, b] = fb.show.views, read = fb.input.read; let t = 0, deep = 0, worst = 0, seen = 0; A.x = A.px = -.55; B.x = B.px = .55; A.z = A.pz = B.z = B.pz = 0
      fb.input.read = () => [t > 3 && t < 8 ? IN.L | IN.G : 0, 0]; for (; t < 110; t++) { fb.advance(1 / 60); if (A.clipName === 'throw') seen++; const k = seen ? sink(a, b) : 0; worst = Math.max(worst, k); if (k > .09) deep++ } fb.input.read = read; out.push([me, foe, seen, deep, +(worst * 100).toFixed(0)])
    }
    fb.training.set.boxes = true; return out
  }, ['outlaw', 'ronin', 'hunter', 'tempest'])
  for (const [me, foe, seen, deep, worst] of r) { assert.ok(seen > 40, `${me} threw ${foe}`); assert.ok(deep <= 2 && worst < 20, `${me} throwing ${foe}: ${worst} cm deep, ${deep} ticks over 9 cm`) } assert.deepEqual(errors, [])
})
test('How to Fight and the prompts are in words, with the key beside them', async () => {
  await ev(() => fb.go('menu')); await adv(3); for (const id of ['outlaw', 'ronin', 'hunter', 'tempest']) { await p.evaluate(id => fb.help(id), id); await adv(3); const caps = await ev(() => [...document.querySelectorAll('.slate .moves kbd')].map(k => k.firstChild.textContent)); assert.ok(caps.length > 40, `${caps.length} caps`); assert.deepEqual(caps.filter(c => c.length < 4), [], 'no letter codes'); assert.ok(!(await ev(() => document.querySelector('.slate .body').textContent)).includes('undefined')) } assert.equal(await ev(() => document.querySelector('.slate .keyed kbd i').textContent), 'A D'); await key('Escape', 3)
  await ev(() => { fb.taught = false; fb.go('fight', { ids: ['outlaw', 'ronin'], mode: 'cpu' }) }); await adv(3); assert.equal(await ev(() => fb.keysEl.textContent.replace(/\s+/g, ' ').trim()), 'J PunchK SmashL SpecialI BlockSpace JumpS DuckShift DodgeU GrabO Super'); await ev(() => fb.go('menu')); await adv(3); assert.deepEqual(errors, [])
})
test('Grab counts even while Block is held', async () => {
  await ev(() => fb.go('fight', { ids: ['ronin', 'outlaw'], mode: 'training' })); await adv(10); await ev(() => { const [A, B] = fb.world.fighters; A.x = A.px = -.5; B.x = B.px = .5 }); await p.keyboard.down('KeyI'); await adv(12); assert.equal(await ev(() => fb.world.fighters[0].clipName), 'block'); await p.keyboard.down('KeyU'); let got = false; for (let i = 0; i < 12 && !got; i++) { await adv(1); got = (await ev(() => fb.world.fighters[0].clipName)).startsWith('throw') } assert.ok(got, 'the grab came out'); await p.keyboard.up('KeyU'); await p.keyboard.up('KeyI'); await adv(2); await ev(() => fb.go('menu')); await adv(2); assert.deepEqual(errors, [])
})
test('sound: music follows the scene, nobody talks over themselves, and no cue is missing', async () => {
  await p.waitForFunction('fb.audio.ready', null, { timeout: 60000 }); await ev(() => { fb.audio.start(); fb.go('menu') }); await adv(3); await p.waitForFunction(() => fb.audio.slots.mus?.src && fb.audio.slots.mus.name === 'mus_menu', null, { timeout: 20000 })
  await ev(() => fb.go('fight', { ids: ['ronin', 'hunter'], mode: 'cpu' })); await adv(3); await p.waitForFunction(() => fb.audio.slots.mus?.src && fb.audio.slots.mus.name === 'mus_hunter', null, { timeout: 20000 }); assert.ok(await ev(() => { const s = fb.audio.slots.mus.src; return s.loop && s.loopEnd > s.loopStart + 8 && s.loopEnd < s.buffer.duration }), 'the theme goes round inside its file')
  const [a, b, c] = await ev(() => { const A = fb.audio, q = [A.say(0, 'vo_ronin_pain', { rank: 4 }), A.say(0, 'vo_ronin_light', { rank: 1 }), A.say(0, 'vo_ronin_heavy', { rank: 7 })]; return q.map(Boolean) }); assert.deepEqual([a, b, c], [true, false, true], 'a small grunt waits, a big shout does not')
  for (const id of ['outlaw', 'tempest', 'ronin', 'hunter', 'outlaw']) { await p.evaluate(id => fb.audio.song('mus_' + id), id); await p.waitForFunction(id => fb.audio.slots.mus?.src && fb.audio.slots.mus.name === 'mus_' + id, id, { timeout: 20000 }) } assert.ok(await ev(() => fb.audio.songs.size) <= 6, 'old songs are let go'); assert.equal(await ev(() => fb.audio.miss?.size || 0), 0, 'no sound was asked for that does not exist'); await ev(() => fb.go('menu')); await adv(3); assert.deepEqual(errors, [])
}, { timeout: 90000 })
test('options persist and quality can change mid-session', async () => { for (const q of ['medium', 'high', 'low']) { await p.evaluate(q => fb.quality(q), q); await p.evaluate(() => { fb.drawing = true; fb.advance(1 / 60); fb.drawing = false }) } await ev(() => { fb.opt.shake = 0; fb.save() }); assert.equal(JSON.parse(await ev(() => localStorage.getItem('framebreak.options'))).shake, 0); assert.deepEqual(errors, []) })
