import test from 'node:test'
import assert from 'node:assert/strict'
import { packs, names, duel, idle, bits, IN, World } from './util.js'
import { runCombo } from './combos.js'
import { RULES, FIGHTERS } from '../src/sim/moves/index.js'

const pairs = names.flatMap((a, i) => names.slice(i + 1).map(b => [a, b]))
const HIT = new Set(['hit', 'launch', 'superhit'])
const mash = seed => { let s = seed; return () => { s = Math.imul(s ^ (s >>> 15), 2246822519) + 0x9E3779B9 | 0; return (s >>> 0) / 4294967296 } }
/** Random but human-shaped input: holds directions, taps buttons. */
function player(seed) {
  const r = mash(seed); let hold = 0, dir = 0, btn = 0, bt = 0
  return () => {
    if (--hold <= 0) { hold = 4 + r() * 30 | 0; dir = [0, IN.LEFT, IN.RIGHT, IN.RIGHT, IN.LEFT, IN.DOWN, IN.UP, IN.G, IN.G | IN.DOWN][r() * 9 | 0] }
    if (--bt <= 0) { btn = r() < .55 ? [IN.L, IN.H, IN.S, IN.J, IN.D, IN.L | IN.G, IN.H | IN.S, IN.G | IN.S][r() * 8 | 0] : 0; bt = 3 + r() * 14 | 0 }
    return dir | (bt > 2 ? btn : 0)
  }
}

test('roster: four fighters, 20+ clips each, every move and command resolves to real data', () => {
  assert.deepEqual(names, ['outlaw', 'ronin', 'hunter', 'tempest'])
  for (const n of names) {
    const d = FIGHTERS[n], p = packs[n]
    assert.ok(Object.keys(p.clips).length >= 40, n)
    for (const [id, m] of Object.entries(d.moves)) {
      const c = p.get(m.clip)
      for (const h of m.hits) { assert.ok(h.at[1] <= c.frames, `${n}.${id} active past the clip`); for (const q of h.pts) assert.ok(q in p.index, `${n}.${id} strike point ${q}`) }
      if (m.next) assert.ok(d.moves[m.next])
      for (const t of m.cancel?.into || []) assert.ok(t === 'jump' || d.moves[t], `${n}.${id} -> ${t}`)
    }
    for (const c of d.commands) assert.ok(d.moves[c.move], `${n} command ${c.move}`)
    assert.ok(d.combos.length >= 3)
  }
})

test('start-up targets: lights 5-8, heavies 12-20, specials 10-24 frames', () => {
  for (const n of names) {
    const m = FIGHTERS[n].moves, s = k => m[k].hits[0].at[0]
    assert.ok(s('light_1') >= 5 && s('light_1') <= 8, n)
    assert.ok(s('heavy') >= 12 && s('heavy') <= 20, n)
    assert.ok(s('launcher') >= 12 && s('launcher') <= 20, n)
    const sp = m.special.hits[0]?.at[0] ?? m.special.spawn[0].at
    assert.ok(sp >= 10 && sp <= 24, n)
  }
})

for (const [a, b] of pairs) test(`matchup ${a} vs ${b}: grounded normals connect both ways, block and whiff behave`, () => {
  for (const [x, y] of [[a, b], [b, a]]) {
    for (const id of ['light_1', 'light_2', 'heavy', 'launcher', 'sweep', 'low']) {
      let w = duel(x, y, 1.15); w.fighters[0].start(id, { free: true })
      let e = idle(w, 70).find(e => HIT.has(e.t))
      assert.ok(e, `${x}.${id} misses ${y} at close range`)
      assert.ok(e.tick >= w.fighters[0].def.moves[id].hits[0].at[0], 'never before start-up')
      w = duel(x, y, 3.4); w.fighters[0].start(id, { free: true })
      assert.ok(!idle(w, 70).some(e => HIT.has(e.t)), `${x}.${id} reaches across the stage`)
      const lvl = FIGHTERS[x].moves[id].hits[0].level
      w = duel(x, y, 1.15); idle(w, 24, 0, IN.G | (lvl === 'low' ? IN.DOWN : 0)); w.fighters[0].start(id, { free: true })
      const ev = idle(w, 40, 0, IN.G | (lvl === 'low' ? IN.DOWN : 0))
      assert.ok(ev.some(e => e.t === 'block' || e.t === 'guardbreak'), `${x}.${id} (${lvl}) should be blockable`)
    }
  }
})

