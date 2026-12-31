// Keyboard, gamepads and touch become one bit mask per seat per tick, plus menu events with repeat.
import { IN } from '../sim/input.js'

export const KEYS = {
  one: { KeyA: 'LEFT', KeyD: 'RIGHT', KeyW: 'UP', KeyS: 'DOWN', Space: 'J', ShiftLeft: 'D', KeyJ: 'L', KeyK: 'H', KeyL: 'S', KeyI: 'G', KeyU: 'L+G', KeyO: 'H+S' },
  two: { ArrowLeft: 'LEFT', ArrowRight: 'RIGHT', ArrowUp: 'UP', ArrowDown: 'DOWN', Numpad0: 'J', NumpadDecimal: 'D', Numpad1: 'L', Numpad2: 'H', Numpad3: 'S', Numpad4: 'G', Numpad5: 'L+G', Numpad6: 'H+S', Enter: 'J', ShiftRight: 'D', Comma: 'L', Period: 'H', Slash: 'S', Quote: 'G' }
}
export const PAD = { 0: 'J', 1: 'S', 2: 'L', 3: 'H', 4: 'D', 5: 'G', 6: 'L+G', 7: 'H+S', 12: 'UP', 13: 'DOWN', 14: 'LEFT', 15: 'RIGHT' }
const BITS = s => s.split('+').reduce((b, k) => b | IN[k], 0)
const MENU_KEYS = { ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', Enter: 'ok', NumpadEnter: 'ok', Space: 'ok', KeyJ: 'ok', Escape: 'back', Backspace: 'back', KeyK: 'back' }
const MENU_PAD = { 0: 'ok', 1: 'back', 9: 'start', 12: 'up', 13: 'down', 14: 'left', 15: 'right' }

export class Input {
  constructor(target = window) {
    this.down = new Set(); this.tap = new Set(); this.menu = []; this.listeners = {}; this.padSeat = {}; this.touch = { bits: 0, duo: 0 }; this.poke = { bits: 0, duo: 0 }; this.duo = [0, 0]; this.sent = [0, 0]; this.again = [0, 0]; this.prev = {}; this.rep = {}; this.last = globalThis.matchMedia?.('(pointer:coarse)').matches ? 'touch' : 'keyboard'; this.lastPad = null; this.solo = true; this.onePadSeat = 1
    target.addEventListener('keydown', e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const m = MENU_KEYS[e.code]; if (m || KEYS.one[e.code] || KEYS.two[e.code]) this.last = 'keyboard'; if (!e.repeat) { this.down.add(e.code); this.tap.add(e.code) }
      if (this.capture?.(e)) { e.preventDefault(); return }
      if (m && (!e.repeat || /up|down|left|right/.test(m))) this.menu.push({ a: m, dev: KEYS.two[e.code] && !KEYS.one[e.code] && e.code !== 'Enter' ? 'kb2' : 'kb', code: e.code })
      this.emit('key', e); if (KEYS.one[e.code] || KEYS.two[e.code] || m) { if (!/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName || '')) e.preventDefault() }
    })
    target.addEventListener('keyup', e => this.down.delete(e.code)); target.addEventListener('blur', () => { this.down.clear(); this.emit('blur') })
    target.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') this.last = 'touch' }, { capture: true })
    target.addEventListener('gamepadconnected', e => this.emit('pad', { on: true, index: e.gamepad.index, id: e.gamepad.id })); target.addEventListener('gamepaddisconnected', e => { this.emit('pad', { on: false, index: e.gamepad.index, id: e.gamepad.id, seat: this.seatOf(e.gamepad.index) }) })
  }
  on(k, f) { (this.listeners[k] ||= []).push(f) }
  emit(k, v) { for (const f of this.listeners[k] || []) f(v) }
  pads() { try { return [...(this.source?.() || navigator.getGamepads?.() || [])].filter(Boolean) } catch { return [] } }
  /** Which player a pad plays for: alone it serves player one, in versus a single pad is player two unless swapped in Options. */
  seatOf(index) { const p = this.pads().map(q => q.index), all = [...new Set([...p, ...Object.keys(this.padSeat).map(Number)])].sort((a, b) => a - b); if (this.solo) return 0; if (this.padSeat[index] !== undefined) return this.padSeat[index]; return p.length <= 1 ? this.onePadSeat : all.indexOf(index) % 2 }
  claim(index, seat) { this.padSeat[index] = seat }
  /** Bits for both seats this tick. Quick taps shorter than one tick are never lost. */
  read() {
    const out = [this.touch.bits | this.poke.bits, 0], duo = [this.touch.duo | this.poke.duo, 0], held = c => this.down.has(c) || this.tap.has(c), add = (i, s) => { const b = BITS(s); out[i] |= b; if (s.includes('+')) duo[i] |= b }
    for (const c in KEYS.one) if (held(c)) add(0, KEYS.one[c])
    for (const c in KEYS.two) if (held(c)) add(this.solo ? 0 : 1, KEYS.two[c])
    for (const p of this.pads()) {
      let b = 0; const seat = this.seatOf(p.index); for (const i in PAD) if (p.buttons[i]?.pressed || p.buttons[i]?.value > .4) { b = 1; add(seat, PAD[i]) }
      const x = p.axes[0] || 0, y = p.axes[1] || 0, m = Math.hypot(x, y); if (m > .42) { const o = Math.round(Math.atan2(y, x) / (Math.PI / 4)); b = 1; if ([0, 1, -1].includes(o)) out[seat] |= IN.RIGHT; if ([4, -4, 3, -3].includes(o)) out[seat] |= IN.LEFT; if ([1, 2, 3].includes(o)) out[seat] |= IN.DOWN; if ([-1, -2, -3].includes(o)) out[seat] |= IN.UP }
      if (b) { this.last = 'pad'; this.lastPad = p.index }
    }
    this.tap.clear(); this.poke.bits = this.poke.duo = 0
    for (let i = 0; i < 2; i++) {
      // Grab pressed while Block is already held: let go of both for one tick, so the fight sees them arrive together
      const fresh = duo[i] & ~this.duo[i]; this.duo[i] = duo[i]; out[i] |= this.again[i]; this.again[i] = 0; if (fresh & this.sent[i]) { out[i] &= ~fresh; this.again[i] = fresh }
      if ((out[i] & 3) === 3) out[i] &= ~3; if ((out[i] & 12) === 12) out[i] &= ~12; this.sent[i] = out[i]
    }
    return out
  }
  /** Menu events since the last call, including pad repeats. */
  events(now) {
    for (const p of this.pads()) {
      const x = p.axes[0] || 0, y = p.axes[1] || 0, st = {}
      for (const i in MENU_PAD) if (p.buttons[i]?.pressed) st[MENU_PAD[i]] = 1; if (x < -.6) st.left = 1; if (x > .6) st.right = 1; if (y < -.6) st.up = 1; if (y > .6) st.down = 1
      const old = this.prev[p.index] || {}, key = p.index
      for (const a in st) { const r = this.rep[key + a]; if (!old[a]) { this.rep[key + a] = now + .38; this.menu.push({ a, dev: 'pad' + p.index }); this.last = 'pad' } else if (/up|down|left|right/.test(a) && now > r) { this.rep[key + a] = now + .11; this.menu.push({ a, dev: 'pad' + p.index }) } }
      this.prev[p.index] = st
    }
    const m = this.menu; this.menu = []; return m
  }
  flush() { this.menu.length = 0; this.tap.clear(); this.poke.bits = this.poke.duo = 0; this.again = [0, 0] }
  rumble(seat, power, ms = 90) { for (const p of this.pads()) if (this.seatOf(p.index) === seat) p.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: Math.min(1, power), weakMagnitude: Math.min(1, power * .6) }).catch?.(() => { }) }
}
/** Which key or button does it, on the device in use. The words come from words.js; glass needs no keys. */
export const LABEL = {
  keyboard: { L: 'J', H: 'K', S: 'L', G: 'I', J: 'Space', D: 'Shift', d: 'S', 'L+G': 'U', 'H+S': 'O', ok: 'Enter', back: 'Esc', walk: 'A D', lr: '← →', ud: '↑ ↓' },
  pad: { L: 'X', H: 'Y', S: 'B', G: 'RB', J: 'A', D: 'LB', d: 'Stick ↓', 'L+G': 'LT', 'H+S': 'RT', ok: 'A', back: 'B', walk: 'Stick', lr: 'Stick', ud: 'Stick' },
  touch: { walk: 'Stick' }
}
