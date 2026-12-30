// node shot.mjs <url path> <out.png> [width height] : one headless screenshot after window.done
import { createRequire } from 'node:module'
const require = createRequire(import.meta.url)
let chromium
try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
const [url, out, w = 1800, h = 1000] = process.argv.slice(2)
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const p = await b.newPage({ viewport: { width: +w, height: +h } })
p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/GPU stall|swiftshader|GL Driver/i.test(m.text())) console.log(m.type(), m.text()) })
p.on('pageerror', e => console.log('PAGEERROR', e.message, (e.stack || '').split('\n')[1] || ''))
await p.goto(`http://localhost:${process.env.PORT || 8080}/${url}`)
await p.waitForFunction('window.done===true', null, { timeout: 100000 }).catch(e => console.log('timeout', e.message.split('\n')[0]))
await p.screenshot({ path: out, fullPage: true })
await b.close()
