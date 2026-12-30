// CPU player. It only ever produces the same button bits a person does, sees the match a few frames late,
// and has to confirm its own hits before continuing a combo.
import { IN } from './input.js'
import { FIGHTERS, RULES } from './moves/index.js'

export const LEVELS = {
  easy: { delay: 26, block: .30, anti: .15, parry: .0, aggression: .42, combo: .45, tech: .15, think: 26, drop: .30 },
  normal: { delay: 18, block: .58, anti: .40, parry: .05, aggression: .60, combo: .80, tech: .40, think: 16, drop: .12 },
  hard: { delay: 13, block: .80, anti: .70, parry: .14, aggression: .76, combo: .97, tech: .70, think: 10, drop: .03 }
}
const STYLE = {                       // where each fighter wants to stand and what they like to press there
  outlaw: { range: 1.20, far: ['dash', 'S', 'dash', 'dash', 'd+H'], mid: ['f+H', 'S', 'L', 'L', 'H', 'dash'], near: ['L', 'L', 'L', 'd+L', 'throw', 'f+H', 'H', 'counter'] },
  ronin: { range: 1.65, far: ['S', 'S', 'f+S', 'walk', 'dash'], mid: ['L', 'f+S', 'H', 'd+H', 'S', 'f+H'], near: ['L', 'L', 'd+L', 'f+H', 'throw', 'back'] },
  hunter: { range: 1.35, far: ['S', 'dash', 'dash', 'S', 'walk'], mid: ['L', 'H', 'd+H', 'S', 'jumpin', 'L'], near: ['L', 'L', 'd+L', 'b+S', 'throw', 'd+H', 'back'] },
  tempest: { range: 1.75, far: ['S', 'S', 'walk', 'jumpin', 'dash'], mid: ['L', 'S', 'H', 'd+S', 'b+H', 'jumpin'], near: ['L', 'L', 'd+L', 'f+H', 'd+S', 'd+H', 'counter'] }
}
const AIR = { outlaw: ['L', 'H'], ronin: ['H', 'L'], hunter: ['H', 'L'], tempest: ['S', 'H', 'L'] }

