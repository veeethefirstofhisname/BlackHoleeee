import { readFileSync, existsSync } from 'node:fs'
import { ClipPack } from '../src/fighter/clips.js'
import { World } from '../src/sim/world.js'
import { IN } from '../src/sim/input.js'
const dir = new URL('../assets/fighters/', import.meta.url)
export const packs = {}
for (const n of ['outlaw', 'ronin', 'hunter', 'tempest']) {
  const f = new URL(n + '.anim.json', dir)
  if (!existsSync(f)) continue
  const b = readFileSync(new URL(n + '.anim.bin', dir))
  packs[n] = new ClipPack(JSON.parse(readFileSync(f)), b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength))
}
export const names = Object.keys(packs)
export { IN, World }
/** A match already in the fight phase, bodies `gap` metres apart. */
export function duel(a, b, gap = 1.3, rules = {}) {
  const w = new World(packs, a, b, { intro: false, ...rules })
  w.phase = 'fight'
  w.fighters[0].x = -gap / 2; w.fighters[1].x = gap / 2
  return w
}
export const idle = (w, n, a = 0, b = 0) => { const ev = []; for (let i = 0; i < n; i++) ev.push(...w.step(a, b)); return ev }
/** 'f+H' style token to bits for player 0 (standing on the left) or 1. */
export function bits(tok, player = 0) {
  let b = 0
  for (const t of tok.split('+')) b |= t === 'f' ? (player ? IN.LEFT : IN.RIGHT) : t === 'b' ? (player ? IN.RIGHT : IN.LEFT) : t === 'd' ? IN.DOWN : t === 'u' ? IN.UP : IN[t]
  return b
}
