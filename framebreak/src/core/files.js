/** Raw bytes of a model or clip pack. Says which file failed, so the loading screen can explain. */
export async function bytes(url) {
  const r = await fetch(url)
  if (!r.ok) throw new Error(`${url}: ${r.status}`)
  return r.arrayBuffer()
}
