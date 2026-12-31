// On-screen controls for phones and tablets: a stick to move, and nine buttons that say in words what they do.
// They write the same bit mask as every other device.
import { IN } from '../sim/input.js'
import { word } from './words.js'

// [button, column from the right, row from the bottom, family]
const B = [['G', 2, 2, 'safe'], ['S', 1, 2, 'hit'], ['H+S', 0, 2, 'super'], ['J', 2, 1, 'safe'], ['L', 1, 1, 'hit'], ['H', 0, 1, 'hit'], ['d', 2, 0, 'safe'], ['D', 1, 0, 'safe'], ['L+G', 0, 0, 'hit']]
const bitsOf = k => k === 'd' ? IN.DOWN : k.split('+').reduce((b, q) => b | IN[q], 0)
/** Duck stays held when the thumb goes on to an attack, and Block when it goes on to Special, so one thumb can do the two-button moves. */
const joins = (a, b) => a?.k === 'd' ? ['L', 'H', 'S'].includes(b.k) : a?.k === 'G' && b.k === 'S'
const LATE = .3, STAY = .18                                  // seconds: how long after Duck an attack still counts as low, and how long the pair is kept together

export class Touch {
  constructor(root, input) {
    this.input = input; this.has = matchMedia('(pointer:coarse)').matches; this.dir = 0; this.t = 0; this.fingers = new Map(); this.ducked = -9; this.keep = { bits: 0, until: 0 }
    this.el = document.createElement('div'); this.el.className = 'touch'; this.el.innerHTML = '<div class="pad" aria-hidden="true"><b></b><b></b><b></b><b></b><i></i></div><div class="btns"></div><button class="stop" type="button">Pause</button>'; root.append(this.el)
    const pad = this.el.querySelector('.pad'), dot = this.dot = pad.querySelector('i'), move = e => { const r = pad.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1, m = Math.hypot(x, y), k = Math.min(1, m) / (m || 1) * r.width * .31; dot.style.transform = `translate(${x * k}px,${y * k}px)`; this.dir = 0; if (m > .28) { if (x > .38 * m) this.dir |= IN.RIGHT; if (x < -.38 * m) this.dir |= IN.LEFT; if (y > .5 * m) this.dir |= IN.DOWN; if (y < -.5 * m) this.dir |= IN.UP } this.push() }, rest = () => { this.dir = 0; dot.style.transform = ''; this.push() }
    pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); move(e) }); pad.addEventListener('pointermove', e => { if (pad.hasPointerCapture(e.pointerId)) move(e) }); for (const n of ['pointerup', 'pointercancel']) pad.addEventListener(n, rest)
    const box = this.el.querySelector('.btns'); this.keys = B.map(([k, c, r, f]) => { const el = document.createElement('button'); el.type = 'button'; el.tabIndex = -1; el.className = f; el.textContent = word(k); el.style.setProperty('--c', c); el.style.setProperty('--r', r); box.append(el); return { k, el, bits: bitsOf(k), duo: k.length > 1 } }); this.duck = this.keys.find(q => q.k === 'd'); this.sup = this.keys.find(q => q.k === 'H+S')
    /** The nearest button within reach, so the gaps between them are never dead. */
    const at = e => { let best = null, d = 1.42; for (const q of this.keys) { const r = q.el.getBoundingClientRect(), m = Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2) / (r.width / 2); if (m < d) { d = m; best = q } } return best }
    const on = (e, first) => { const f = this.fingers.get(e.pointerId) || {}, q = at(e); if (!q || q === f.q) return; const from = first ? (this.t - this.ducked < LATE ? this.duck : null) : f.with || f.q, w = joins(from, q) ? from : null; if (w) this.keep = { bits: w.bits, until: this.t + STAY }; this.fingers.set(e.pointerId, { q, with: w }); this.input.poke.bits |= q.bits | (w?.bits || 0); if (q.duo) this.input.poke.duo |= q.bits; this.push() }
    const off = e => { const f = this.fingers.get(e.pointerId); if (!f) return; if (f.q.k === 'd') this.ducked = this.t; this.fingers.delete(e.pointerId); this.push() }
    box.addEventListener('pointerdown', e => { e.preventDefault(); box.setPointerCapture(e.pointerId); on(e, true) }); box.addEventListener('pointermove', e => { if (this.fingers.has(e.pointerId)) on(e) }); for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) box.addEventListener(n, off)
    this.el.querySelector('.stop').addEventListener('click', () => this.input.menu.push({ a: 'start', dev: 'touch' })); this.el.addEventListener('contextmenu', e => e.preventDefault())
  }
  push() {
    let bits = this.dir, duo = 0; const lit = new Set(); for (const f of this.fingers.values()) { bits |= f.q.bits | (f.with?.bits || 0); if (f.q.duo) duo |= f.q.bits; lit.add(f.q); if (f.with) lit.add(f.with) }
    if (this.t < this.keep.until) bits |= this.keep.bits; this.input.touch.bits = bits; this.input.touch.duo = duo; for (const q of this.keys) if (q.on !== lit.has(q)) { q.on = lit.has(q); q.el.classList.toggle('dn', q.on) }
  }
  update(g, dt) {
    this.t += dt; const on = this.has && this.input.last === 'touch' && g.s === 'fight' && !g.slate.open
    if (on !== this.on) { this.on = on; this.el.classList.toggle('in', on); g.ui.classList.toggle('thumbs', on); if (!on) { this.fingers.clear(); this.dir = this.keep.until = 0; this.dot.style.transform = ''; this.push() } } if (!on) return
    if (this.id !== g.ids[0]) { this.id = g.ids[0]; for (const q of this.keys) q.el.textContent = word(q.k, this.id) }
    const full = g.world.meter[0] >= 100; if (full !== this.full) { this.full = full; this.sup.el.classList.toggle('full', full) } this.push()
  }
}
