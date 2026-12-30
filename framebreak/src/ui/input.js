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
    this.down = new Set(); this.tap = new Set(); this.menu = []; this.listeners = {}; this.padSeat = {}; this.touch = [0, 0]; this.prev = {}; this.rep = {}; this.last = 'keyboard'; this.lastPad = null; this.solo = true; this.onePadSeat = 1
    target.addEventListener('keydown', e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return
      this.last = 'keyboard'; if (!e.repeat) { this.down.add(e.code); this.tap.add(e.code) }
      if (this.capture?.(e)) { e.preventDefault(); return }
      const m = MENU_KEYS[e.code]; if (m && (!e.repeat || /up|down|left|right/.test(m))) this.menu.push({ a: m, dev: KEYS.two[e.code] && !KEYS.one[e.code] && e.code !== 'Enter' ? 'kb2' : 'kb', code: e.code })
      this.emit('key', e); if (KEYS.one[e.code] || KEYS.two[e.code] || m) { if (!/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName || '')) e.preventDefault() }
    })
    target.addEventListener('keyup', e => this.down.delete(e.code)); target.addEventListener('blur', () => { this.down.clear(); this.emit('blur') })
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
    const out = [this.touch[0], this.touch[1]], held = c => this.down.has(c) || this.tap.has(c)
    for (const c in KEYS.one) if (held(c)) out[0] |= BITS(KEYS.one[c])
    for (const c in KEYS.two) if (held(c)) out[this.solo ? 0 : 1] |= BITS(KEYS.two[c])
    for (const p of this.pads()) {
      let b = 0; for (const i in PAD) if (p.buttons[i]?.pressed || p.buttons[i]?.value > .4) b |= BITS(PAD[i])
      const x = p.axes[0] || 0, y = p.axes[1] || 0, m = Math.hypot(x, y); if (m > .42) { const a = Math.atan2(y, x), o = Math.round(a / (Math.PI / 4)); if ([0, 1, -1].includes(o)) b |= IN.RIGHT; if ([4, -4, 3, -3].includes(o)) b |= IN.LEFT; if ([1, 2, 3].includes(o)) b |= IN.DOWN; if ([-1, -2, -3].includes(o)) b |= IN.UP }
      if (b) { this.last = 'pad'; this.lastPad = p.index } out[this.seatOf(p.index)] |= b
    }
    this.tap.clear()
    for (let i = 0; i < 2; i++) { if ((out[i] & 3) === 3) out[i] &= ~3; if ((out[i] & 12) === 12) out[i] &= ~12 }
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
  flush() { this.menu.length = 0; this.tap.clear() }
  rumble(seat, power, ms = 90) { for (const p of this.pads()) if (this.seatOf(p.index) === seat) p.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: Math.min(1, power), weakMagnitude: Math.min(1, power * .6) }).catch?.(() => { }) }
}
/** Label for a command on the device in use. */
export const LABEL = { keyboard: { L: 'J', H: 'K', S: 'L', G: 'I', J: 'Space', D: 'Shift', 'L+G': 'U', 'H+S': 'O', ok: 'Enter', back: 'Esc', move: 'W A S D' }, pad: { L: 'X', H: 'Y', S: 'B', G: 'RB', J: 'A', D: 'LB', 'L+G': 'LT', 'H+S': 'RT', ok: 'A', back: 'B', move: 'Stick' } }
