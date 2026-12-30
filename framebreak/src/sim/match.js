// A match couples the world with its controllers and records inputs, so any fight can be replayed exactly.
import { World } from './world.js'
import { Brain, Dummy } from './ai.js'

export class Match {
  /** sides: [{ id, cpu?: level, dummy?: mode }] */
  constructor(packs, sides, rules = {}) {
    this.packs = packs; this.sides = sides; this.rules = { seed: 1, ...rules }
    this.world = new World(packs, sides[0].id, sides[1].id, this.rules)
    this.brains = sides.map((s, i) => s.cpu ? new Brain(i, s.cpu, this.rules.seed * 31 + i * 17 + 3) : s.dummy ? new Dummy(i, s.dummy) : null)
    this.log = [[], []]                       // run-length encoded [bits, ticks]
    this.ticks = 0
  }
  step(human = [0, 0]) {
    const w = this.world, bits = this.brains.map((b, i) => (b ? b.step(w) : human[i]) | 0)
    for (let i = 0; i < 2; i++) { const l = this.log[i], n = l.length; if (n && l[n - 1][0] === bits[i]) l[n - 1][1]++; else l.push([bits[i], 1]) }
    this.ticks++
    return w.step(bits[0], bits[1])
  }
  record() { return { v: 1, sides: this.sides.map(s => s.id), rules: this.rules, ticks: this.ticks, log: this.log.map(l => l.map(q => [...q])), hash: this.world.hash() } }
}

export class Replay {
  constructor(packs, rec) { this.packs = packs; this.rec = rec; this.restart() }
  restart() { this.world = new World(this.packs, this.rec.sides[0], this.rec.sides[1], this.rec.rules); this.t = 0; this.pos = [[0, 0], [0, 0]] }
  get done() { return this.t >= this.rec.ticks }
  read(i) { const l = this.rec.log[i], p = this.pos[i]; if (p[0] >= l.length) return 0; const b = l[p[0]][0]; if (++p[1] >= l[p[0]][1]) { p[0]++; p[1] = 0 } return b }
  step() { if (this.done) return []; this.t++; return this.world.step(this.read(0), this.read(1)) }
  verify() { while (!this.done) this.step(); return this.world.hash() === this.rec.hash }
}
