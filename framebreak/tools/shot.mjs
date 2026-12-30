// node shot.mjs <url path> <out.png> [width height] : one headless screenshot after window.done
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
let chromium
try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
const [url, out, w = 1800, h = 1000] = process.argv.slice(2)
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: +w, height: +h } })
let said = 0
p.on('console', m => { const t = m.text(); if ((['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader|GL Driver/i.test(t) || /^fb:/.test(t)) && said++ < 6) console.log(m.type(), t.length > 900 ? t.slice(0, 900) + ' ...' : t) })
p.on('pageerror', e => console.log('PAGEERROR', e.message, (e.stack || '').split('\n')[1] || ''))
const res = await p.goto(/^http/.test(url) ? url : `http://localhost:${process.env.PORT || 8080}/${url}`)
if (!res.ok()) { console.log('HTTP', res.status(), res.url()); await b.close(); process.exit(1) }
let broke = false; p.on('pageerror', () => { broke = true })
for (let i = 0; i < 360 && !broke; i++) { if (await p.evaluate('window.done===true').catch(() => false)) break; await new Promise(r => setTimeout(r, 250)) }
console.log(await p.title())
await p.screenshot({ path: out, fullPage: true })
await b.close()
