// Smaller textures for phones and the lower settings. Runs once while loading, before anything reaches the GPU.
const shrink = async (src, limit) => {
  const i = src.data, w = i?.width, h = i?.height; if (!w || Math.max(w, h) <= limit) return
  const k = limit / Math.max(w, h); src.data = await createImageBitmap(i, { resizeWidth: Math.round(w * k), resizeHeight: Math.round(h * k), resizeQuality: 'medium', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }); i.close?.(); src.needsUpdate = true
}
/** things: textures or glTF scenes. Colour keeps more detail than bumps and roughness. Textures that share an image shrink together. */
export async function lean(things, colour, rest) {
  const all = new Map(), add = (t, l) => { if (t?.isTexture) all.set(t.source, Math.max(l, all.get(t.source) || 0)) }
  for (const q of things) { if (q?.isTexture) add(q, colour); else q?.traverse?.(o => { for (const m of [].concat(o.material || [])) for (const k in m) add(m[k], /^(map|emissiveMap)$/.test(k) ? colour : rest) }) }
  await Promise.all([...all].map(([s, l]) => shrink(s, l)))
}
