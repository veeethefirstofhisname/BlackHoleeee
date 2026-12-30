// Binary assets: models and clip packs. Some hosts only hand out text and images beside a page; there the same bytes
// travel as rows of base64 in <file>.json (globalThis.FB_FILES_AS_TEXT = true) and are unpacked here.
export async function bytes(url) {
  const text = globalThis.FB_FILES_AS_TEXT === true, r = await fetch(text ? url + '.json' : url)
  if (!r.ok) throw new Error(`${url}: ${r.status}`)
  if (!text) return r.arrayBuffer()
  const parts = (await r.json()).rows.map(row => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(row); const s = atob(row), a = new Uint8Array(s.length); for (let i = 0; i < a.length; i++) a[i] = s.charCodeAt(i); return a })
  const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); let o = 0
  for (const p of parts) { out.set(p, o); o += p.length }
  return out.buffer
}
