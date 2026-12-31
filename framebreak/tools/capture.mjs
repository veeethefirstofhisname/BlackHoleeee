// Frame-exact capture of the running game (not real time): node tools/capture.mjs out.mp4 "<query>" --secs 40 [--fps 60] [--size 1280x720] [--from 0] [--parts 3] [--setup "js"] [--page dev/reel.html] [--silent]
//   --rescore film.mp4 keeps the picture of a finished film and gives it a new soundtrack, without drawing a frame.
//   --join puts finished parts together again without filming. Parts are only deleted once the film exists.
//   Each part is its own browser that fast-forwards without drawing, so parts can run side by side; sound cues are logged and mixed by tools/sound/mixdown.py
import { createRequire } from 'node:module'
import { spawn, spawnSync } from 'node:child_process'
import { writeFileSync, rmSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
const require = createRequire(import.meta.url), here = fileURLToPath(import.meta.url), argv = process.argv.slice(2), opt = (k, d) => { const i = argv.indexOf('--' + k); return i < 0 ? d : argv[i + 1] }
const [out, query] = argv, fps = +opt('fps', 60), [W, H] = opt('size', '1280x720').split('x').map(Number), secs = +opt('secs', 30), from = +opt('from', 0), parts = +opt('parts', 3), part = opt('part', null), setup = opt('setup', ''), page = opt('page', 'index.html'), silent = argv.includes('--silent'), film = opt('rescore', ''), base = resolve(out).replace(/\.mp4$/, '')
if (part === null && film) {
  const r = spawnSync(process.execPath, [here, out, query, ...argv.slice(2), '--part', '0', '--parts', '1'], { stdio: 'inherit' }); if (r.status) process.exit(1); const l = JSON.parse(readFileSync(`${base}.p0.json`)); writeFileSync(base + '.cues.json', JSON.stringify({ secs, ...l }))
  for (const [c, a] of [[process.env.PY || 'python3', [fileURLToPath(new URL('./sound/mixdown.py', import.meta.url)), base + '.cues.json', base + '.wav']], ['ffmpeg', ['-y', '-loglevel', 'error', '-i', film, '-i', base + '.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]]]) if (spawnSync(c, a, { stdio: 'inherit' }).status) process.exit(1)
  for (const e of ['p0.json', 'wav', 'cues.json']) rmSync(`${base}.${e}`, { force: true }); console.log(out, `${secs}s, new sound`); process.exit(0)
}
if (part === null) {
  const t0 = Date.now(), all = Array.from({ length: parts }, (_, i) => i), must = (cmd, args) => { const r = spawnSync(cmd, args, { stdio: 'inherit' }); if (r.status) { console.log(`Error: ${cmd} failed, the parts are kept next to ${out}; fix it and run again with --join`); process.exit(1) } }, ffmpeg = (...a) => must('ffmpeg', ['-y', '-loglevel', 'error', ...a])
  if (!argv.includes('--join')) { const ok = await Promise.all(all.map(i => new Promise(r => spawn(process.execPath, [here, ...argv, '--part', String(i)], { stdio: 'inherit' }).on('exit', r)))); if (ok.some(c => c !== 0)) process.exit(1) }
  writeFileSync(base + '.txt', all.map(i => `file '${base}.p${i}.mp4'`).join('\n')); ffmpeg('-f', 'concat', '-safe', '0', '-i', base + '.txt', '-c', 'copy', base + '.v.mp4')
  if (silent) ffmpeg('-i', base + '.v.mp4', '-c', 'copy', '-movflags', '+faststart', out)
  else {
    const log = all.map(i => JSON.parse(readFileSync(`${base}.p${i}.json`))); writeFileSync(base + '.cues.json', JSON.stringify({ secs, state: log[0].state, cues: log.flatMap(l => l.cues) }))
    must(process.env.PY || 'python3', [fileURLToPath(new URL('./sound/mixdown.py', import.meta.url)), base + '.cues.json', base + '.wav'])
    ffmpeg('-i', base + '.v.mp4', '-i', base + '.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out)
  }
  for (const i of all) for (const e of ['mp4', 'json']) rmSync(`${base}.p${i}.${e}`, { force: true }); for (const e of ['txt', 'v.mp4', 'wav', 'cues.json']) rmSync(`${base}.${e}`, { force: true })
  console.log(out, `${secs}s @${fps}`, `${((Date.now() - t0) / 60000).toFixed(1)} min`); process.exit(0)
}
let chromium; try { ({ chromium } = require('playwright')) } catch { ({ chromium } = require('/usr/local/lib/node_modules/playwright')) }
const N = Math.round(secs * fps), a = Math.floor(N * part / parts), z = Math.floor(N * (+part + 1) / parts), b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await b.newPage({ viewport: { width: W, height: H } })
p.on('pageerror', e => { console.log('PAGEERROR', e.message); process.exitCode = 1 })
await p.addInitScript(() => { let s = 1234567; Math.random = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 } })
await p.goto(`http://localhost:${process.env.PORT || 8080}/${page}?manual=1&${query}`); await p.waitForFunction('window.ready===true', null, { timeout: 120000 })
const head = await p.evaluate(([setup, skip, fps]) => { document.getElementById('load')?.remove(); document.head.insertAdjacentHTML('beforeend', '<style>*{transition:none!important;animation:none!important}</style>'); window.cues = []; window.clock = 0; window.st = { amb: null, mus: null }; fb.audio.tap = (k, n, o) => { cues.push([+clock.toFixed(4), k, n, o]); if (k === 'amb' || k === 'mus') st[k] = [n, o] }; window.fly = n => { fb.drawing = false; for (let i = 0; i < n; i++) fb.advance(1 / fps) }; if (setup) new Function(setup)(); fly(skip); st.sting = fb.audio.cueing?.[0] ? [fb.audio.cueing[0], { gain: fb.audio.cueing[1] }] : null; for (const k of ['amb', 'mus']) if (!st[k]) { const w = fb.audio[k === 'amb' ? 'wantAmb' : 'wantMus']; if (w) st[k] = [w[0], { gain: w[1], fade: w[2] }] } const s = structuredClone(st); cues.length = 0; return s }, [setup, Math.round(from * fps), fps])
await p.evaluate(([n, fps]) => { fb.drawing = false; for (let i = 0; i < n; i++) { window.clock = i / fps; fb.advance(1 / fps) } window.cues.length = 0 }, [Math.max(0, a - 2), fps])
if (a > 1) await p.evaluate(([n, fps]) => { for (let i = n - 2; i < n; i++) { window.clock = i / fps; fb.drawing = true; fb.advance(1 / fps) } window.cues.length = 0 }, [a, fps])
if (film) { await p.evaluate(([n, fps]) => { fb.drawing = false; for (let i = 0; i < n; i++) { window.clock = i / fps; fb.advance(1 / fps) } }, [z, fps]); writeFileSync(`${base}.p0.json`, JSON.stringify({ state: head, cues: await p.evaluate('cues') })); await b.close(); process.exit(process.exitCode || 0) }
const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', String(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', opt('crf', '18'), '-pix_fmt', 'yuv420p', '-r', String(fps), `${base}.p${part}.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] }), t0 = Date.now()
for (let i = a; i < z; i++) { await p.evaluate(([i, fps]) => { window.clock = i / fps; fb.drawing = true; fb.advance(1 / fps) }, [i, fps]); const j = await p.screenshot({ type: 'jpeg', quality: 94, timeout: 300000 }); if (!ff.stdin.write(j)) await new Promise(r => ff.stdin.once('drain', r)); if ((i - a) % 300 === 299) console.log(`part ${part}: ${i - a + 1}/${z - a} ${((Date.now() - t0) / (i - a + 1)).toFixed(0)} ms/frame`) }
ff.stdin.end(); await new Promise(r => ff.on('exit', r)); writeFileSync(`${base}.p${part}.json`, JSON.stringify({ state: head, cues: await p.evaluate('cues') })); await b.close()
