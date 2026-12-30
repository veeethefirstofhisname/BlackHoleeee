// Numbers for docs/PERFORMANCE.md: node tools/measure.mjs [out.json]    (needs the dev server on 8080 and Playwright's Chromium)
// CPU time per frame is measured with drawing switched off, so it is JavaScript only. The software GL used here says nothing about a real GPU.
import { createRequire } from 'node:module'
import { statSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { cpus } from 'node:os'
const require = createRequire(import.meta.url); let chromium; try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
const root = fileURLToPath(new URL('..', import.meta.url)), Q = process.env.Q || 'high'
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-precise-memory-info', '--js-flags=--expose-gc'] }), p = await b.newPage({ viewport: { width: 960, height: 540 } }), net = {}
p.on('response', r => { const u = new URL(r.url()); if (u.protocol !== 'http:') return; const f = u.pathname.endsWith('/') ? u.pathname + 'index.html' : u.pathname, k = f.split('.').pop(); (net[k] ||= [0, 0])[0]++; net[k][1] += statSync(root + f).size })
const t0 = Date.now(); await p.goto('http://localhost:8080/index.html?manual=1&q=' + Q); await p.waitForFunction('window.ready===true', null, { timeout: 90000 }); const load = Date.now() - t0; await p.waitForTimeout(400)
const pairs = [['outlaw', 'ronin'], ['outlaw', 'hunter'], ['outlaw', 'tempest'], ['ronin', 'hunter'], ['ronin', 'tempest'], ['hunter', 'tempest']], out = { cpu: cpus()[0].model, load, bytes: Object.fromEntries(Object.entries(net).map(([k, v]) => [k, { files: v[0], bytes: v[1] }])), fights: [] }
for (const [a, c] of pairs) {
  await p.evaluate(([a, c]) => { fb.go('fight', { ids: [a, c], mode: 'demo' }); fb.drawing = false; for (let i = 0; i < 240; i++) fb.advance(1 / 60) }, [a, c])
  const r = await p.evaluate(() => { const T = []; for (let i = 0; i < 1500; i++) { const t = performance.now(); fb.advance(1 / 60); T.push(performance.now() - t) } T.sort((x, y) => x - y); const q = k => +T[Math.floor(k * (T.length - 1))].toFixed(2); return { mean: +(T.reduce((s, x) => s + x, 0) / T.length).toFixed(2), p50: q(.5), p95: q(.95), p99: q(.99), max: q(1) } })
  const d = []; for (let i = 0; i < 4; i++) d.push(await p.evaluate(() => { fb.drawing = false; for (let i = 0; i < 45; i++) fb.advance(1 / 60); fb.drawing = true; fb.advance(1 / 60); return { ...fb.pipe.sceneInfo } }))
  out.fights.push({ pair: `${a} v ${c}`, ...r, calls: Math.max(...d.map(x => x.calls)), triangles: Math.max(...d.map(x => x.triangles)) }); console.log(JSON.stringify(out.fights.at(-1)))
}
const scene = async (name, n) => { await p.evaluate(([s, n]) => { fb.go(s); fb.drawing = false; for (let i = 0; i < n; i++) fb.advance(1 / 60); fb.drawing = true; fb.advance(1 / 60) }, [name, n]); return p.evaluate(() => ({ ...fb.pipe.sceneInfo })) }
out.scenes = { opening: await scene('opening', 240), menu: await scene('menu', 120), pick: await scene('pick', 120) }
const heap = () => p.evaluate(() => { gc(); gc(); return +(performance.memory.usedJSHeapSize / 1048576).toFixed(1) }), h0 = await heap(); for (let k = 0; k < 6; k++) await p.evaluate(([a, c]) => { fb.go('fight', { ids: [a, c], mode: 'demo' }); fb.drawing = false; for (let i = 0; i < 1500; i++) fb.advance(1 / 60) }, pairs[k]); out.heap = { before: h0, after: await heap() }
out.gpu = await p.evaluate(() => { const m = fb.pipe.renderer.info.memory; let px = 0; const seen = new Set(), add = t => { if (!t?.isTexture || seen.has(t.source.uuid)) return; seen.add(t.source.uuid); const i = t.image; px += (i?.width || 0) * (i?.height || 0) * (i?.depth || 1) }, walk = r => r.traverse(o => { for (const m of [].concat(o.material || [])) { for (const k in m) add(m[k]); for (const k in m.uniforms || {}) add(m.uniforms[k].value) } }); walk(fb.scene); Object.values(fb.assets).forEach(a => walk(a.gltf.scene)); return { geometries: m.geometries, textures: m.textures, materialTexels: px } })
console.log(JSON.stringify({ load, ...out.scenes, heap: out.heap, gpu: out.gpu })); if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify(out, null, 1)); await b.close()
