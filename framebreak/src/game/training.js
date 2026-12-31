// Training: measured frame data, drawn hit volumes, input history, dummy behaviour. Everything is read from the running simulation.
import * as THREE from 'three'
import { DUMMY_MODES } from '../sim/ai.js'
import { IN } from '../sim/input.js'
import { word, moveName } from '../ui/words.js'

const COL = { hurt: [.35, .72, 1.0], hit: [1.0, .22, .12], push: [.95, .80, .30], proj: [1.0, .5, .1] }, ARROW = ['', '←', '→', '', '↑', '↖', '↗', '', '↓', '↙', '↘', ''], BTN = [['L', 16], ['H', 32], ['S', 64], ['G', 128], ['J', 256], ['D', 512]], MODE = { stand: 'Stands still', crouch: 'Ducks', jump: 'Jumps', guard: 'Blocks', 'guard low': 'Blocks low', 'guard after hit': 'Blocks after a hit', 'tech throws': 'Breaks out of grabs', cpu: 'Fights back' }
const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), u = new THREE.Vector3(), v = new THREE.Vector3(), w = new THREE.Vector3()

export class Training {
  constructor(game) {
    this.game = game; this.on = false; this.set = { dummy: 'stand', meter: true, boxes: true, data: true, inputs: true, speed: 1 }; const g = this.g = new THREE.BufferGeometry(); this.N = 5200; this.P = new Float32Array(this.N * 3); this.C = new Float32Array(this.N * 3); g.setAttribute('position', new THREE.BufferAttribute(this.P, 3)); g.setAttribute('color', new THREE.BufferAttribute(this.C, 3))
    this.lines = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ vertexColors: true, depthTest: false, transparent: true, toneMapped: false })); this.lines.frustumCulled = false; this.lines.renderOrder = 50; this.lines.visible = false; game.scene.add(this.lines)
    this.sheet = document.createElement('div'); this.sheet.className = 'sheet'; this.sheet.hidden = true; this.hist = document.createElement('div'); this.hist.className = 'inputs'; this.hist.hidden = true; this.hist.setAttribute('aria-hidden', 'true'); game.ui.append(this.sheet, this.hist)
  }
  begin(match, show) { this.on = true; this.match = match; this.show = show; this.w = match.world; this.last = null; this.row = []; this.best = { hits: 0, dmg: 0 }; this.combo = null; this.track = null; this.sync() }
  end() { this.on = false; this.lines.visible = false; this.sheet.hidden = this.hist.hidden = true }
  sync() { this.sheet.hidden = !this.on || !this.set.data; this.hist.hidden = !this.on || !this.set.inputs; this.w.rules.infinite = this.set.meter; const d = this.match.brains[1]; if (d) d.mode = this.set.dummy }
  reset() { this.w.newRound(false); this.show.tick(this.w.events.filter(e => e.t === 'round')); this.game.dir.release(0); this.w.events.length = 0; this.game.audio.play('ui_ok', { gain: .5 }) }
  items() {
    const s = this.set, flip = (k, t, hint) => ({ label: t, hint, value: () => s[k] ? 'On' : 'Off', left: () => { s[k] = !s[k]; this.sync() }, right: () => { s[k] = !s[k]; this.sync() } }), L = DUMMY_MODES, V = [1, .5, .25, .1]
    return [{ label: 'Dummy', hint: 'What the other fighter does.', value: () => MODE[s.dummy] || s.dummy, left: () => { s.dummy = L[(L.indexOf(s.dummy) + L.length - 1) % L.length]; this.sync() }, right: () => { s.dummy = L[(L.indexOf(s.dummy) + 1) % L.length]; this.sync() } }, { label: 'Speed', hint: 'Slow the test down.', value: () => `${s.speed * 100}%`, left: () => { s.speed = V[Math.min(3, V.indexOf(s.speed) + 1)] }, right: () => { s.speed = V[Math.max(0, V.indexOf(s.speed) - 1)] } }, flip('meter', 'Endless meter'), flip('boxes', 'Hit volumes', 'Red strikes, blue can be struck, yellow cannot overlap.'), flip('data', 'Frame data'), flip('inputs', 'Input history'), { label: 'Reset positions', hint: 'Backspace does this at any time.', act: () => { this.reset(); this.game.slate.menu.back() } }]
  }
  tick(events) {
    const [A, B] = this.w.fighters, bits = A.input.now, l = this.row[0]; if (!l || l.bits !== bits) { this.row.unshift({ bits, n: 1 }); this.row.length = Math.min(this.row.length, 16) } else l.n++
    for (const e of events) {
      if (e.t === 'move' && e.who === 0) { const m = A.def.moves[e.id], h = m.hits; this.last = { id: e.id, name: moveName(e.id, m, A.def.id), start: h[0]?.at[0] ?? m.spawn?.[0].at ?? m.grab?.at[0] ?? (m.shield || m.trap || m.absorb)?.[0], active: h.length ? h[h.length - 1].at[1] - h[0].at[0] + 1 : m.grab ? m.grab.at[1] - m.grab.at[0] + 1 : 0, total: A.clip.frames, dmg: h.reduce((s, q) => s + q.dmg, 0), level: h[0]?.level, adv: null, res: null }; this.track = { state: 0 } }
      if ((e.t === 'hit' || e.t === 'launch' || e.t === 'block') && e.a === 0 && this.last) { this.last.res = e.t === 'block' ? 'guard' : 'hit'; this.last.real = e.dmg; this.track = { state: 1, a: null, b: null, t: 0 } }
      if ((e.t === 'hit' || e.t === 'launch' || e.t === 'superhit') && e.a === 0) { this.combo = { n: e.combo, dmg: B.comboDmg }; if (B.comboDmg >= this.best.dmg) this.best = { hits: e.combo, dmg: B.comboDmg } }
    }
    const T = this.track; if (T?.state === 1) { T.t++; const free = f => f.state === 'idle' || (f.state === 'land' && f.timer <= 1); if (T.a === null && free(A)) T.a = T.t; if (T.b === null && free(B)) T.b = T.t; if (T.a !== null && T.b !== null) { this.last.adv = T.b - T.a; T.state = 2 } else if (T.t > 240) T.state = 2 }
    this.dirty = true
  }
  frame() {
    if (!this.on) return; if (this.dirty) { this.dirty = false; this.text() } this.lines.visible = this.set.boxes; if (!this.set.boxes) return; this.n = 0; const W = this.w, cam = this.game.camera.position
    for (const f of W.fighters) { const alive = !f.invuln('strike'); for (const h of f.hurt([])) this.capsule(h.a, h.b, h.r, alive ? COL.hurt : [.45, .45, .5], cam); this.ring(f.x, .02 + f.y, f.z, f.def.radius, COL.push); if (f.state === 'attack' && f.move) for (const h of f.move.hits) if (f.f >= h.at[0] && f.f <= h.at[1]) { const s = Math.sin(f.yaw), k = Math.cos(f.yaw); let prev = null; for (const n of h.pts) { const p = f.point(n), q = h.reach ? [p[0] + s * h.reach, p[1], p[2] + k * h.reach] : p; this.capsule(p, q, h.r, COL.hit, cam); if (prev && /tip|mid|guard/.test(n)) this.capsule(prev, p, h.r, COL.hit, cam); prev = /tip|mid/.test(n) ? p : null } } }
    for (const p of W.projectiles) if (!p.hit) { const [s0, s1] = W.segment(p); if (p.kind === 'plates') this.ring(p.x, p.y, p.z, p.r, COL.proj); else this.capsule(s0, s1, p.r, COL.proj, cam) }
    this.g.setDrawRange(0, this.n); this.g.attributes.position.needsUpdate = this.g.attributes.color.needsUpdate = true
  }
  seg(p, q, col) { if (this.n + 2 > this.N) return; const i = this.n * 3; p.toArray(this.P, i); q.toArray(this.P, i + 3); for (let k = 0; k < 2; k++) this.C.set(col, i + k * 3); this.n += 2 }
  /** Outline of a capsule as seen from the camera. */
  capsule(p, q, r, col, cam) { a.set(...p); b.set(...q); c.copy(a).add(b).multiplyScalar(.5); w.copy(cam).sub(c).normalize(); u.copy(b).sub(a); u.addScaledVector(w, -u.dot(w)); if (u.lengthSq() < 1e-6) u.set(w.z, 0, -w.x); u.normalize(); v.crossVectors(w, u); const pt = (o, t) => new THREE.Vector3().copy(o).addScaledVector(v, Math.cos(t) * r).addScaledVector(u, Math.sin(t) * r); const N = 9; let last = null, first = null; for (let i = 0; i <= N; i++) { const z = pt(b, i / N * Math.PI); if (last) this.seg(last, z, col); else first = z; last = z } for (let i = 0; i <= N; i++) { const z = pt(a, Math.PI + i / N * Math.PI); this.seg(last, z, col); last = z } this.seg(last, first, col) }
  ring(x, y, z, r, col) { let l = null; for (let i = 0; i <= 28; i++) { const t = i / 28 * 6.2832, p = new THREE.Vector3(x + Math.cos(t) * r, y, z + Math.sin(t) * r); if (l) this.seg(l, p, col); l = p } }
  text() {
    if (this.set.data) { const l = this.last, sg = n => n === null || n === undefined ? '…' : n > 0 ? `<span class="good">+${n}</span>` : n < 0 ? `<span class="bad">${n}</span>` : '0', R = [['Startup', l?.start ?? '–'], ['Active', l?.active || '–'], ['Recovery', l && l.start !== undefined ? Math.max(0, l.total - l.start - l.active) : l?.total ?? '–'], ['Height', l?.level ?? '–'], ['Damage', l?.real ? (l.dmg > l.real + 1 ? `${Math.round(l.real)} of ${l.dmg}` : Math.round(l.real)) : l?.dmg || '–'], [l?.res === 'guard' ? 'On block' : 'On hit', l?.res ? sg(l.adv) : '–'], ['Combo', this.combo ? `${this.combo.n} for ${Math.round(this.combo.dmg)}` : '–'], ['Best', this.best.hits ? `${this.best.hits} for ${Math.round(this.best.dmg)}` : '–']]; const h = `<b>${(l?.name || 'Waiting for a move').replace(/^./, q => q.toUpperCase())}</b><table>${R.map(([k, q]) => `<tr><td>${k}</td><td>${q}</td></tr>`).join('')}</table>`; if (h !== this.h) this.sheet.innerHTML = this.h = h }
    if (this.set.inputs) this.hist.innerHTML = this.row.map(r => `<div><span>${Math.min(99, r.n)}</span>${ARROW[r.bits & 15] || (r.bits & 15 ? '' : '·')} ${BTN.filter(q => r.bits & q[1]).map(q => word(q[0], this.game.ids?.[0])).join(' + ')}</div>`).join('')
  }
}
