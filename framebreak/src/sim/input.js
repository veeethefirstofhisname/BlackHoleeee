// Input is one integer per player per tick. Everything (keyboard, pad, CPU, replay) speaks this.
export const IN = { LEFT: 1, RIGHT: 2, UP: 4, DOWN: 8, L: 16, H: 32, S: 64, G: 128, J: 256, D: 512 }
export const BUFFER = 6

/** Edge detection and a short buffer so a press during recovery or hit-stop is never lost. */
export class InputTrack {
  constructor() { this.now = 0; this.prev = 0; this.press = {}; this.held = {}; this.tick = 0; this.hist = []; this.lastTap = {} }
  push(bits) {
    this.prev = this.now; this.now = bits; this.tick++
    for (const k in IN) {
      const b = IN[k]
      if (bits & b) { this.held[k] = (this.held[k] || 0) + 1; if (!(this.prev & b)) { this.lastTap[k] = this.press[k] ?? -99; this.press[k] = this.tick } } else this.held[k] = 0
    }
    if (bits !== this.prev) { this.hist.push([this.tick, bits]); if (this.hist.length > 40) this.hist.shift() }
  }
  down(k) { return (this.now & IN[k]) !== 0 }
  hit(k) { return this.press[k] === this.tick }
  /** Pressed within the buffer window and not consumed yet. */
  buffered(k, n = BUFFER) { return this.press[k] !== undefined && this.tick - this.press[k] < n }
  both(a, b, n = BUFFER) { return this.buffered(a, n) && this.buffered(b, n) && Math.abs(this.press[a] - this.press[b]) <= 3 }
  doubled(k, n = 14) { return this.hit(k) && this.press[k] - this.lastTap[k] <= n }
  eat(...ks) { for (const k of ks) this.press[k] = undefined }
  /** Hit-stop: the clock is frozen, so buffered presses must not age. */
  hold() { for (const k in this.press) if (this.press[k] !== undefined && this.press[k] < this.tick) this.press[k]++ }
  clear() { this.press = {}; this.lastTap = {} }
}
