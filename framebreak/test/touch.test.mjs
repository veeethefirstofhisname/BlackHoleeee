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
test('six buttons, stick and pause reach the fighter', async () => {
  for (const [k, want] of [['L', 'light_1'], ['H', 'heavy'], ['S', 'special'], ['G', 'block'], ['J', 'jump'], ['D', 'dodge']]) { const r = await p.locator('.touch .btns button', { hasText: new RegExp('^' + k + '$') }).boundingBox(); assert.ok(Math.min(r.width, r.height) >= 44, `${k} is big enough for a thumb`); await touch('touchStart', r.x + r.width / 2, r.y + r.height / 2); await adv(4); assert.ok((await ev(() => fb.world.fighters[0].clipName)).startsWith(want), `${k} -> ${await ev(() => fb.world.fighters[0].clipName)}`); await touch('touchEnd'); await adv(70) }
  const pad = await p.locator('.touch .pad').boundingBox(), x = await ev(() => fb.world.fighters[0].x); await touch('touchStart', pad.x + pad.width * .08, pad.y + pad.height / 2); await adv(30); await touch('touchEnd'); assert.ok(await ev(() => fb.world.fighters[0].x) < x - .2, 'the stick walks')
  const s = await p.locator('.touch .stop').boundingBox(); await p.touchscreen.tap(s.x + s.width / 2, s.y + s.height / 2); await adv(4); assert.ok(await ev(() => fb.slate.open), 'pause opens'); assert.deepEqual(errors, [])
})
test('training data stays clear of the controls', async () => {
  await p.keyboard.press('Escape'); await adv(6); const box = async q => p.locator(q).first().boundingBox(), hit = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height, sheet = await box('.sheet')
  for (const q of ['.touch .pad', '.touch .btns button', '.touch .stop']) assert.ok(!hit(sheet, await box(q)), q)
})
