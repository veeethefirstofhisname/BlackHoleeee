// Opens the game in headless Chromium on the software GPU and waits until it is ready.
import { createRequire } from 'node:module'; import { serve } from './serve.mjs';
import fs from 'node:fs';
const require = createRequire('/opt/node22/lib/node_modules/'); const { chromium } = require('playwright');
// The machine has four cores and no graphics card: at most three test browsers run at once, the rest wait their turn.
const SLOTS = 3, DIR = '/tmp/claude-0/s/347841165800/scratchpad/slots';
async function slot() { fs.mkdirSync(DIR, { recursive: true }); for (let n = 0; ; n++) { for (let i = 0; i < SLOTS; i++) { const f = `${DIR}/${i}`; try { fs.writeFileSync(f, String(process.pid), { flag: 'wx' }); const free = () => { try { fs.unlinkSync(f); } catch {} }; process.on('exit', free); for (const s of ['SIGINT', 'SIGTERM']) process.on(s, () => process.exit(1)); return free; } catch { try { process.kill(+fs.readFileSync(f, 'utf8'), 0); } catch (e) { if (e.code === 'ESRCH') try { fs.unlinkSync(f); } catch {} } } } if (n === 40) console.log('waiting for a free test browser ...'); await new Promise((r) => setTimeout(r, 250)); } }
export async function open({ w = 960, h = 540, query = '', post = null, page: file = 'index.html', wait = 'window.tempestReady', timeout = 180000 } = {}) {
  const free = await slot(), srv = await serve(0, post), browser = await chromium.launch({ args: ['--enable-unsafe-webgpu', '--use-webgpu-adapter=swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] }), page = await browser.newPage({ viewport: { width: Math.min(w, 1920), height: Math.min(h, 1080) } }), log = [];
  page.on('console', (m) => { const t = m.text(); log.push(t); if (m.type() === 'error' || m.type() === 'warning' || process.env.VERBOSE) console.log(`[${m.type()}] ${t.slice(0, 1600)}`); }); page.on('pageerror', (e) => { log.push(e.message); console.log('[page error]', e.stack?.slice(0, 1200)); });
  await page.goto(`http://127.0.0.1:${srv.port}/${file}?manual=1&w=${w}&h=${h}&${query}`); await page.waitForFunction(`${wait} || window.tempestError`, null, { timeout });
  const err = await page.evaluate(() => window.tempestError); if (err) console.log('START-UP FAILED\n' + err);
  return { page, log, port: srv.port, failed: !!err, async close() { await browser.close(); srv.close(); free(); } };
}
