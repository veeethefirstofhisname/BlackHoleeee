import test from 'node:test'
import assert from 'node:assert/strict'
import { packs, names } from './util.js'
import { Match, Replay } from '../src/sim/match.js'

const pairs = names.flatMap((a, i) => names.slice(i + 1).map(b => [a, b]))
function play(a, b, la, lb, seed, cap = 60 * 200) {
  const m = new Match(packs, [{ id: a, cpu: la }, { id: b, cpu: lb }], { seed })
  const s = { hits: [0, 0], blocks: 0, max: 0, throws: 0, supers: 0, parry: 0, ring: 0, moves: new Set() }
  for (let i = 0; i < cap && m.world.phase !== 'over'; i++) for (const e of m.step()) {
    if (e.t === 'hit' || e.t === 'launch') { s.hits[e.a]++; s.max = Math.max(s.max, e.combo) } else if (e.t === 'block') s.blocks++; else if (e.t === 'grab') s.throws++; else if (e.t === 'super') s.supers++; else if (e.t === 'parry') s.parry++; else if (e.t === 'ringout') s.ring++; else if (e.t === 'move') s.moves.add(e.id)
  }
  return { m, s }
}
for (const [a, b] of pairs) test(`CPU ${a} vs ${b}: full matches finish, both sides fight, guard and combo`, () => {
  let blocks = 0, best = 0, moves = new Set(), hits = [0, 0]
  for (const seed of [1, 2, 3]) {
    const { m, s } = play(a, b, 'normal', 'normal', seed)
    assert.equal(m.world.phase, 'over', `seed ${seed} never ended`)
    blocks += s.blocks; best = Math.max(best, s.max); hits[0] += s.hits[0]; hits[1] += s.hits[1]; s.moves.forEach(x => moves.add(x))
  }
  assert.ok(hits[0] > 12 && hits[1] > 12, `one-sided: ${hits}`); assert.ok(blocks > 2, `blocks ${blocks}`); assert.ok(best >= 3, `best combo ${best}`); assert.ok(moves.size >= 9, `variety ${moves.size}`)
})
test('difficulty matters: hard beats easy clearly more often than not', () => {
  let w = 0, n = 0
  for (const [a, b] of pairs) for (const seed of [4, 9]) for (const flip of [0, 1]) { const { m } = play(a, b, flip ? 'easy' : 'hard', flip ? 'hard' : 'easy', seed); if (m.world.winner !== null) { n++; if (m.world.winner === flip) w++ } }
  assert.ok(w / n > .7, `${w}/${n}`)
})
test('replay: a recorded match re-simulates to the identical final state', () => {
  for (const [a, b] of pairs) { const { m } = play(a, b, 'hard', 'normal', 21); const r = new Replay(packs, JSON.parse(JSON.stringify(m.record()))); assert.ok(r.verify(), `${a} v ${b}`); assert.equal(r.world.winner, m.world.winner) }
})