for (const a of names) test(`combos: every listed ${a} route links on every opponent`, () => {
  for (const c of FIGHTERS[a].combos) for (const b of names) {
    if (a === b) continue
    const r = runCombo(a, b, c)
    assert.equal(r.pressed, c.seq.length, `${a} ${c.name} vs ${b}: input ${r.pressed} not reached`)
    assert.ok(!r.dropped, `${a} ${c.name} vs ${b}: drops (${r.log})`)
    assert.ok(r.hits >= Math.min(3, c.seq.filter(s => s !== 'J').length), `${a} ${c.name} vs ${b}: ${r.hits} hits (${r.log})`)
  }
})

test('levels: overheads beat crouch-guard, lows beat standing guard', () => {
  let w = duel('ronin', 'outlaw', 1.15); idle(w, 24, 0, IN.G | IN.DOWN); w.fighters[0].start('heavy', { free: true })
  assert.ok(idle(w, 40, 0, IN.G | IN.DOWN).some(e => HIT.has(e.t)))
  w = duel('ronin', 'outlaw', 1.15); idle(w, 24, 0, IN.G); w.fighters[0].start('sweep', { free: true })
  assert.ok(idle(w, 40, 0, IN.G).some(e => HIT.has(e.t)))
})

test('parry: a late guard tap staggers the attacker, holding guard does not', () => {
  const w = duel('outlaw', 'ronin', 1.15); w.fighters[0].start('heavy', { free: true })
  let ev = idle(w, 11); ev.push(...idle(w, 10, 0, IN.G))
  assert.ok(ev.some(e => e.t === 'parry')); assert.equal(w.fighters[0].state, 'stagger')
  const v = duel('outlaw', 'ronin', 1.15); idle(v, 20, 0, IN.G); v.fighters[0].start('heavy', { free: true })
  assert.ok(!idle(v, 30, 0, IN.G).some(e => e.t === 'parry'))
})

test('throws: beat guard, can be escaped in time, never grab an airborne body', () => {
  for (const a of names) {
    let w = duel(a, 'ronin' === a ? 'outlaw' : 'ronin', .95); idle(w, 20, 0, IN.G)
    let ev = [...idle(w, 3, IN.L | IN.G, IN.G), ...idle(w, 110, 0, 0)]
    assert.ok(ev.some(e => e.t === 'grab') && ev.some(e => e.t === 'release'), a)
    assert.ok(w.fighters[1].hp < RULES.hp)
    w = duel(a, 'ronin' === a ? 'outlaw' : 'ronin', .95); ev = idle(w, 3, IN.L | IN.G)
    for (let i = 0; i < 30; i++) { const s = w.step(0, w.fighters[1].state === 'grabbed' ? IN.L | IN.G : 0); ev.push(...s) }
    assert.ok(ev.some(e => e.t === 'escape'), a + ' throw escape'); assert.equal(w.fighters[1].hp, RULES.hp)
    w = duel(a, 'hunter' === a ? 'ronin' : 'hunter', .95); idle(w, 9, 0, IN.J); ev = idle(w, 20, IN.L | IN.G)
    assert.ok(!ev.some(e => e.t === 'grab'))
  }
})

test('supers: paired animation only after a clean hit; guard and whiff never start it', () => {
  for (const a of names) {
    const b = a === 'ronin' ? 'outlaw' : 'ronin'
    let w = duel(a, b, 1.6); w.meter[0] = 100
    let ev = [...idle(w, 3, IN.H | IN.S), ...idle(w, 260)]
    assert.ok(ev.some(e => e.t === 'super'), a + ' super on hit'); assert.equal(w.meter[0] < 100, true)
    const n = FIGHTERS[a].moves.super.paired.hits.length
    assert.equal(ev.filter(e => e.t === 'superhit').length, n, a + ' super hits exactly once per marker')
    w = duel(a, b, 1.6); w.meter[0] = 100; idle(w, 20, 0, IN.G)
    ev = [...idle(w, 3, IN.H | IN.S, IN.G), ...idle(w, 90, 0, IN.G)]
    assert.ok(!ev.some(e => e.t === 'super') && ev.some(e => e.t === 'block' || e.t === 'guardbreak'), a + ' super on block')
    w = duel(a, b, 5.5); w.meter[0] = 100; ev = [...idle(w, 3, IN.H | IN.S), ...idle(w, 90)]
    assert.ok(!ev.some(e => e.t === 'super'), a + ' super on whiff')
    w = duel(a, b, 1.6); w.meter[0] = 99; ev = [...idle(w, 3, IN.H | IN.S), ...idle(w, 60)]
    assert.ok(!ev.some(e => e.t === 'move' && e.id === 'super_start'), 'needs a full meter')
  }
})