export class Brain {
  constructor(index, level = 'normal', seed = 7) { this.i = index; this.set(level); this.s = (seed * 2654435761) >>> 0 || 1; this.reset() }
  set(level) { this.level = level; this.k = LEVELS[level] || LEVELS.normal }
  reset() { this.mem = []; this.queue = []; this.wait = 20; this.guard = 0; this.move = 0; this.dir = 0; this.combo = null; this.mood = .5; this.seen = {} }
  rnd() { let t = this.s = (this.s + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
  pick(a) { return a[Math.floor(this.rnd() * a.length)] }

  /** What the opponent looked like `delay` ticks ago. */
  look(w) {
    const f = w.fighters[1 - this.i], me = w.fighters[this.i]
    this.mem.push({ state: f.state, move: f.moveId, serial: f.moveSerial, f: f.f, y: f.y, dist: me.dist(), proj: w.projectiles.some(p => p.owner !== this.i && !p.hit && !p.home && p.t > 2), guard: f.input.down('G'), crouch: f.crouching })
    if (this.mem.length > 40) this.mem.shift()
    return this.mem[Math.max(0, this.mem.length - 1 - this.k.delay)]
  }
  bits(tok) {
    let b = 0
    const right = this.right
    for (const t of tok.split('+')) b |= t === 'f' ? (right ? IN.RIGHT : IN.LEFT) : t === 'b' ? (right ? IN.LEFT : IN.RIGHT) : t === 'd' ? IN.DOWN : t === 'u' ? IN.UP : IN[t] || 0
    return b
  }
  /** Queue [bits, ticks] pairs. */
  press(...steps) { for (const s of steps) this.queue.push(typeof s === 'string' ? [this.bits(s), 3] : s); this.queue.push([0, 2]) }

  step(w) {
    const me = w.fighters[this.i], foe = w.fighters[1 - this.i], k = this.k, st = STYLE[me.id]
    this.right = w.onLeft(this.i)
    const o = this.look(w)
    if (w.phase !== 'fight') { this.queue.length = 0; this.combo = null; return 0 }
    const dist = me.dist(), edge = Math.hypot(me.x, me.z)
    // throws: try to break out
    if (me.state === 'grabbed') { if (!this.seen.grab) { this.seen.grab = true; this.tech = this.rnd() < k.tech ? 3 + Math.floor(this.rnd() * 7) : 99 } if (--this.tech === 0) return IN.L | IN.G; return 0 } else this.seen.grab = false
    if (me.state === 'down') return this.rnd() < .06 ? this.bits(this.pick(['f+L', 'b+L', 'L'])) : 0

    // continue a combo, but only on a hit it has actually seen connect
    if (this.combo && me.state === 'attack' && me.move) {
      const c = this.combo
      if (me.hitWhat === 'hit' && c.i < c.seq.length && me.f >= (me.move.cancel?.from ?? 99) - 2 && !this.queue.length) {
        if (this.rnd() < k.drop) this.combo = null
        else { this.press(c.seq[c.i++]); if (c.seq[c.i - 1] === 'J') this.air = c.seq.slice(c.i) }
      } else if (me.hitWhat === 'block' && me.f > 14 && this.rnd() < .1) this.combo = null
    } else if (this.combo && me.state === 'idle' && ++this.combo.idle > 8) this.combo = null
    if (me.state === 'air' && !this.queue.length) {
      const next = this.air?.length && me.vy < 5.6 ? this.air.shift() : !this.air && me.vy < 1.5 && dist < 2.0 && this.rnd() < .35 ? this.pick(AIR[me.id]) : null
      if (next) this.press(next)
    } else if (me.state === 'idle') this.air = null

    if (this.queue.length) { const q = this.queue[0]; if (--q[1] <= 0) this.queue.shift(); return q[0] }
    if (me.state !== 'idle') return this.guard > 0 && me.state === 'block' ? this.hold(o) : 0

    // read the (late) picture and defend
    const threat = o.state === 'attack' && o.move && o.dist < 2.4 && !(foe.moveSerial === this.seen.serial)
    if (threat || (o.proj && this.seen.projT !== w.projectiles[0]?.id)) {
      this.seen.serial = foe.moveSerial; this.seen.projT = w.projectiles[0]?.id
      const r = this.rnd(), rec = FIGHTERS[foe.id].moves[o.move], lvl = rec?.hits[0]?.level
      if (r < k.parry && threat) { this.guard = 4; this.low = false } else if (r < k.block) { this.guard = 16 + Math.floor(this.rnd() * 18); this.low = lvl === 'low' || (lvl !== 'over' && this.rnd() < .25) } else if (r < k.block + .10) { this.press(this.pick(['b+D', 'u+D', 'd+D'])); return 0 }
    }
    if (this.guard > 0) { this.guard--; return this.hold(o) }
    if (o.y > .6 && dist < 2.1 && foe.state !== 'launch' && this.rnd() < k.anti * .22) { this.press(me.id === 'tempest' ? 'b+H' : 'f+H'); return 0 }
    // a chance to punish recovery or a broken guard
    const open = foe.state === 'stagger' || (o.state === 'attack' && o.f > 24) || o.state === 'recover'
    if (open && dist < 1.9 && this.rnd() < k.combo * .25) { this.route(w, me, true); return 0 }

    if (--this.wait > 0) return this.move
    // nobody reacts to a jab: up close, guard on instinct
    if (dist < 1.9 && foe.state !== 'hit' && this.rnd() < k.block * .42) { this.guard = 12 + Math.floor(this.rnd() * 22); this.low = this.rnd() < .32; this.wait = 2; return this.hold(o) }
    // choose what to do next
    this.wait = Math.floor(k.think * (.6 + this.rnd()))
    this.mood += (this.rnd() - .5) * .3 + (me.hp - foe.hp) / 9000; this.mood = Math.min(1, Math.max(0, this.mood))
    this.move = 0
    if (edge > RULES.ring - 1.1) { this.move = this.bits(this.rnd() < .5 ? 'f' : 'u'); if (this.rnd() < .3) this.press('u+D') }
    if (this.rnd() > k.aggression + this.mood * .15) { this.move = this.bits(this.pick(dist < st.range ? ['b', 'b', 'u', 'd', 'b'] : ['f', 'u', 'f', '0', 'b'])); return this.move }
    const zone = dist > st.range + 1.0 ? 'far' : dist > st.range * .9 ? 'mid' : 'near', a = this.pick(st[zone])
    if (a === 'dash') { this.press('f+D'); this.wait = 6 } else if (a === 'walk') { this.move = this.bits('f'); this.wait = 14 } else if (a === 'back') { this.press('b+D') } else if (a === 'jumpin') { this.press('f+J'); this.air = null } else if (a === 'throw') { if (dist < 1.15) this.press('L+G'); else this.move = this.bits('f') } else if (a === 'counter') { if (o.dist < 1.8 && this.rnd() < .5) this.press([IN.G, 2], [IN.G | IN.S, 3]) } else if (a === 'L' || a === 'd+L') { if (dist < 1.75) this.route(w, me); else this.move = this.bits('f') } else this.press(a)
    return this.queue.length ? 0 : this.move
  }
  /** Start one of the listed routes; the super only when there is meter and a reason. */
  route(w, me, punish) {
    const k = this.k, all = FIGHTERS[me.id].combos, ready = w.meter[this.i] >= 100
    if (this.rnd() > k.combo) { this.press('L'); return }
    const sup = all.find(c => c.meter), c = ready && (punish || this.rnd() < .6) ? sup : this.pick(all.filter(c => !c.meter))
    this.combo = { seq: c.seq, i: 1, idle: 0 }
    this.press(c.seq[0])
  }
  hold(o) { return IN.G | (this.low ? IN.DOWN : 0) }
}

/** Training dummies speak the same language. */
export class Dummy {
  constructor(index, mode = 'stand') { this.i = index; this.mode = mode; this.t = 0; this.hit = 0 }
  reset() { this.t = 0; this.hit = 0 }
  step(w) {
    const me = w.fighters[this.i]
    this.t++
    if (me.state === 'hit' || me.state === 'launch' || me.state === 'block') this.hit = 50; else if (this.hit > 0) this.hit--
    switch (this.mode) {
      case 'crouch': return IN.DOWN
      case 'jump': return this.t % 70 < 3 ? IN.J : 0
      case 'guard': return IN.G
      case 'guard low': return IN.G | IN.DOWN
      case 'guard after hit': return this.hit ? IN.G : 0
      case 'tech throws': return me.state === 'grabbed' && this.t % 6 < 3 ? IN.L | IN.G : 0
      default: return 0
    }
  }
}
export const DUMMY_MODES = ['stand', 'crouch', 'jump', 'guard', 'guard low', 'guard after hit', 'tech throws', 'cpu']
