// Static server for local play: node tools/serve.mjs [port]
import http from 'node:http'
import { createReadStream, statSync } from 'node:fs'
import { extname, join, normalize, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const mounts = Object.fromEntries((process.env.FB_MOUNT || '').split(',').filter(Boolean).map(m => m.split('=')))
const port = Number(process.argv[2] || 8080)
const types = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.bin': 'application/octet-stream', '.css': 'text/css', '.woff2': 'font/woff2', '.m4a': 'audio/mp4', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.mp4': 'video/mp4', '.exr': 'application/octet-stream', '.svg': 'image/svg+xml' }

http.createServer((q, r) => {
  let p = decodeURIComponent(new URL(q.url, 'http://x').pathname)
  if (p.endsWith('/')) p += 'index.html'
  const seg = p.split('/')[1]
  const base = mounts[seg] ? resolve(mounts[seg]) : root
  const file = normalize(join(base, mounts[seg] ? p.slice(seg.length + 1) : p))
  if (!file.startsWith(base)) { r.writeHead(403); return r.end() }
  try {
    const s = statSync(file)
    r.writeHead(200, { 'content-type': types[extname(file)] || 'application/octet-stream', 'content-length': s.size, 'cache-control': 'no-store' })
    createReadStream(file).pipe(r)
  } catch { r.writeHead(404); r.end('not found: ' + p) }
}).listen(port, () => console.log('FRAMEBREAK on http://localhost:' + port + '/'))