test('simultaneous hits trade', () => {
  const w = duel('outlaw', 'outlaw' in packs ? 'tempest' : 'tempest', 1.1)
  w.fighters[0].start('light_1', { free: true }); w.fighters[1].start('light_1', { free: true })
  const h = idle(w, 12).filter(e => HIT.has(e.t))
  assert.equal(new Set(h.map(e => e.a)).size, 2); assert.equal(h[0].tick, h[1].tick)
})

test('ring-out: knockback past the open rim loses the round; walls bounce instead', () => {
  let w = duel('outlaw', 'tempest'); const [A, B] = w.fighters
  A.x = RULES.ring - 1.25; B.x = RULES.ring - .15; A.yaw = Math.PI / 2; A.start('heavy', { free: true })
  let ev = idle(w, 90); assert.ok(ev.some(e => e.t === 'ringout')); assert.equal(w.winner, 0)
  w = duel('outlaw', 'tempest'); const [C, D] = w.fighters
  C.x = 0; C.z = 1.25 - RULES.ring; D.x = 0; D.z = .2 - RULES.ring; C.yaw = Math.PI; D.yaw = 0; C.start('heavy', { free: true })
  ev = idle(w, 60); assert.ok(ev.some(e => e.t === 'wall') && !ev.some(e => e.t === 'ringout'))
})

test('walking, dashing and attacking never leave the ring on their own', () => {
  for (const n of names) for (const mv of [IN.LEFT, IN.LEFT | IN.D, IN.UP]) {
    const w = duel(n, n === 'ronin' ? 'hunter' : 'ronin', 3)
    for (let i = 0; i < 400; i++) { w.step(mv & IN.D && i % 26 ? mv & ~IN.D : mv, 0); assert.ok(Math.hypot(w.fighters[0].x, w.fighters[0].z) <= RULES.ring + .01) }
    assert.notEqual(w.phase, 'ko')
  }
})

for (const a of names) test(`100 repeated attacks with ${a}: no stuck state, no infinite, no drift`, () => {
  for (const id of ['L', 'H', 'S', 'd+H', 'f+H']) {
    const b = a === 'ronin' ? 'outlaw' : 'ronin', w = duel(a, b, 1.2, { training: true, infinite: true })
    w.phase = 'fight'
    let n = 0, max = 0
    for (let t = 0; t < 9000 && n < 100; t++) {
      const free = w.fighters[0].state === 'idle'
      for (const e of w.step(free && t % 4 < 2 ? bits(id) : 0, 0)) { if (e.t === 'move' && e.who === 0) n++; if (e.combo) max = Math.max(max, e.combo) }
      for (const f of w.fighters) for (const v of [f.x, f.y, f.z, f.yaw, f.hp]) assert.ok(Number.isFinite(v))
    }
    assert.ok(n >= 60, `${a} ${id}: only ${n} attacks`); assert.ok(max <= 8, `${a} ${id}: ${max}-hit loop`)
  }
})

test('no infinites: 24 random pressure strings per matchup stay under twelve juggle hits and end', () => {
  for (const [a, b] of pairs) for (let s = 1; s <= 24; s++) {
    const w = duel(a, b, 1.2), r = mash(s * 7919); let max = 0, len = 0, longest = 0
    for (let t = 0; t < 900 && w.phase === 'fight'; t++) {
      const btn = r() < .3 ? [IN.L, IN.H, IN.S, IN.J, IN.RIGHT | IN.H, IN.DOWN | IN.L, IN.LEFT | IN.H][r() * 7 | 0] : IN.RIGHT
      for (const e of w.step(btn, 0)) if (HIT.has(e.t) && e.t !== 'superhit') max = Math.max(max, e.combo)
      len = ['hit', 'launch', 'stagger', 'grabbed'].includes(w.fighters[1].state) ? len + 1 : 0; longest = Math.max(longest, len)
    }
    assert.ok(max <= 12, `${a} v ${b} seed ${s}: ${max} hits`); assert.ok(longest < 420, `${a} v ${b} seed ${s}: ${longest} ticks without control`)
  }
})

