// On-screen controls on an emulated phone (Chromium's Pixel 7 profile): node --test test/touch.test.mjs
import test, { before, after } from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
const require = createRequire(import.meta.url), root = fileURLToPath(new URL('..', import.meta.url)), PORT = 8098
let pw; try { pw = require('playwright') } catch { pw = require('/usr/local/lib/node_modules/playwright') }
let srv, b, p, cdp, errors = []
const adv = n => p.evaluate(n => { fb.drawing = false; for (let i = 0; i < n; i++) fb.advance(1 / 60) }, n), ev = f => p.evaluate(f), touch = (type, x, y) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: x === undefined ? [] : [{ x, y, id: 1 }] })
before(async () => {
  srv = spawn(process.execPath, ['tools/serve.mjs', String(PORT)], { cwd: root, stdio: 'ignore' }); await new Promise(r => setTimeout(r, 500))
  b = await pw.chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }); const c = await b.newContext({ ...pw.devices['Pixel 7 landscape'] }); p = await c.newPage(); cdp = await c.newCDPSession(p); p.on('pageerror', e => errors.push(e.message))
  await p.goto(`http://localhost:${PORT}/index.html?manual=1&q=low&scene=fight&mode=training&a=ronin&b=outlaw`); await p.waitForFunction('window.ready===true', null, { timeout: 90000 }); await adv(120)
}, { timeout: 120000 })
after(async () => { await b?.close(); srv?.kill() })
const button = async k => { const r = await p.locator('.touch .btns button', { hasText: new RegExp('^' + k + '$') }).boundingBox(); assert.ok(r, `there is a ${k} button`); return { ...r, cx: r.x + r.width / 2, cy: r.y + r.height / 2 } }
const clip = () => ev(() => fb.world.fighters[0].clipName), rest = async () => { await touch('touchEnd'); await adv(85); await ev(() => fb.training.reset()); await adv(20) }
test('every button says in words what it does, and does it', async () => {
  const said = await ev(() => [...document.querySelectorAll('.touch button')].map(b => b.textContent)); assert.deepEqual([...said].sort(), ['Block', 'Dodge', 'Duck', 'Grab', 'Jump', 'Pause', 'Slash', 'Smash', 'Special', 'Super']); assert.ok(said.every(w => w.length > 3), 'no single letters')
  for (const [k, want] of [['Slash', 'light_1'], ['Smash', 'heavy'], ['Special', 'special'], ['Block', 'block'], ['Jump', 'jump'], ['Duck', 'crouch'], ['Dodge', 'dodge'], ['Grab', 'throw_try'], ['Super', 'super_start']]) {
    const r = await button(k); assert.ok(Math.min(r.width, r.height) >= 44, `${k} is big enough for a thumb`); await touch('touchStart', r.cx, r.cy); const seen = new Set(); for (let i = 0; i < 9; i++) { await adv(1); seen.add(await clip()) } assert.ok([...seen].some(c => c.startsWith(want) || (want === 'throw_try' && c.startsWith('throw'))), `${k} -> ${[...seen]}`); await rest()
  }
  await ev(() => fb.go('fight', { ids: ['outlaw', 'ronin'], mode: 'training' })); await adv(120); assert.ok(await button('Punch'), 'whoever has fists punches'); await ev(() => fb.go('fight', { ids: ['ronin', 'outlaw'], mode: 'training' })); await adv(120)
})
test('one thumb can do the two-button moves', async () => {
  const D = await button('Duck'), P = await button('Slash'), G = await button('Block'), S = await button('Special')
  await touch('touchStart', D.cx, D.cy); await adv(8); await touch('touchMove', P.cx, P.cy); await adv(5); assert.equal(await clip(), 'low', 'slide from Duck to Slash'); await rest()
  await touch('touchStart', D.cx, D.cy); await adv(6); await touch('touchEnd'); await adv(6); await touch('touchStart', P.cx, P.cy); await adv(5); assert.equal(await clip(), 'low', 'Duck, then Slash'); await rest()
  await touch('touchStart', P.cx, P.cy); await adv(5); assert.equal(await clip(), 'light_1', 'Slash alone is the ordinary one'); await rest()
  await touch('touchStart', G.cx, G.cy); await adv(8); await touch('touchMove', S.cx, S.cy); await adv(5); assert.equal(await clip(), 'counter', 'slide from Block to Special'); await rest()
  // a tap that starts and ends between two frames still counts
  await touch('touchStart', P.cx, P.cy); await touch('touchEnd'); await adv(4); assert.equal(await clip(), 'light_1', 'a very quick tap is not lost'); await adv(85); await ev(() => fb.training.reset()); await adv(20)
})
test('the stick walks and Pause pauses', async () => {
  const pad = await p.locator('.touch .pad').boundingBox(), x = await ev(() => fb.world.fighters[0].x); await touch('touchStart', pad.x + pad.width * .08, pad.y + pad.height / 2); await adv(30); await touch('touchEnd'); assert.ok(await ev(() => fb.world.fighters[0].x) < x - .2, 'the stick walks')
  const s = await p.locator('.touch .stop').boundingBox(); await p.touchscreen.tap(s.x + s.width / 2, s.y + s.height / 2); await adv(4); assert.ok(await ev(() => fb.slate.open), 'pause opens'); const r = await p.locator('.slate li button', { hasText: 'Resume' }).boundingBox(); await p.waitForTimeout(300); await p.touchscreen.tap(r.x + 60, r.y + r.height / 2); await adv(4); assert.ok(!(await ev(() => fb.slate.open)), 'Resume resumes'); assert.deepEqual(errors, [])
})
test('nothing overlaps, lying down or upright, on small phones too', async () => {
  const box = async q => p.locator(q).first().boundingBox(), hit = (a, b) => a.x < b.x + b.width - .5 && b.x < a.x + a.width - .5 && a.y < b.y + b.height - .5 && b.y < a.y + a.height - .5
  for (const [w, h] of [[863, 360], [412, 839], [667, 331], [360, 640], [320, 568]]) {
    await p.setViewportSize({ width: w, height: h }); await adv(3); const all = await ev(() => [...document.querySelectorAll('.touch .btns button, .touch .pad, .touch .stop, .sheet')].map(b => { const r = b.getBoundingClientRect(); return { n: b.textContent.slice(0, 9) || 'stick', x: r.x, y: r.y, width: r.width, height: r.height } })); assert.equal(all.length, 12)
    for (const a of all) { assert.ok(a.x >= 0 && a.y >= 0 && a.x + a.width <= w + .5 && a.y + a.height <= h + .5, `${a.n} is on the screen at ${w}x${h}`); for (const b of all) if (a !== b) assert.ok(!hit(a, b), `${a.n} over ${b.n} at ${w}x${h}`) }
    const tight = await ev(() => [...document.querySelectorAll('.touch .btns button')].filter(b => { const r = document.createRange(); r.selectNodeContents(b); return r.getBoundingClientRect().width > b.clientWidth }).map(b => b.textContent)); assert.deepEqual(tight, [], `words fit their buttons at ${w}x${h}`)
  }
  await p.setViewportSize({ width: 863, height: 360 }); await adv(3)
})
test('menus, benches and replays can be worked with taps alone', async () => {
  const tapWord = async w => { const r = await p.locator('.keys button', { hasText: w }).first().boundingBox(); assert.ok(r, `there is a ${w} button`); assert.ok(r.height >= 44); await p.touchscreen.tap(r.x + r.width / 2, r.y + r.height / 2); await adv(3) }
  await ev(() => fb.go('menu')); await adv(90); const spots = await ev(() => fb.menu.rects.length); assert.equal(spots, 7); await ev(() => fb.go('pick', { mode: 'cpu' })); await adv(110); assert.equal(await ev(() => fb.who), 'ronin'); assert.ok(await p.locator('.keys button', { hasText: '▶' }).isDisabled(), 'the last bench has nobody to its right'); await tapWord('◀'); await adv(40); assert.equal(await ev(() => fb.who), 'hunter'); await tapWord('▶'); await adv(40); assert.equal(await ev(() => fb.who), 'ronin'); await tapWord('Choose'); await adv(90); await tapWord('Choose'); await adv(90); assert.equal(await ev(() => fb.s), 'walkon'); await tapWord('Skip'); assert.equal(await ev(() => fb.s), 'fight')
  await ev(() => { fb.go('fight', { ids: ['ronin', 'hunter'], mode: 'demo', cpu: 'hard,normal', seed: 41 }); fb.drawing = false; let i = 0; while (!fb.over && i++ < 15000) fb.advance(1 / 60); fb.slate.hide(); fb.go('replay', { rec: fb.reel[0] }) }); await adv(20); await tapWord('Speed'); assert.equal(await ev(() => fb.rp.speed), .5); await tapWord('Camera'); assert.equal(await ev(() => fb.rp.cam), 'game'); await tapWord('Pause'); assert.equal(await ev(() => fb.rp.play), false); await tapWord('Done'); assert.equal(await ev(() => fb.s), 'menu')
  await ev(() => fb.options(() => fb.slate.hide())); await adv(4); const v = await ev(() => fb.opt.music), down = await p.locator('.slate li', { hasText: 'Music' }).locator('[data-way=left]').boundingBox(); await p.waitForTimeout(300); await p.locator('.slate li', { hasText: 'Music' }).locator('[data-way=left]').tap(); assert.ok(await ev(() => fb.opt.music) < v, 'volume can be turned down, not only up'); assert.deepEqual(errors, [])
}, { timeout: 60000 })
