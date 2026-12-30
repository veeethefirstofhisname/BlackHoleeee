// On-screen stick and buttons for phones and tablets. They write the same bit mask as every other device.
import { IN } from '../sim/input.js'
const B = [['L', 96, 100, 'L'], ['H', 26, 78, 'H'], ['S', 58, 14, 'S'], ['G', 166, 112, 'G'], ['J', 128, 36, 'J'], ['D', 182, 48, 'D']]
export class Touch {
  constructor(root, input) {
    this.input = input; this.el = document.createElement('div'); this.el.className = 'touch'; this.el.innerHTML = '<div class="pad"><i></i></div><div class="btns"></div><button class="stop" type="button" aria-label="Pause">II</button>'; root.append(this.el); this.dir = 0; this.btn = 0; this.has = matchMedia('(pointer:coarse)').matches
    const pad = this.el.querySelector('.pad'), dot = pad.firstChild, move = e => { const r = pad.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1, m = Math.hypot(x, y), k = Math.min(1, m) / (m || 1); dot.style.transform = `translate(${x * k * 46}px,${y * k * 46}px)`; this.dir = 0; if (m > .28) { if (x > .38 * m) this.dir |= IN.RIGHT; if (x < -.38 * m) this.dir |= IN.LEFT; if (y > .5 * m) this.dir |= IN.DOWN; if (y < -.5 * m) this.dir |= IN.UP } this.push() }, up = () => { this.dir = 0; dot.style.transform = ''; this.push() }
    pad.addEventListener('pointerdown', e => { pad.setPointerCapture(e.pointerId); move(e) }); pad.addEventListener('pointermove', e => { if (pad.hasPointerCapture(e.pointerId)) move(e) }); pad.addEventListener('pointerup', up); pad.addEventListener('pointercancel', up)
    const box = this.el.querySelector('.btns'); for (const [t, r, b, k] of B) { const q = document.createElement('button'); q.type = 'button'; q.textContent = t; q.style.right = r + 'px'; q.style.bottom = b + 'px'; const on = v => { this.btn = v ? this.btn | IN[k] : this.btn & ~IN[k]; q.classList.toggle('dn', v); this.push() }; q.addEventListener('pointerdown', e => { e.preventDefault(); on(true) }); for (const n of ['pointerup', 'pointercancel', 'pointerleave']) q.addEventListener(n, () => on(false)); box.append(q) }
    this.el.querySelector('.stop').addEventListener('click', () => this.input.menu.push({ a: 'start', dev: 'touch' })); this.el.addEventListener('contextmenu', e => e.preventDefault())
  }
  push() { this.input.touch[0] = this.dir | this.btn }
  update(g) { const on = this.has && g.s === 'fight' && !g.slate.open; if (on !== this.on) { this.on = on; this.el.classList.toggle('in', on); g.ui.classList.toggle('thumbs', on); if (!on) { this.dir = this.btn = 0; this.push() } } }
}
