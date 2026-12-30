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
  await ev(() => { pad.buttons[7] = { pressed: true, value: 1 } }); await adv(1); const bits = await ev(() => fb.input.read()[0]); assert.equal(bits & 96, 96, 'the right trigger is Heavy + Special'); await ev(() => { fb.input.source = () => []; const e = new Event('gamepaddisconnected'); e.gamepad = window.pad; fb.slate.hide(); fb.paused = false; fb.go('menu') }); await adv(3); assert.deepEqual(errors, [])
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
test('options persist and quality can change mid-session', async () => { for (const q of ['medium', 'high', 'low']) { await p.evaluate(q => fb.quality(q), q); await p.evaluate(() => { fb.drawing = true; fb.advance(1 / 60); fb.drawing = false }) } await ev(() => { fb.opt.shake = 0; fb.save() }); assert.equal(JSON.parse(await ev(() => localStorage.getItem('framebreak.options'))).shake, 0); assert.deepEqual(errors, []) })
