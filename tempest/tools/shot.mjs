// Still pictures of the game. node tools/shot.mjs hero [helm ...] [--w 960 --h 540] [--t 3] [--frames 1] [--out dir] [--q "simple=sea&off=hands"] [--side]
// --t seconds simulated first; --frames how many frames are drawn before the picture (temporal effects need 8 or more); --side puts the reference next to it.
import fs from 'node:fs'; import path from 'node:path'; import { execFileSync } from 'node:child_process'; import { fileURLToPath } from 'node:url'; import { open } from './browser.mjs';
const A = process.argv.slice(2), opt = (n, d) => { const i = A.indexOf('--' + n); return i < 0 ? d : A[i + 1]; }, names = A.filter((a, i) => !a.startsWith('--') && !(i && A[i - 1].startsWith('--') && A[i - 1] !== '--side'));
const w = +opt('w', 960), h = +opt('h', 540), t = +opt('t', 2), frames = +opt('frames', 1), out = opt('out', '/tmp/claude-0/s/347841165800/scratchpad/shots'), root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'); fs.mkdirSync(out, { recursive: true });
for (const name of names.length ? names : ['hero']) {
  const t0 = Date.now(), g = await open({ w, h, query: `shot=${name}&${opt('q', '')}` }); if (g.failed) { await g.close(); process.exitCode = 1; continue; } const t1 = Date.now();
  const png = await g.page.evaluate(async ([t, n]) => { await tempest.run(t, 30, n - 1); return tempest.png(1 / 30); }, [t, frames]), f = path.join(out, name + '.png'); fs.writeFileSync(f, Buffer.from(png, 'base64'));
  const errs = await g.page.evaluate(() => tempest.errors.length); await g.close();
  if (A.includes('--side')) { const src = fs.readFileSync(path.join(root, 'src/shots.js'), 'utf8'), ref = src.match(new RegExp(`\\b${name}: \\{ ref: '([^']+)'`))?.[1]; if (ref) execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(root, 'docs/refs', ref + '.jpg'), '-i', f, '-filter_complex', `[0]scale=${w}:${h}[a];[a][1]hstack`, path.join(out, name + '-side.jpg')]); }
  console.log(`${f}  start ${((t1 - t0) / 1000).toFixed(1)} s, run and draw ${((Date.now() - t1) / 1000).toFixed(1)} s${errs ? `, ${errs} GPU ERRORS` : ''}`);
}
