// Drives the real page frame by frame: node drive.mjs <out dir> <w> <h> <dpr> "<query>" step...
//   steps: until:max:expression  +N (advance N frames without drawing)  run:N  shot:name  key:Code  hold:Code:N  pad  eval:js  sheet:name:every:count
import { createRequire } from 'node:module'
import { mkdirSync, writeFileSync } from 'node:fs'
const require = createRequire(import.meta.url); let chromium
try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
const [out, w, h, dpr, query, ...steps] = process.argv.slice(2); mkdirSync(out, { recursive: true })
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }), p = await b.newPage({ viewport: { width: +w, height: +h }, deviceScaleFactor: +dpr }); let said = 0, bad = 0
p.on('console', m => { const t = m.text(); if ((['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader|GL Driver|AudioContext/i.test(t) || /^fb:/.test(t)) && said++ < 12) { console.log(m.type(), t.slice(0, 1200)); if (m.type() === 'error') bad++ } }); p.on('pageerror', e => { bad++; console.log('PAGEERROR', e.message, (e.stack || '').split('\n').slice(1, 4).join(' | ')) })
const t0 = Date.now(); await p.goto(`http://localhost:${process.env.PORT || 8080}/index.html?manual=1&${query}`); for (let i = 0; i < 400 && !bad; i++) { if (await p.evaluate('window.ready===true').catch(() => false)) break; await new Promise(r => setTimeout(r, 200)) } console.log('loaded', Date.now() - t0, 'ms')
await p.evaluate(() => { const L = document.getElementById('load'); L && L.remove(); window.adv = (n, draw) => { for (let i = 0; i < n; i++) { fb.drawing = draw && i === n - 1; fb.advance(1 / 60) } } })
const shot = async n => { await p.screenshot({ path: `${out}/${n}.png` }) }
for (const s of steps) {
  if (bad > 3) break; const [k, ...a] = s.split(':'), t = Date.now()
  if (k[0] === '+') await p.evaluate(n => adv(n, false), +k.slice(1)); else if (k === 'run') await p.evaluate(n => adv(n, true), +a[0])
  else if (k === 'shot') { await p.evaluate(() => adv(1, true)); await shot(a[0]) } else if (k === 'key') { await p.keyboard.press(a[0]) } else if (k === 'down') await p.keyboard.down(a[0]); else if (k === 'up') await p.keyboard.up(a[0])
  else if (k === 'hold') { await p.keyboard.down(a[0]); await p.evaluate(n => adv(n, false), +a[1]); await p.keyboard.up(a[0]) } else if (k === 'eval') console.log(JSON.stringify(await p.evaluate(a.join(':'))))
  else if (k === 'until') console.log(k, a[0], await p.evaluate(([e, n]) => { const f = new Function('return ' + e); let i = 0; while (i < n && !f()) { adv(1, false); i++ } return i }, [a.slice(1).join(':'), +a[0]]), 'frames')
  else if (k === 'sheet') { const [n, every, count] = a; for (let i = 0; i < +count; i++) { await p.evaluate(e => adv(e, true), +every); await shot(`${n}_${String(i).padStart(3, '0')}`) } }
  if (process.env.V) console.log(s, Date.now() - t, 'ms')
}
await b.close(); process.exit(bad ? 1 : 0)
