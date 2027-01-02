// Small static web server for playing and testing. node tools/serve.mjs [port]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.wgsl': 'text/plain', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.bin': 'application/octet-stream', '.css': 'text/css', '.mp4': 'video/mp4', '.svg': 'image/svg+xml' };
/** Serves the game folder; `post(url, buffer)` receives uploads (used by the film tool). Port 0 picks a free one. */
export function serve(port = 0, post = null) {
  return new Promise((done) => { const s = http.createServer((q, r) => {
    if (q.method === 'POST' && post) { const c = []; q.on('data', (d) => c.push(d)); q.on('end', async () => { try { await post(q.url, Buffer.concat(c)); r.writeHead(204).end(); } catch (e) { r.writeHead(500).end(String(e)); } }); return; }
    const f = path.join(ROOT, decodeURIComponent(new URL(q.url, 'http://x').pathname)); if (!f.startsWith(ROOT)) return r.writeHead(403).end(); const file = fs.existsSync(f) && fs.statSync(f).isDirectory() ? path.join(f, 'index.html') : f;
    fs.readFile(file, (e, b) => { if (e) return r.writeHead(404).end('not found'); r.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] ?? 'application/octet-stream', 'Cache-Control': 'no-store' }).end(b); });
  }); s.listen(port, '127.0.0.1', () => done({ port: s.address().port, close: () => s.close() })); });
}
if (import.meta.url === pathToFileURL(process.argv[1]).href) { const { port } = await serve(+(process.argv[2] ?? 8080)); console.log(`Tempest: http://localhost:${port}/`); }
