// Makes assets/blue128.bin: four independent channels of 128 x 128 blue noise by void-and-cluster (Ulichney 1993). node tools/blue-noise.mjs
import fs from 'node:fs'; const N = 128, S = 1.9, R = 7, out = new Uint8Array(N * N * 4), K = []; for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++) K.push([x, y, Math.exp(-(x * x + y * y) / (2 * S * S))]);
let seed = 7; const rnd = () => { seed = Math.imul(seed ^ (seed >>> 15), 0x2c1b3c6d) + 0x9e3779b9 | 0; return ((seed ^ (seed >>> 13)) >>> 0) / 4294967296; };
for (let c = 0; c < 4; c++) {
  const on = new Uint8Array(N * N), e = new Float64Array(N * N), add = (i, s) => { const x = i % N, y = (i / N) | 0; on[i] = s > 0 ? 1 : 0; for (const [dx, dy, w] of K) e[((y + dy + N) % N) * N + ((x + dx + N) % N)] += s * w; }, tight = () => { let b = -1, v = -1; for (let i = 0; i < N * N; i++) if (on[i] && e[i] > v) { v = e[i]; b = i; } return b; }, hole = () => { let b = -1, v = 1e9; for (let i = 0; i < N * N; i++) if (!on[i] && e[i] < v) { v = e[i]; b = i; } return b; };
  const n0 = Math.floor(N * N / 10); for (let k = 0; k < n0;) { const i = Math.floor(rnd() * N * N); if (!on[i]) { add(i, 1); k++; } } for (let k = 0; k < 4000; k++) { const a = tight(); add(a, -1); const b = hole(); add(b, 1); if (a === b) break; }
  const rank = new Int32Array(N * N), on0 = on.slice(), e0 = e.slice(); for (let r = n0 - 1; r >= 0; r--) { const i = tight(); rank[i] = r; add(i, -1); } on.set(on0); e.set(e0); for (let r = n0; r < N * N; r++) { const i = hole(); rank[i] = r; add(i, 1); }
  for (let i = 0; i < N * N; i++) out[i * 4 + c] = Math.floor((rank[i] * 256) / (N * N));
}
fs.mkdirSync(new URL('../assets/', import.meta.url), { recursive: true }); fs.writeFileSync(new URL('../assets/blue128.bin', import.meta.url), out); console.log('wrote', out.length, 'bytes');