test('Hunter: the rocket fist leaves, returns, and the arm is unusable meanwhile', () => {
  const w = duel('hunter', 'ronin', 4.6), A = w.fighters[0]
  let ev = [...idle(w, 2, IN.S), ...idle(w, 20)]; assert.ok(ev.some(e => e.t === 'cast' && e.kind === 'fist')); assert.ok(A.arm > 0)
  ev = idle(w, 140); assert.ok(ev.some(e => e.t === 'catch')); assert.equal(A.arm, 0)
})
test('Hunter: armour plates break in order as damage lands', () => {
  const w = duel('ronin', 'hunter', 1.2), seen = []
  for (let i = 0; i < 1800 && w.phase === 'fight'; i++) for (const e of w.step(w.fighters[0].state === 'idle' && w.fighters[1].state === 'idle' ? IN.H : IN.RIGHT, 0)) if (e.t === 'plate') seen.push(e.stage)
  assert.ok(seen.length >= 3); assert.deepEqual(seen, [...seen].sort())
})
test('Tempest: water is conserved, what leaves the body comes back', () => {
  const w = duel('tempest', 'outlaw', 3), A = w.fighters[0], r = player(5)
  for (let i = 0; i < 3000 && w.phase === 'fight'; i++) { w.step(r(), 0); assert.ok(Math.abs(A.res + A.out - 100) < 1e-6, `tick ${i}: ${A.res} + ${A.out}`) }
})
test('Outlaw: absorbing a strike stores spring energy and answers it', () => {
  const w = duel('outlaw', 'ronin', 1.2), [A, B] = w.fighters
  A.start('counter', { free: true }); idle(w, 3); B.start('light_1', { free: true })
  const ev = idle(w, 40); assert.ok(ev.some(e => e.t === 'absorb')); assert.ok(ev.some(e => e.move === 'counter_hit'))
})
test('Ronin: the drawn shield stops projectiles and strikes, then stretches', () => {
  const w = duel('ronin', 'outlaw', 1.3), [A, B] = w.fighters
  A.start('counter', { free: true }); idle(w, 14); B.start('light_1', { free: true })
  let ev = idle(w, 12); assert.ok(ev.some(e => e.t === 'shield')); assert.equal(A.hp, RULES.hp)
  ev = idle(w, 30, IN.H); assert.ok(ev.some(e => e.move === 'counter_hit'))
})

test('rounds: first to two, health resets, rematch starts clean', () => {
  const w = duel('outlaw', 'ronin', 1.2)
  let rounds = 0, over = false
  for (let i = 0; i < 9000 && !over; i++) { const f = w.fighters[0]; for (const e of w.step(f.state === 'idle' ? (f.dist() > 1.2 ? IN.RIGHT : IN.H) : 0, 0)) { if (e.t === 'round') rounds++; if (e.t === 'match') over = true } }
  assert.ok(over); assert.equal(w.winner, 0); assert.equal(w.fighters[0].wins, 2)
  w.rematch(); assert.equal(w.round, 1); assert.deepEqual(w.fighters.map(f => [f.hp, f.wins]), [[1000, 0], [1000, 0]]); assert.equal(w.phase, 'ready')
})

test('determinism: the same inputs reproduce the same match tick for tick', () => {
  for (const [a, b] of pairs) {
    const run = () => { const w = new World(packs, a, b), p = player(11), q = player(23), h = []; for (let i = 0; i < 2400; i++) { w.step(p(), q()); if (i % 60 === 0) h.push(w.hash()) } return h }
    assert.deepEqual(run(), run())
  }
})

test('fuzz: 12 random matches stay finite, on stage, and always finish or continue', () => {
  let ko = 0
  for (let s = 1; s <= 12; s++) {
    const [a, b] = pairs[s % pairs.length], w = new World(packs, a, b), p = player(s * 101), q = player(s * 977)
    for (let i = 0; i < 4000 && w.phase !== 'over'; i++) {
      for (const e of w.step(p(), q())) if (e.t === 'ko') ko++
      for (const f of w.fighters) { assert.ok([f.x, f.y, f.z, f.vx, f.vy, f.vz].every(Number.isFinite)); assert.ok(f.y > -1.3 && f.y < 6); assert.ok(Math.hypot(f.x, f.z) < 9) }
      assert.ok(w.projectiles.length < 8)
    }
  }
  assert.ok(ko > 5)
})

test('a winner knocked down on the final blow stands up, poses and the match still ends', () => {
  const w = duel('outlaw', 'ronin', 1.2), [A, B] = w.fighters
  A.state = 'down'; A.play('down'); B.wins = 0; A.wins = 1; B.hp = 0; B.koed = true; w.finish('ko')
  const ev = idle(w, 900); assert.equal(w.phase, 'over'); assert.ok(ev.some(e => e.t === 'pose' && e.who === 0)); assert.equal(w.winner, 0)
})

test('a fighter knocked out of the ring lands on the workshop floor and lies there', () => {
  const w = duel('outlaw', 'ronin', 1.2), B = w.fighters[1]; B.x = RULES.ring + .1; B.z = 0; B.state = 'launch'; B.play('launched'); B.vx = 5; B.vy = 3; B.y = .3
  idle(w, 150); assert.equal(B.state, 'ringout'); assert.equal(B.y, RULES.drop); assert.equal(B.clipName, 'knockdown'); assert.ok(B.point('chest')[1] < RULES.drop + .45, `chest ${B.point('chest')[1].toFixed(2)}`)
})
