// FRAMEBREAK combat simulation: fixed 60 Hz, deterministic, no rendering. step(inputA, inputB) -> events for this tick.
import { FIGHTERS, RULES, scale } from './moves/index.js'
import { InputTrack, IN } from './input.js'

const DT = 1 / 60, { sin, cos, sqrt, abs, max, min, atan2, PI, hypot } = Math
const clamp = (x, a, b) => x < a ? a : x > b ? b : x
const wrap = a => { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a }
const LOW = new Set(['crouch', 'block_low', 'block_low_hit', 'low'])
const STUNNED = new Set(['hit', 'launch', 'stagger', 'grabbed', 'wall'])
const FREE = new Set(['idle'])

/** Closest points of two segments. Returns squared distance; writes the midpoint to `out`. */
export function segseg(p, q, a, b, out) {
  const ux = q[0] - p[0], uy = q[1] - p[1], uz = q[2] - p[2], vx = b[0] - a[0], vy = b[1] - a[1], vz = b[2] - a[2], wx = p[0] - a[0], wy = p[1] - a[1], wz = p[2] - a[2]
  const A = ux * ux + uy * uy + uz * uz, B = ux * vx + uy * vy + uz * vz, C = vx * vx + vy * vy + vz * vz, D = ux * wx + uy * wy + uz * wz, E = vx * wx + vy * wy + vz * wz
  let s, t
  if (A < 1e-9) { s = 0; t = C < 1e-9 ? 0 : clamp(E / C, 0, 1) }
  else if (C < 1e-9) { t = 0; s = clamp(-D / A, 0, 1) }
  else {
    const den = A * C - B * B
    s = den > 1e-9 ? clamp((B * E - C * D) / den, 0, 1) : 0
    t = (B * s + E) / C
    if (t < 0) { t = 0; s = clamp(-D / A, 0, 1) } else if (t > 1) { t = 1; s = clamp((B - D) / A, 0, 1) }
  }
  const X = p[0] + ux * s, Y = p[1] + uy * s, Z = p[2] + uz * s, x = a[0] + vx * t, y = a[1] + vy * t, z = a[2] + vz * t
  if (out) { out[0] = (X + x) / 2; out[1] = (Y + y) / 2; out[2] = (Z + z) / 2 }
  return (X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2
}

export class Fighter {
  constructor(world, index, id, pack) {
    Object.assign(this, { world, index, id, pack, def: FIGHTERS[id], input: new InputTrack(), wins: 0 })
    this.reset(0, 0, 0)
  }
  reset(x, z, yaw) {
    const d = this.def
    Object.assign(this, {
      x, y: 0, z, vx: 0, vy: 0, vz: 0, yaw, hp: RULES.hp, guard: RULES.guard, res: d.res.start, out: 0, state: 'idle', timer: 0, move: null, moveId: null, moveSerial: 0,
      stop: 0, combo: 0, comboDmg: 0, juggle: 0, used: {}, lastCombo: 0, warpLeft: null, landed: {}, chained: null, airActed: 0, airJump: false, invulnWake: 0, untouch: false,
      arm: 0, plates: [], platesOut: 0, armorStage: 0, stored: 0, script: null, partner: null, guardDelay: 0, shieldUp: false, koed: false, hitDir: 1, prevStop: 0, tapUp: 0, whiff: 0
    })
    this.play('idle', { blend: 0 })
    this.px = x; this.py = 0; this.pz = z; this.pyaw = yaw; this.input.clear()
  }
  get foe() { return this.world.fighters[1 - this.index] }
  play(clip, { frame = 0, blend, mirror = false } = {}) {
    this.clip = this.pack.get(clip); this.clipName = clip; this.f = frame; this.mirror = mirror
    this.anim = (this.anim || 0) + 1; this.blend = blend ?? this.clip.blend
    return this
  }
  loop(clip) { if (this.clipName !== clip) this.play(clip) }
  fwd() { return [sin(this.yaw), cos(this.yaw)] }
  /** Fighter-local (forward, up, left) to world. */
  toWorld(f, u, l, out = [0, 0, 0]) { const s = sin(this.yaw), c = cos(this.yaw); out[0] = this.x + f * s + l * c; out[1] = this.y + u; out[2] = this.z + f * c - l * s; return out }
  point(name, frame = this.f, out) {
    const p = this.pack.point(this.clip, name, frame, _p)
    return this.toWorld(p[0], p[1], this.mirror ? -p[2] : p[2], out || [0, 0, 0])
  }
  angleTo(o = this.foe) { return atan2(o.x - this.x, o.z - this.z) }
  dist(o = this.foe) { return hypot(o.x - this.x, o.z - this.z) }
  turn(rate) { const d = wrap(this.angleTo() - this.yaw); this.yaw = wrap(this.yaw + clamp(d, -rate, rate)) }
  emit(t, o = {}) { this.world.events.push({ t, who: this.index, tick: this.world.tick, ...o }) }

  // -- state entry -------------------------------------------------------
  idle(blend) { this.state = 'idle'; this.move = this.moveId = null; this.timer = 0; this.shieldUp = false; if (blend !== undefined) this.pendingBlend = blend; this.locomote(true) }
  /** Which directions are held, relative to the opponent. */
  dirs() {
    const i = this.input, right = this.world.onLeft(this.index)
    return { fwd: i.down(right ? 'RIGHT' : 'LEFT'), back: i.down(right ? 'LEFT' : 'RIGHT'), up: i.down('UP'), down: i.down('DOWN') }
  }
  canAct() { return this.world.phase === 'fight' && this.state === 'idle' }

  start(id, opts = {}) {
    const m = this.def.moves[id]
    if (!m) throw new Error(this.id + ' has no move ' + id)
    if (!opts.free && !this.pay(m)) return false
    const chained = this.state === 'attack' ? this.moveId : null
    this.state = m.air ? 'attack' : 'attack'
    this.moveId = id; this.move = m; this.moveSerial++; this.landed = {}; this.hitWhat = null; this.warpLeft = null; this.shieldUp = false; this.whiff = 0
    this.play(m.clip, { frame: opts.frame || 0, blend: chained ? 3 : undefined })
    if (!m.air) { this.vx *= .3; this.vz *= .3 }
    this.emit('move', { id, clip: m.clip, chained })
    if (id === 'super_start') { this.foe.stop = max(this.foe.stop, 18); this.emit('flash', { pos: this.point('chest') }) }
    return true
  }
  pay(m) {
    const c = m.cost
    if (!c) return true
    if (c.meter && this.world.meter[this.index] < c.meter) return false
    if (c.res && this.res < c.res) return false
    if (c.meter && !this.world.rules.infinite) this.world.meter[this.index] -= c.meter
    if (c.res && !this.world.rules.infinite) { this.res -= c.res; if (this.id === 'tempest') this.out += c.res }
    return true
  }

  // -- command parsing -----------------------------------------------------
  /** First command whose buttons are buffered and whose context fits. */
  command(allowed) {
    const i = this.input, d = this.dirs(), air = this.y > .02 || this.state === 'air'
    for (const c of this.def.commands) {
      if (!!c.air !== air) continue
      if (allowed && !allowed.includes(c.move)) continue
      if (c.all) { if (!i.both(...c.all)) continue } else {
        if (!i.buffered(c.press)) continue
        if (c.hold && !i.down(c.hold)) continue
        if (c.dir === 'down' && !d.down) continue
        if (c.dir === 'fwd' && !d.fwd) continue
        if (c.dir === 'back' && !d.back) continue
      }
      const m = this.def.moves[c.move]
      if (m.cost?.meter && this.world.meter[this.index] < m.cost.meter) continue
      if (m.cost?.res && this.res < m.cost.res) { if (i.hit(c.press || c.all[0])) this.emit('empty'); continue }
      if (c.move === 'special' && this.arm) continue
      return { move: c.move, eat: c.all || [c.press] }
    }
    return null
  }

  // -- one tick ------------------------------------------------------------
  tick() {
    this.px = this.x; this.py = this.y; this.pz = this.z; this.pyaw = this.yaw; this.pf = this.f; this.panim = this.anim
    if (this.stop > 0) { this.stop--; this.input.hold(); return }
    const w = this.world
    if (this.invulnWake > 0) this.invulnWake--
    if (this.guardDelay > 0) this.guardDelay--; else if (this.guard < RULES.guard && this.state !== 'block') this.guard = min(RULES.guard, this.guard + .35)
    if (this.def.res.regen) {
      if (this.id === 'tempest') { const g = min(this.def.res.regen, this.out); this.out -= g; this.res += g } else this.res = min(this.def.res.max, this.res + this.def.res.regen)
    }
    const before = this.f
    this.f++
    const c = this.clip
    if (c.loop) { if (this.f >= c.frames) this.f -= c.frames } else if (this.f > c.frames) this.f = c.frames
    this.rootMotion(before)
    for (const k in c.marks) if (c.marks[k] === this.f && before !== this.f) this.emit('mark', { mark: k, clip: this.clipName })
    this['on_' + this.state]()
    this.physics()
  }
  rootMotion(before) {
    const c = this.clip, r = c.root
    let a = before, b = this.f
    let df, dl
    if (c.loop && b < a) { df = r[c.frames * 2] - r[a * 2] + r[b * 2] - r[0]; dl = r[c.frames * 2 + 1] - r[a * 2 + 1] + r[b * 2 + 1] - r[1] } else { df = r[b * 2] - r[a * 2]; dl = r[b * 2 + 1] - r[a * 2 + 1] }
    if (this.mirror) dl = -dl
    if (this.state === 'grabbed') return
    if (this.warpLeft) {
      const { from, to, extra } = this.warpLeft
      if (this.f > from && this.f <= to) { const s = t => { t = clamp((t - from) / (to - from), 0, 1); return t * t * (3 - 2 * t) }; df += extra * (s(this.f) - s(this.f - 1)) }
    }
    if (df > 0 && this.state === 'attack' && !this.move.air && !this.ghosting()) {               // a lunge stops at arm's length instead of stepping through the target
      const foe = this.foe, room = this.dist() - this.room()
      if (foe.y < .9 && abs(wrap(this.angleTo() - this.yaw)) < 1.2) df = min(df, max(0, room))
    }
    const s = sin(this.yaw), k = cos(this.yaw)
    this.x += df * s + dl * k; this.z += df * k - dl * s
  }
  ghosting() { const g = this.move?.ghost; return this.partner !== null || this.move?.grab || (g && this.f >= g[0] - 2) }
  /** Closest comfortable distance for the current strike: its own reach at contact, less a little bite. */
  room() {
    const m = this.move, h = m.hits[0], c = this.clip
    if (!h) return this.def.radius + this.foe.def.radius + RULES.space
    if (c.reach === undefined) { let r = 0; for (const n of h.pts[0] === 'tip' ? ['mid'] : h.pts) r = max(r, this.pack.point(c, n, h.at[0], _p)[0]); c.reach = r }
    return max(this.def.radius + this.foe.def.radius + RULES.space, c.reach - .20)
  }
  physics() {
    const w = this.world, air = this.y > 0 || this.vy > 0 || (this.state === 'ringout' && this.y > RULES.drop)       // past the rim there is no stage to stop the fall
    if (this.state === 'grabbed') return
    if (air) {
      let g = RULES.gravity
      const m = this.move
      if (this.state === 'attack' && m?.float && this.f >= m.float[0] && this.f <= m.float[1]) { g *= m.float[2]; if (this.vy < 0) this.vy *= .9 }
      if (this.state === 'launch') g *= .82 + this.juggle * .055
      this.vy -= g * DT
      this.y += this.vy * DT
      this.x += this.vx * DT; this.z += this.vz * DT
      const floor = this.state === 'ringout' ? RULES.drop : 0
      if (this.y <= floor && this.vy <= 0) { this.y = floor; const v = this.vy; this.vy = 0; this.touchdown(v) }
    } else {
      this.x += this.vx * DT; this.z += this.vz * DT
      const f = this.state === 'hit' || this.state === 'block' || this.state === 'stagger' ? .885 : .78
      this.vx *= f; this.vz *= f
      if (abs(this.vx) + abs(this.vz) < .02) this.vx = this.vz = 0
    }
  }
  touchdown(v) {
    this.emit('land', { pos: [this.x, this.y, this.z], v, state: this.state })
    if (this.state === 'ringout') { this.vx *= .3; this.vz *= .3; if (this.clipName !== 'knockdown') this.play('knockdown', { blend: 2 }); return }
    if (this.state === 'launch') {
      if (this.bounce) { this.bounce = false; this.vy = min(4.6, -v * .42); this.y = .01; this.emit('bounce', { pos: [this.x, 0, this.z] }); return }
      this.state = 'down'; this.play('knockdown'); this.timer = 0; this.vx *= .45; this.vz *= .45; this.emit('slam', { pos: [this.x, 0, this.z], power: min(1, -v / 9) }); return
    }
    if (this.state === 'attack' && this.move.air) {
      const m = this.move
      if (m.landHit) this.world.shock(this, m.landHit)
      if (m.dive) this.emit('slam', { pos: [this.x, 0, this.z], power: .8, dive: true })
      this.state = 'land'; this.timer = m.land || 7; this.play('land'); this.move = null; this.vx = this.vz = 0; return
    }
    if (this.state === 'air') { this.state = 'land'; this.timer = 4; this.play('land'); this.vx = this.vz = 0 }
  }

  // -- control states ----------------------------------------------------------
  on_idle() {
    this.combo = 0; this.comboDmg = 0; this.juggle = 0; this.used = {}; this.untouch = false
    if (this.world.phase !== 'fight') { this.loop('idle'); this.turn(.2); return }
    this.turn(.24)
    if (this.act()) return
    this.locomote()
  }
  act() {
    const i = this.input, d = this.dirs()
    const c = this.command()
    if (c && this.start(c.move)) { i.eat(...c.eat); return true }
    if (i.buffered('J', 4)) { i.eat('J'); this.state = 'prejump'; this.timer = 4; this.jumpDir = d.fwd ? 1 : d.back ? -1 : 0; this.play('jump'); return true }
    if (i.buffered('D', 4)) {
      i.eat('D')
      if (d.up || d.down) { this.state = 'dodge'; const away = this.world.depthSign(this.index); this.play('dodge', { mirror: (d.up ? 1 : -1) * away < 0 }) }
      else if (d.back) { this.state = 'dash'; this.play('dash_b') } else if (d.fwd) { this.state = 'dash'; this.play('dash_f') } else { this.state = 'dodge'; this.play('dodge', { mirror: this.world.depthSign(this.index) < 0 }) }
      this.emit('dash', { clip: this.clipName, pos: [this.x, 0, this.z] })
      return true
    }
    return false
  }
  locomote(force) {
    const d = this.world.phase === 'fight' ? this.dirs() : {}, g = this.input.down('G') && this.world.phase === 'fight'
    let clip = 'idle', mirror = false
    if (g) clip = d.down ? 'block_low' : 'block'
    else if (d.down) clip = 'crouch'
    else if (d.fwd && this.dist() > this.def.radius + this.foe.def.radius + RULES.space + .14) clip = 'walk_f'
    else if (d.back) clip = 'walk_b'
    else if (d.up || this.input.tick - (this.input.press.UP ?? -99) < 3) clip = this.world.depthSign(this.index) > 0 ? 'side_l' : 'side_r'
    if (this.clipName !== clip || force) { this.play(clip, { blend: this.pendingBlend ?? (LOW.has(clip) || LOW.has(this.clipName) ? 5 : 7) }); this.pendingBlend = undefined }
  }
  on_prejump() {
    if (--this.timer > 0) return
    const [fx, fz] = this.fwd(), j = this.jumpDir
    this.state = 'air'; this.vy = RULES.jump; this.y = .001; this.airActed = 0
    const v = j > 0 ? 3.1 : j < 0 ? -2.5 : 0
    this.vx = fx * v; this.vz = fz * v
    this.emit('jump', { pos: [this.x, 0, this.z] })
  }
  on_air() {
    this.turn(.05)
    const c = this.command()
    if (c && this.airActed < 2 && this.start(c.move)) { this.airActed++; this.input.eat(...c.eat); return }
    if (this.vy < -.5 && this.clipName !== 'fall') this.play('fall')
  }
  on_land() { if (--this.timer <= 0) this.idle(5) }
  on_dash() {
    if (this.f >= 12 && this.act()) return
    if (this.clipName === 'dash_f' && this.f >= 9) { const c = this.command(); if (c && this.start(c.move)) { this.input.eat(...c.eat); return } }
    if (this.f >= this.clip.frames - 2) this.idle(5)
  }
  on_dodge() { this.turn(.12); if (this.f >= 20 && this.act()) return; if (this.f >= this.clip.frames) this.idle(this.mirror ? 8 : 4) }
  on_recover() { if (--this.timer <= 0) this.idle(8) }
  on_block() { this.turn(.1); if (--this.timer <= 0) this.idle(4) }
  on_hit() {
    if (--this.timer <= 0) { if (this.koed) return this.fall(); this.idle(6) }
  }
  on_stagger() { if (this.f >= this.clip.frames || --this.timer <= 0) { if (this.koed) return this.fall(); this.idle(7) } }
  fall() { this.state = 'ko'; this.play('defeat', { blend: 6 }) }
  on_launch() { if (this.y <= 0 && this.vy <= 0) this.touchdown(-3) }
  on_down() {
    this.untouch = true
    if (this.clipName === 'knockdown') { if (this.f >= this.clip.frames) { if (this.koed) { this.state = 'ko'; this.play('down', { blend: 4 }); return } this.play('down', { blend: 3 }); this.timer = 0 } return }
    this.timer++
    const i = this.input
    const go = this.timer > 22 || (this.timer > 3 && (i.now & ~(IN.DOWN)))
    if (go && (this.world.phase === 'fight' || (this.world.phase === 'ko' && !this.koed))) {      // a winner who ended the round on their back still gets up
      this.combo = 0; this.comboDmg = 0; this.juggle = 0; this.used = {}
      this.state = 'wakeup'; this.play('wakeup'); this.invulnWake = this.clip.frames - 2; this.turn(9)
      const d = this.dirs(); this.wakeRoll = d.back ? -1 : d.fwd ? .6 : 0
    }
  }
  on_wakeup() {
    if (this.wakeRoll && this.f < 20) { const [x, z] = this.fwd(); this.x += x * this.wakeRoll * .035; this.z += z * this.wakeRoll * .035 }
    this.turn(.08)
    if (this.f >= this.clip.frames - 4) { this.untouch = false; this.idle(5) }
  }
  on_grabbed() { }
  on_ko() { }
  on_ringout() { }
  on_win() { }
  on_intro() { this.turn(.2) }

  // -- attacking ------------------------------------------------------------------
  on_attack() {
    const m = this.move, f = this.f, w = this.world, foe = this.foe
    if (f <= m.track && !m.air) this.turn(f < 3 ? .30 : .11)
    if (m.warp && f === m.warp.from) this.planWarp(m)
    if (m.dive && f === m.dive.at) { const [x, z] = this.fwd(); this.vy = m.dive.vy; this.vx = x * m.dive.vf; this.vz = z * m.dive.vf; this.y = max(this.y, .05) }
    if (m.spawn) for (const s of m.spawn) if (s.at === f) w.spawn(this, s.kind)
    if (m.grab && f >= m.grab.at[0]) { if (f <= m.grab.at[1] && !this.partner) w.tryGrab(this, m.grab); if (!this.partner && f > m.grab.at[1]) { this.state = 'recover'; this.timer = 20; this.play('idle', { blend: 14 }); this.move = null; this.emit('whiff'); return } }
    if (m.shield) this.shieldUp = f >= m.shield[0] && f <= m.shield[1]
    if (m.follow && f >= m.shield[0]) for (const k in m.follow) if (this.input.buffered(k)) { this.input.eat(k); this.shieldUp = false; this.start(m.follow[k]); return }
    // confirmed-hit cancels
    if (m.cancel && f >= m.cancel.from && f <= m.cancel.to && this.canCancel(m.cancel)) {
      const next = this.nextInChain(m)
      if (next) return
    }
    if (m.air) { if (this.f >= this.clip.frames) { this.state = 'air'; this.move = null; this.play('fall', { blend: 6 }) } return }
    if (f >= this.clip.frames) { this.shieldUp = false; if (this.partner) w.endPair(this); this.idle(6) }
  }
  canCancel(c) { return c.on === 'whiff' || (c.on === 'hit' ? this.hitWhat === 'hit' : this.hitWhat) }
  nextInChain(m) {
    const i = this.input, d = this.dirs(), into = m.cancel.into, ch = this.def.chains[this.moveId] || {}
    // the super reads first, then explicit chain buttons, then normal commands on the allowed list
    if (into.includes('super_start') && i.both('H', 'S') && this.world.meter[this.index] >= 100) { i.eat('H', 'S'); return this.start('super_start') }
    if (into.includes('jump') && i.buffered('J')) { i.eat('J'); this.move = null; this.state = 'prejump'; this.timer = 3; this.jumpDir = 1; this.play('jump', { blend: 3 }); this.super_jump = true; return true }
    for (const k of ['down+H', 'L', 'H', 'S']) {
      if (!ch[k]) continue
      const b = k.slice(-1)
      if (!i.buffered(b) || (k === 'down+H' && !d.down)) continue
      if (!into.includes(ch[k])) continue
      if (this.start(ch[k])) { i.eat(b); return true }
    }
    const c = this.command(into)
    if (c && c.move !== this.moveId && this.start(c.move)) { i.eat(...c.eat); return true }
    return false
  }
  /** Motion warping: bend the clip's own travel so the strike lands at its natural extension. */
  planWarp(m) {
    const w = m.warp, c = this.clip, foe = this.foe
    if (foe.state === 'down' || foe.y > 1.2) return
    let d
    const travel = c.root[w.to * 2] - c.root[this.f * 2]
    if (w.behind) d = this.dist() + w.behind - (c.root[min(c.frames, w.to) * 2] - c.root[this.f * 2])
    else {
      let reach = 0
      const pts = m.hits[0].pts[0] === 'tip' ? ['mid'] : m.hits[0].pts          // a blade wants its middle on target, not its point
      for (const n of pts) { let r = this.pack.point(c, n, w.to, _p)[0]; if (n.startsWith('tip_')) r = (r + this.pack.point(c, n.replace('tip', 'mid'), w.to, _p)[0]) / 2; if (r > reach) reach = r }
      const [fx, fz] = this.fwd(), n = w.to - this.f, slide = STUNNED.has(foe.state) ? (foe.vx * fx + foe.vz * fz) / 60 * (1 - .885 ** n) / .115 + .07 : 0
      d = this.dist() + slide - travel - reach - (m.hits[0].reach || 0) * .6 - foe.def.radius * .2
    }
    this.warpLeft = { from: w.from, to: w.to, extra: clamp(d, w.min ?? 0, w.max) }
  }

  // -- volumes ---------------------------------------------------------------------
  hurt(out = []) {
    const s = this.def.radius
    out.length = 0
    const h = this.point('head'), c = this.point('chest'), p = this.point('pelvis')
    out.push({ part: 'head', a: h, b: c, r: .125 }, { part: 'body', a: c, b: p, r: s * .74 })
    for (const k of 'lr') { const n = this.point('knee_' + k), t = this.point('foot_' + k); out.push({ part: 'legs', a: p, b: n, r: .115 }, { part: 'legs', a: n, b: t, r: .085 }) }
    return out
  }
  invuln(kind) {
    if (this.untouch || this.invulnWake > 0 || this.state === 'grabbed' || this.state === 'ringout' || this.state === 'ko' || this.state === 'win') return true
    if (this.state === 'dodge' && this.f >= 3 && this.f <= 17) return true
    if (this.state === 'dash' && this.clipName === 'dash_b' && this.f <= 8) return true
    const v = this.state === 'attack' && this.move.invuln
    return v && this.f >= v[0] && this.f <= v[1] && (v[2] === 'all' || v[2] === kind)
  }
  get crouching() { return (this.state === 'idle' && LOW.has(this.clipName)) || (this.state === 'block' && LOW.has(this.clipName)) || (this.state === 'attack' && this.move?.crouch) }
}
const _p = [0, 0, 0]

export class World {
  constructor(packs, a, b, rules = {}) {
    this.packs = packs
    this.rules = { infinite: false, training: false, intro: true, seed: 1, ...rules }
    this.events = []; this.tick = 0; this.serial = 0
    this.fighters = [new Fighter(this, 0, a, packs[a]), new Fighter(this, 1, b, packs[b])]
    this.meter = [0, 0]; this.round = 1; this.view = 0
    this.newRound(true)
  }
  emit(t, o = {}) { this.events.push({ t, tick: this.tick, ...o }) }
  newRound(first) {
    this.fighters[0].reset(-1.35, 0, PI / 2); this.fighters[1].reset(1.35, 0, -PI / 2)
    this.projectiles = []; this.view = 0; this.timer = RULES.time; this.winner = null
    this.phase = 'ready'; this.phaseT = first && this.rules.intro ? 96 : 66
    if (this.rules.training) { this.phase = 'fight'; this.meter = [100, 100] }
    this.emit('round', { round: this.round })
  }
  rematch() { this.round = 1; this.meter = [0, 0]; for (const f of this.fighters) f.wins = 0; this.over = false; this.newRound(true) }

  /** Screen-right unit vector: follows the fight line slowly and never flips when fighters trade sides. */
  right() { return [cos(this.view), -sin(this.view)] }
  onLeft(i) { const f = this.fighters[i], o = this.fighters[1 - i], [rx, rz] = this.right(); return (o.x - f.x) * rx + (o.z - f.z) * rz >= 0 }
  /** +1 when the fighter's own left points away from the camera. */
  depthSign(i) { return this.onLeft(i) ? 1 : -1 }

  step(ia = 0, ib = 0) {
    this.events = []
    this.tick++
    const [A, B] = this.fighters
    A.input.push(ia); B.input.push(ib)
    this.flow()
    A.tick(); B.tick()
    this.pairs()
    this.separate()
    this.bounds(A); this.bounds(B)
    this.fly()
    if (this.phase === 'fight' || this.phase === 'ko') this.strikes()
    // camera axis eases toward the fight line
    const [rx, rz] = this.right()
    let dx = B.x - A.x, dz = B.z - A.z
    if (dx * rx + dz * rz < 0) { dx = -dx; dz = -dz }
    if (hypot(dx, dz) > .5) this.view = wrap(this.view + clamp(wrap(atan2(-dz, dx) - this.view), -.030, .030) * .55)
    return this.events
  }
  flow() {
    if (this.phase === 'ready') { if (--this.phaseT <= 0) { this.phase = 'fight'; this.emit('fight') } }
    else if (this.phase === 'fight') {
      if (!this.rules.training && --this.timer <= 0) this.finish('time')
      for (const f of this.fighters) if (this.rules.training && f.hp < RULES.hp && f.state === 'idle' && this.fighters.every(o => o.state === 'idle')) { f.hp = min(RULES.hp, f.hp + 12); f.guard = RULES.guard; if (this.rules.infinite) this.meter[f.index] = 100 }
    } else if (this.phase === 'ko') {
      if (--this.phaseT <= 0) {
        if (this.over) { this.phase = 'over'; this.emit('match', { winner: this.winner }) } else { this.round++; this.newRound(false) }
      } else if (this.phaseT === 150 && this.winner !== null) { const f = this.fighters[this.winner]; if (f.state === 'idle' || f.state === 'attack' || f.state === 'land') { f.state = 'win'; f.move = null; f.play('victory', { blend: 12 }); this.emit('pose', { who: f.index }) } else if (++this.poseWait < 300) this.phaseT++ }
    }
  }
  finish(why) {
    if (this.phase !== 'fight') return
    const [A, B] = this.fighters
    let w = null
    if (why === 'time') w = A.hp === B.hp ? null : A.hp > B.hp ? 0 : 1
    else { const a = A.koed, b = B.koed; w = a && b ? null : a ? 1 : 0 }
    if (this.rules.training) { for (const f of this.fighters) f.koed = false; this.emit('reset'); this.newRound(false); return }
    this.winner = w
    if (w !== null) this.fighters[w].wins++
    else { A.wins++; B.wins++ }
    this.phase = 'ko'; this.phaseT = 270; this.poseWait = 0
    const top = max(A.wins, B.wins)
    this.over = top >= RULES.rounds && A.wins !== B.wins || top > RULES.rounds
    this.emit('ko', { winner: w, why, over: this.over, perfect: w !== null && this.fighters[w].hp === RULES.hp })
  }

  // -- bodies ------------------------------------------------------------------------
  ghost(f) { const g = f.state === 'attack' && f.move?.ghost; return (g && f.f >= g[0] && f.f <= g[1]) || f.state === 'grabbed' || f.partner !== null || f.state === 'ringout' || f.state === 'ko' }
  separate() {
    const [A, B] = this.fighters
    if (this.ghost(A) || this.ghost(B) || abs(A.y - B.y) > 1.05) return
    if (A.state === 'down' || B.state === 'down') return
    let dx = B.x - A.x, dz = B.z - A.z, d = hypot(dx, dz)
    let r = A.def.radius + B.def.radius + (A.y < .12 && B.y < .12 ? RULES.space : 0)       // wide stances need more room than bare bodies
    for (const f of this.fighters) if (f.shieldUp) r += .42
    if (d >= r) return
    if (d < 1e-4) { const [rx, rz] = this.right(); dx = rx; dz = rz; d = 1 }
    const p = (r - d), wa = B.def.weight, wb = A.def.weight, t = wa + wb
    dx /= d; dz /= d
    let a = p * wa / t, b = p * wb / t
    // whoever is at the rim keeps their place, the other gives way
    const ra = hypot(A.x, A.z) > RULES.ring - .2, rb = hypot(B.x, B.z) > RULES.ring - .2
    if (ra && !rb) { a = 0; b = p } else if (rb && !ra) { b = 0; a = p }
    A.x -= dx * a; A.z -= dz * a; B.x += dx * b; B.z += dz * b
  }
  walled(x, z) { const a = atan2(-z, x); return RULES.walls.some(w => a >= w[0] && a <= w[1]) }
  bounds(f) {
    const r = hypot(f.x, f.z), R = RULES.ring
    if (r < R - .12 || f.state === 'ringout' || f.state === 'grabbed') return
    const nx = f.x / r, nz = f.z / r, thrown = f.state === 'launch' || f.state === 'hit' || f.state === 'stagger' || (f.state === 'block' && false)
    const vn = f.vx * nx + f.vz * nz
    if (this.walled(f.x, f.z)) {
      f.x = nx * (R - .12); f.z = nz * (R - .12)
      if (thrown && vn > 2.6) {
        this.emit('wall', { who: f.index, pos: [nx * R, f.y + 1.1, nz * R], n: [-nx, 0, -nz], power: min(1, vn / 7) })
        if (f.state !== 'launch') { f.state = 'launch'; f.play('launched', { frame: 6, blend: 2 }); f.vy = 3.4; f.y = .02 } else f.vy = max(f.vy, 2.2)
        f.vx = -nx * vn * .32; f.vz = -nz * vn * .32; f.stop = max(f.stop, 5)
        if (this.phase === 'fight') this.damage(f, 24, null)
      } else { f.vx -= nx * max(0, vn); f.vz -= nz * max(0, vn) }
      return
    }
    if (thrown && r > R + .02 && (f.state === 'launch' || vn > 2.4)) {
      f.state = 'ringout'; f.play('launched', { frame: 4, blend: 3 }); f.vx = nx * max(1.6, vn * .75); f.vz = nz * max(1.6, vn * .75); f.vy = max(f.vy, 1.6); f.y = max(f.y, .02); f.koed = true
      this.emit('ringout', { who: f.index, pos: [f.x, f.y, f.z], n: [nx, 0, nz] })
      this.finish('ring'); return
    }
    if (!thrown || (f.state !== 'launch' && vn <= 2.4)) { f.x = nx * min(r, R - .12); f.z = nz * min(r, R - .12); f.vx -= nx * max(0, vn); f.vz -= nz * max(0, vn) }
  }

  // -- hits ---------------------------------------------------------------------------
  strikes() {
    const found = []
    for (const a of this.fighters) {
      if (a.state !== 'attack' || !a.move || a.stop > 0) continue
      const d = a.foe
      a.move.hits.forEach((h, k) => {
        if (a.f < h.at[0] || a.f > h.at[1] || a.landed[k]) return
        const c = this.test(a, h, d)
        if (c) found.push({ a, d, h, k, c })
      })
    }
    // both sides are measured before either is resolved, so simultaneous hits trade
    for (const q of found) { q.a.landed[q.k] = true; this.resolve(q.a, q.d, q.h, q.c, q.a.move, q.a.moveId) }
  }
  test(a, h, d) {
    if (d.invuln(h.level === 'high' ? 'high' : 'strike')) return null
    if (h.level === 'high' && d.crouching) return null
    const [fx, fz] = a.fwd(), hurt = d.hurt(this._h || (this._h = []))
    const P = h.pts.map(n => a.point(n)), prev = a.panim === a.anim && !a.prevFrozen
    const Q = prev ? h.pts.map(n => { const s = [a.x, a.z, a.y, a.yaw]; a.x = a.px; a.z = a.pz; a.y = a.py; a.yaw = a.pyaw; const p = a.point(n, max(0, a.f - 1)); [a.x, a.z, a.y, a.yaw] = s; return p }) : P
    const segs = []
    for (let s = 0; s <= 2; s++) {
      const t = s / 2, L = P.map((p, i) => [Q[i][0] + (p[0] - Q[i][0]) * t, Q[i][1] + (p[1] - Q[i][1]) * t, Q[i][2] + (p[2] - Q[i][2]) * t])
      if (h.pts.length > 1 && (h.pts[0].startsWith('tip') || h.pts[0].startsWith('mid'))) for (let i = 0; i + 1 < L.length; i++) { if (h.pts[i].slice(-2) === h.pts[i + 1].slice(-2) || h.pts[i].length < 5 || h.pts[i + 1] === 'guard') segs.push([L[i], L[i + 1]]) }
      for (const p of L) segs.push([p, h.reach ? [p[0] + fx * h.reach, p[1], p[2] + fz * h.reach] : p])
    }
    let best = null
    const o = [0, 0, 0]
    for (const [p, q] of segs) for (const u of hurt) {
      const r = h.r + u.r, dd = segseg(p, q, u.a, u.b, o)
      if (dd < r * r && (!best || dd < best.d)) best = { d: dd, pos: [...o], part: u.part }
    }
    if (!best && h.shock && d.y < .05 && a.f <= h.at[0] + 1) {
      const p = P[0], q = [d.x, 0, d.z]
      if (hypot(p[0] - q[0], p[2] - q[2]) < h.shock) best = { d: 0, pos: [d.x, .1, d.z], part: 'legs', shock: true }
    }
    return best
  }
  guards(d, a, h, from) {
    if (d.y > 0 || !(d.state === 'idle' || d.state === 'block') || !d.input.down('G') && d.state !== 'block') return false
    const dx = (from ? from[0] : a.x) - d.x, dz = (from ? from[2] : a.z) - d.z, [fx, fz] = d.fwd()
    if (dx * fx + dz * fz < -.05) return false
    const low = d.dirs().down || (d.state === 'block' && LOW.has(d.clipName) && !d.input.down('G'))
    if (h.level === 'low' && !low) return false
    if (h.level === 'over' && low) return false
    return true
  }
  resolve(a, d, h, c, m, id, proj) {
    const [fx0, fz0] = a.fwd()
    let dx = d.x - (proj ? proj.x - proj.vx * .1 : a.x), dz = d.z - (proj ? proj.z - proj.vz * .1 : a.z), n = hypot(dx, dz)
    if (n < .2 || a.move?.ghost) { dx = fx0; dz = fz0; n = 1 }
    dx /= n; dz /= n
    const base = { a: a.index, d: d.index, pos: c.pos, dir: [dx, 0, dz], part: c.part, fx: h.fx, move: id, heavy: h.heavy, level: h.level, proj: proj?.kind }
    const freeze = (sa, sd = sa) => { if (!proj) a.stop = max(a.stop, sa); d.stop = max(d.stop, sd) }
    const dm = d.state === 'attack' ? d.move : null
    // character stances that answer a strike
    if (dm && !h.super) {
      const front = (a.x - d.x) * sin(d.yaw) + (a.z - d.z) * cos(d.yaw) > -.1
      if (dm.absorb && d.f >= dm.absorb[0] && d.f <= dm.absorb[1] && front) {
        d.res = min(100, d.res + 18 + h.dmg * .45); this.damage(d, h.dmg * .2, a, true); freeze(9, 7); d.start('counter_hit', { free: true }); d.stop = 7
        this.emit('absorb', base); a.hitWhat = null; return
      }
      if (dm.trap && d.f >= dm.trap[0] && d.f <= dm.trap[1] && front) {
        freeze(14, 6); if (proj) { proj.dead = true } d.start('counter_hit', { free: true }); d.stop = 6; this.gain(d, 8); this.emit('trap', base); return
      }
      if (d.shieldUp && front) {
        d.res = max(0, d.res - 8 - h.dmg * .08); freeze(5, 4); if (!proj) { a.vx = -dx * 3.6; a.vz = -dz * 3.6 } else proj.dead = true
        this.emit('shield', base)
        if (d.res <= 0 && !this.rules.infinite) { d.shieldUp = false; d.state = 'stagger'; d.move = null; d.play('stagger'); d.timer = 40; this.emit('shieldbreak', base) }
        a.hitWhat = 'block'; return
      }
      if (dm.armor && d.f >= dm.armor[0] && d.f <= dm.armor[1] && !d.armorHit) {
        d.armorHit = d.moveSerial; this.damage(d, h.dmg * .5, a); freeze(4, 3); this.emit('armour', base); a.hitWhat = 'block'; if (d.hp > 0) return
      }
    }
    // parry: guard tapped just before contact
    const fresh = d.state === 'idle' && d.input.down('G') && d.input.tick - (d.input.press.G ?? -99) <= RULES.parry && d.input.tick - (d.input.lastTap.G ?? -99) > 18
    if (fresh && this.guards(d, a, { level: 'mid' }) && !h.super) {
      freeze(10, 8); d.state = 'recover'; d.timer = 9; d.play('parry'); this.gain(d, 12); d.guard = min(100, d.guard + 20)
      if (!proj) { a.state = 'stagger'; a.move = null; a.timer = 30; a.play('stagger'); a.shieldUp = false } else proj.dead = true
      this.emit('parry', base); return
    }
    if (this.guards(d, a, h, proj && [proj.x - proj.vx, 0, proj.z - proj.vz])) {
      const low = d.dirs().down
      freeze(max(2, h.stop - 1)); d.state = 'block'; d.move = null; d.timer = h.block; d.play(low ? 'block_low_hit' : 'block_hit')
      d.vx = dx * h.push * .85 / d.def.weight; d.vz = dz * h.push * .85 / d.def.weight
      if (!proj && hypot(d.x, d.z) > RULES.ring - .35) { a.vx = -dx * h.push * .8; a.vz = -dz * h.push * .8 }
      d.guard -= h.guard; d.guardDelay = 70; a.hitWhat = a.hitWhat || 'block'
      this.gain(a, 2.5); this.gain(d, 3)
      if (d.id === 'outlaw') d.res = min(100, d.res + h.dmg * .12)
      if (h.heavy) this.damage(d, h.dmg * .06, a, true)
      if (d.guard <= 0) { d.guard = 55; d.state = 'stagger'; d.play('stagger'); d.timer = 44; this.emit('guardbreak', base) } else this.emit('block', base)
      return
    }
    // clean hit
    const counter = dm && d.f < (dm.hits[0]?.at[0] ?? 12) && !STUNNED.has(d.state)
    const air = d.y > .05 || d.state === 'launch'
    const was = STUNNED.has(d.state)
    if (!was) { d.combo = 0; d.comboDmg = 0; d.juggle = 0; d.used = {} }
    d.combo++
    d.used[id] = (d.used[id] || 0) + 1
    let dmg = h.dmg * scale(d.combo - 1) * (counter ? 1.15 : 1) * (c.shock ? .6 : 1), push = h.push, lift = h.lift, stun = h.stun * (1 - .05 * min(d.combo - 1, 11)) + (counter ? 6 : 0)
    if (h.spring) { const e = a.res / 100; dmg *= 1 + .7 * e * h.spring * .7; push *= 1 + .6 * e; stun += 8 * e; base.spring = e; a.res = 0 }
    if (d.id === 'hunter') { if (d.platesOut) dmg *= 1.22; else if (d.res > 0) dmg *= .90 }
    if (d.used[id] > 2) lift = max(lift, 2.4)
    d.move = null; d.shieldUp = false; a.hitWhat = 'hit'; d.armorHit = 0
    d.stop = 0
    const stop = h.stop + (counter ? 2 : 0)
    freeze(stop, stop + (h.heavy ? 1 : 0))
    d.hitDir = wrap(atan2(-dx, -dz) - d.yaw)
    if (abs(d.hitDir) < 1.9) d.yaw = atan2(-dx, -dz)
    this.damage(d, dmg, a)
    this.gain(a, 4 + h.dmg * .11); this.gain(d, h.dmg * .07)
    if (d.id === 'outlaw') d.res = min(100, d.res + dmg * .10)
    const w = d.def.weight
    d.vx = dx * push / w; d.vz = dz * push / w
    if (h.super && !proj) { this.pair(a, d, h.super); this.emit('hit', { ...base, dmg, combo: d.combo, counter, super: true }); return }
    if (air || lift > 0 || h.kd) {
      d.vx *= .56; d.vz *= .56                                     // airborne bodies do not brake, so they start slower
      if (air) d.juggle += h.heavy ? 1.6 : 1
      d.state = 'launch'; d.play('launched', { frame: air ? 6 : 0, blend: 2 })
      d.y = max(d.y, .02)
      d.vy = air ? (lift < 0 ? lift : max(2.5, lift || 3.0) * (1 - .06 * d.juggle)) : max(lift, h.kd ? 2.6 : 0) / (.75 + .25 * w)
      if (lift < 0) d.bounce = !d.bounced && (d.bounced = true); else d.bounce = false
      if (d.juggle >= RULES.juggle || d.used[id] > 3) d.untouch = true
    } else if (h.stagger && (counter || h.dmg >= 104)) { d.state = 'stagger'; d.play('stagger'); d.timer = 40 }
    else {
      d.state = 'hit'; d.timer = Math.round(stun)
      d.play(c.part === 'head' ? 'hit_high' : c.part === 'legs' || h.level === 'low' ? 'hit_low' : 'hit_mid')
    }
    if (d.y <= .02) d.bounced = false
    this.emit(d.state === 'launch' && !air ? 'launch' : 'hit', { ...base, dmg, combo: d.combo, comboDmg: d.comboDmg, counter, air, stun })
    if (d.koed) this.finish('ko')
  }
  damage(d, v, a, chip = false) {
    v = Math.round(v * (d.def.tough || 1))
    d.comboDmg += v
    d.hp = max(chip ? 1 : 0, d.hp - v)
    if (d.id === 'hunter' && d.res > 0) {
      d.res = max(0, d.res - v * .24)
      const stage = d.res > 78 ? 0 : d.res > 56 ? 1 : d.res > 34 ? 2 : d.res > 12 ? 3 : 4
      while (d.armorStage < stage) this.emit('plate', { who: d.index, stage: ++d.armorStage, pos: d.point('chest') })
    }
    if (d.hp <= 0) { d.koed = true; if (this.rules.training) { d.hp = 1; d.koed = false } }
    return v
  }
  gain(f, v) { this.meter[f.index] = min(RULES.meter, this.meter[f.index] + v) }
  shock(a, s) {
    const d = a.foe
    if (d.y > .4 || d.invuln('strike') || a.dist() > s.r) return
    const h = { dmg: s.dmg, stun: 26, block: 16, push: s.push, lift: s.lift, level: 'mid', stop: 4, kd: true, guard: 12, fx: a.def.moves.light_1.hits[0].fx }
    this.resolve(a, d, h, { pos: [d.x, .2, d.z], part: 'legs' }, a.move, 'shock')
  }

  // -- throws and paired supers --------------------------------------------------------
  tryGrab(a, g) {
    const d = a.foe
    if (a.dist() > g.range || d.y > .02 || d.invuln('throw') || STUNNED.has(d.state) || d.state === 'block' || d.state === 'prejump' || d.state === 'down') return
    if (d.state === 'attack' && d.move?.grab && !d.partner && d.f >= d.move.grab.at[0]) { this.breakGrab(a, d); return }
    a.partner = d; d.partner = a; d.state = 'grabbed'; d.move = null; d.shieldUp = false; d.play('hit_mid', { frame: 3, blend: 4 }); d.vx = d.vz = d.vy = 0; d.combo = 1; d.comboDmg = 0
    a.grab = { g, start: a.f, x: a.x, z: a.z, yaw: a.yaw, t: 0, dist: a.dist() }
    this.emit('grab', { a: a.index, d: d.index, pos: d.point('chest') })
  }
  breakGrab(a, d) {
    for (const f of [a, d]) { f.partner = null; f.grab = null; f.state = 'recover'; f.timer = 16; f.move = null; f.play('block_hit', { blend: 3 }); f.y = 0; f.stop = 3 }
    const [x, z] = a.fwd(); a.vx = -x * 5; a.vz = -z * 5; d.vx = x * 5; d.vz = z * 5
    this.emit('escape', { pos: [(a.x + d.x) / 2, 1.3, (a.z + d.z) / 2] })
  }
  pair(a, d, id) {
    const m = a.def.moves[id]
    a.start(id, { free: true }); a.partner = d; d.partner = a
    a.stop = d.stop = 12
    d.state = 'grabbed'; d.y = 0; d.vx = d.vy = d.vz = 0
    a.grab = { g: { ...m.paired, super: true }, start: 0, x: a.x, z: a.z, yaw: a.yaw, dist: a.dist(), t: 0 }
    a.grab.script = [...m.paired.victim]
    this.emit('super', { a: a.index, d: d.index, id: a.id, name: m.name })
  }
  pairs() {
    for (const a of this.fighters) {
      const d = a.partner, q = a.grab
      if (!d || !q || a.stop > 0) continue
      const g = q.g, f = a.f
      if (g.super) {
        while (q.script.length && q.script[0][0] <= f) { const [, clip, bl] = q.script.shift(); d.play(clip, { blend: bl, frame: clip === 'launched' ? 3 : 0 }) }
        const want = q.dist + (g.dist - q.dist) * clamp(f / 10, 0, 1), [fx, fz] = a.fwd()
        let y = 0
        if (g.rise) { const [r0, r1, h, r2] = g.rise; if (f > r0) { const t = clamp((f - r0) / (r1 - r0), 0, 1); y = f < r2 ? h * t * t * (3 - 2 * t) + .06 * sin(f * .12) * t : max(0, h) } }
        d.x = a.x + fx * want; d.z = a.z + fz * want; d.y = y; d.yaw = wrap(a.yaw + PI)
        // keep the pair on the stage
        const r = hypot(d.x, d.z), lim = RULES.ring - .35
        if (r > lim) { const k = (r - lim) / r; a.x -= d.x * k; a.z -= d.z * k; d.x -= d.x * k; d.z -= d.z * k }
        for (const [t, dmg] of g.hits) if (t === f && q.last !== f) {
          q.last = f
          d.combo++; const v = this.damage(d, dmg * max(.6, scale(q.combo0 || 0)), a); const big = dmg >= 100
          a.stop = d.stop = big ? 9 : 3
          this.emit('superhit', { a: a.index, d: d.index, pos: d.point(big ? 'chest' : 'head'), dir: [fx, 0, fz], dmg: v, big, n: g.hits.findIndex(h => h[0] === t), fx: a.def.moves.light_1.hits[0].fx, combo: d.combo })
          if (t === g.hits[g.hits.length - 1][0]) this.release(a, d, g)
        }
        continue
      }
      // throw: tech window first
      q.t++
      if (q.t <= RULES.throwEscape && g.escape !== false && d.input.both('L', 'G', 12)) { this.breakGrab(a, d); continue }
      const t = f - q.start, P = g.path, tt = clamp((f - 0), 0, 999)
      let i = 0
      while (i < P.length - 2 && P[i + 1][0] < f) i++
      const u = clamp((f - P[i][0]) / max(1, P[i + 1][0] - P[i][0]), 0, 1), s = u * u * (3 - 2 * u)
      const L = k => P[i][k] + (P[i + 1][k] - P[i][k]) * s
      const w = a.toWorld(L(1), L(2), L(3)), k = clamp(t / 5, 0, 1)
      d.x += (w[0] - d.x) * k; d.y = max(0, L(2)) * k; d.z += (w[2] - d.z) * k
      d.yaw = atan2(a.x - d.x, a.z - d.z)
      if (g.spin && f > g.spin[0] && f < g.spin[1]) { const h = (f - g.spin[0]) / (g.spin[1] - g.spin[0]) * 2 * PI, R = .85, [fx, fz] = a.fwd(); d.x = a.x + R * sin(a.yaw + h); d.z = a.z + R * cos(a.yaw + h); d.yaw = wrap(a.yaw + h + PI) }
      if (L(2) > .12 && d.clipName !== 'launched') d.play('launched', { frame: 4, blend: 6 })
      for (const [at, dmg] of g.hits) if (at === f && q.last !== f) {
        q.last = f
        const v = this.damage(d, dmg, a); d.combo++
        a.stop = d.stop = at >= g.release - 2 ? 6 : 3
        this.emit('hit', { a: a.index, d: d.index, pos: d.point('chest'), dir: [...a.fwd()].reduce((o, q, i) => { o[i * 2] = q; return o }, [0, 0, 0]), dmg: v, heavy: dmg > 60, fx: a.def.moves.light_1.hits[0].fx, part: 'body', combo: d.combo, throw: true })
      }
      if (f >= g.release) this.release(a, d, g)
    }
  }
  release(a, d, g) {
    const back = !g.super && g.path[g.path.length - 1][1] < 0, [fx, fz] = a.fwd(), s = back ? -1 : 1
    a.partner = d.partner = null; a.grab = null
    d.state = 'launch'; d.play('launched', { frame: 8, blend: 3 }); d.vx = fx * g.push * s * .6; d.vz = fz * g.push * s * .6; d.vy = g.lift; d.y = max(d.y, .05); d.untouch = true
    a.hitWhat = 'hit'
    this.emit('release', { a: a.index, d: d.index, super: !!g.super })
    if (d.koed) this.finish('ko')
  }
  endPair(a) { if (a.partner && a.grab) this.release(a, a.partner, a.grab.g) }

  // -- projectiles --------------------------------------------------------------------------
  spawn(a, kind) {
    const [fx, fz] = a.fwd(), d = a.foe, id = ++this.serial
    const at = (f, u, l = 0) => a.toWorld(f, u, l)
    const base = { id, kind, owner: a.index, t: 0, dead: false, hit: false, dx: fx, dz: fz, vx: 0, vz: 0, vy: 0, yaw: a.yaw }
    let p
    if (kind === 'crescent') { const s = at(.95, 1.12); p = { x: s[0], y: s[1], z: s[2], vx: fx * 7.4, vz: fz * 7.4, r: .20, h: .55, life: 46, rec: { dmg: 62, stun: 22, block: 16, push: 3.0, lift: 0, level: 'mid', stop: 4, fx: 'ink', guard: 20 } } }
    else if (kind === 'stroke') { const s = at(1.15, 1.25); p = { x: s[0], y: s[1], z: s[2], r: .62, h: .12, life: 40, arm: 9, rec: { dmg: 34, stun: 24, block: 14, push: 3.4, lift: 0, level: 'mid', stop: 3, fx: 'ink', guard: 10 } } }
    else if (kind === 'fist') {
      const s = a.point('hand_l'), ty = d.y > .3 ? d.y + .9 : 1.28, dist = max(.8, hypot(d.x - s[0], d.z - s[2])), sl = clamp((ty - s[1]) / dist, -.25, .75), n = sqrt(1 + sl * sl)
      p = { x: s[0], y: s[1], z: s[2], vx: fx * 10.5 / n, vz: fz * 10.5 / n, vy: 10.5 * sl / n, r: .17, h: 0, life: 200, home: false, ox: s[0], oz: s[2], oy: s[1], reach: 3.7, rec: { dmg: 78, stun: 26, block: 17, push: 3.2, lift: d.y > .3 ? 3.0 : 0, level: 'mid', stop: 5, heavy: true, fx: 'spark', guard: 26 } }
      a.arm = id
    } else if (kind === 'plates') { p = { x: a.x, y: a.y + 1.1, z: a.z, r: .1, h: 0, life: 30, back: 16, rec: { dmg: 30, stun: 20, block: 12, push: -2.2, lift: 0, level: 'mid', stop: 3, fx: 'spark', guard: 10 } }; a.platesOut = id }
    else if (kind === 'lance') { const s = a.point('palm_r'); p = { x: s[0], y: s[1], z: s[2], len: 0, max: 3.5, r: .13, h: 0, life: 17, vx: fx * .001, vz: fz * .001, rec: { dmg: 60, stun: 25, block: 18, push: 4.0, lift: 0, level: 'mid', stop: 4, fx: 'water', guard: 24 } } }
    this.projectiles.push({ ...base, ...p })
    this.emit('cast', { kind, id, pos: [p.x, p.y, p.z], dir: [fx, 0, fz], who: a.index })
  }
  segment(p) {
    if (p.kind === 'lance') return [[p.x, p.y, p.z], [p.x + p.dx * p.len, p.y, p.z + p.dz * p.len]]
    if (p.kind === 'crescent') return [[p.x, p.y - p.h, p.z], [p.x, p.y + p.h, p.z]]
    if (p.kind === 'stroke') return [[p.x - p.dz * .5, p.y, p.z + p.dx * .5], [p.x + p.dz * .5, p.y, p.z - p.dx * .5]]
    return [[p.x, p.y, p.z], [p.x, p.y, p.z]]
  }
  fly() {
    for (const p of this.projectiles) {
      const a = this.fighters[p.owner], d = this.fighters[1 - p.owner]
      if (a.stop > 0 && p.kind !== 'crescent') continue
      p.t++; p.px = p.x; p.py = p.y; p.pz = p.z
      if (p.kind === 'fist') {
        const e = a.point('elbow_l')
        if (!p.home && (hypot(p.x - p.ox, p.z - p.oz) > p.reach || p.t > 26 || p.hit)) { if (p.hit && p.t < 60 && !p.hold) p.hold = 5; if (p.hold > 1) { p.hold--; continue } p.home = true }
        if (STUNNED.has(a.state) || a.state === 'down') { p.home = false; p.dropped = true }
        if (p.dropped) { p.vy -= 25 * DT; p.y += p.vy * DT; if (p.y < .1) { p.y = .1; p.vy = 0; p.vx *= .8; p.vz *= .8 } p.x += p.vx * DT; p.z += p.vz * DT; if (!STUNNED.has(a.state) && a.state !== 'down' && (p.t > 110 || hypot(a.x - p.x, a.z - p.z) < 1.0)) { p.dropped = false; p.home = true } p.dead = false; continue }
        if (p.home) {
          const dx = e[0] - p.x, dy = e[1] - p.y, dz = e[2] - p.z, n = hypot(dx, dy, dz), v = min(n, .10 + p.t * .0045)
          p.x += dx / n * v; p.y += dy / n * v; p.z += dz / n * v
          if (n < .34) { p.dead = true; a.arm = 0; this.emit('catch', { who: a.index, pos: [...e] }) }
          continue
        }
        p.x += p.vx * DT; p.y += p.vy * DT; p.z += p.vz * DT
      } else if (p.kind === 'plates') {
        p.x = a.x; p.z = a.z; p.y = a.y + 1.1
        const t = p.t; p.r = t < 12 ? .4 + t * .13 : t < p.back ? 1.95 : max(.35, 1.95 - (t - p.back) * .13)
        if (t >= p.life - 1) { a.platesOut = 0; a.res = min(100, a.res + 12); this.emit('recall', { who: a.index, pos: [p.x, p.y, p.z] }) }
        if (t < p.back) continue
      } else if (p.kind === 'lance') { p.len = min(p.max, p.len + (p.t < 9 ? .62 : 0)); const s = a.state === 'attack' ? a.point('palm_r') : null; if (!s) { p.dead = true; continue } p.x = s[0]; p.y = s[1]; p.z = s[2] }
      else { p.x += p.vx * DT; p.z += p.vz * DT }
      if (p.t >= p.life) { p.dead = true; continue }
      if (p.kind === 'crescent' && hypot(p.x, p.z) > RULES.ring + 1.5) { p.dead = true; continue }
      if (p.hit || p.t < (p.arm || 0)) continue
      // against the other side's projectile
      for (const o of this.projectiles) if (o.owner !== p.owner && !o.dead && !p.dead && !o.hit && !o.home && !p.home && o.kind !== 'plates' && p.kind !== 'plates' && o.kind !== 'stroke' && p.kind !== 'stroke') {
        const m = [0, 0, 0]
        if (segseg(...this.segment(p), ...this.segment(o), m) < (p.r + o.r + .12) ** 2) { for (const q of [p, o]) { q.hit = true; if (q.kind !== 'fist') q.dead = true } this.emit('clash', { pos: m, kinds: [p.kind, o.kind] }) }
      }
      if (p.dead || p.hit || d.invuln('proj') || d.invuln('strike')) continue
      let c = null
      if (p.kind === 'plates') { const dd = hypot(d.x - p.x, d.z - p.z); if (abs(dd - p.r) < .4 && d.y < 1.5) c = { pos: d.point('chest'), part: 'body' } } else {
        const m = [0, 0, 0], [s0, s1] = this.segment(p), from = [s0[0] - p.vx * DT, s0[1], s0[2] - p.vz * DT]
        for (const u of d.hurt(this._h2 || (this._h2 = []))) for (const [q0, q1] of [[s0, s1], [from, s0]]) if (!c && segseg(q0, q1, u.a, u.b, m) < (p.r + u.r) ** 2) c = { pos: [...m], part: u.part }
      }
      if (!c) continue
      if (d.state === 'attack' && d.move?.reflect && d.f >= d.move.trap[0] && d.f <= d.move.trap[1] && p.kind !== 'lance') { p.owner = d.index; p.dx = -p.dx; p.dz = -p.dz; p.vx = -p.vx * 1.2; p.vz = -p.vz * 1.2; p.t = 0; this.emit('reflect', { pos: c.pos, who: d.index, id: p.id }); if (p.kind === 'fist') { p.owner = a.index; p.home = true } continue }
      p.hit = true
      const keep = a.hitWhat
      this.resolve(a, d, { heavy: false, kd: false, ...p.rec }, c, null, p.kind, p)
      if (p.kind !== 'fist' && p.kind !== 'lance' && p.kind !== 'plates') p.dead = true
      if (keep && !a.hitWhat) a.hitWhat = keep
    }
    for (const p of this.projectiles) if (p.dead) { this.emit('gone', { id: p.id, kind: p.kind, pos: [p.x, p.y, p.z], hit: p.hit }); const a = this.fighters[p.owner]; if (p.kind === 'fist' && a.arm === p.id) a.arm = 0 }
    this.projectiles = this.projectiles.filter(p => !p.dead)
  }

  /** Compact digest used by tests and the replay verifier. */
  hash() {
    let h = 2166136261
    const add = v => { h ^= Math.round(v * 1000) | 0; h = Math.imul(h, 16777619) }
    for (const f of this.fighters) { for (const v of [f.x, f.y, f.z, f.yaw, f.hp, f.guard, f.res, f.f, f.stop, f.wins]) add(v); for (let i = 0; i < f.clipName.length; i++) add(f.clipName.charCodeAt(i)) }
    add(this.meter[0]); add(this.meter[1]); add(this.projectiles.length); add(this.timer)
    return h >>> 0
  }
}
