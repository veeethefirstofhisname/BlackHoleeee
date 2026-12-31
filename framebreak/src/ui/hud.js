// Fight HUD: two painted strips on the top edge, filament bulbs for rounds, and short words that get out of the way.
import { clamp, lerp, rng } from '../core/math.js'

const PAPER = '#efe4cb', DARK = 'rgba(14,11,10,.72)', RED = '#c8341f'
export const TONE = { clay: ['#c96a3f', '#8e3f22'], ink: ['#a3121f', '#1a1518'], steel: ['#f0852c', '#6d6a66'], water: ['#6fd0e6', '#1f6f96'] }
const MED = { outlaw: 'clay', ronin: 'ink', hunter: 'steel', tempest: 'water' }
const NAMES = { outlaw: 'OUTLAW', ronin: 'RONIN', hunter: 'HUNTER', tempest: 'TEMPEST' }

export class Hud {
  constructor(root) {
    this.root = root; this.c = document.createElement('canvas'); this.c.className = 'hud'; this.c.setAttribute('aria-hidden', 'true'); root.append(this.c); this.g = this.c.getContext('2d'); this.live = document.createElement('div'); this.live.className = 'sr'; this.live.setAttribute('role', 'status'); this.live.setAttribute('aria-live', 'polite'); root.append(this.live)
    this.tex = {}; for (const k in TONE) this.tex[k] = this.texture(k); this.near = matchMedia('(pointer:coarse)').matches; this.on = false; this.alpha = 0; this.big = null; this.words = []; this.combo = [null, null]; this.reset()
  }
  reset() { this.s = [0, 1].map(() => ({ hp: 0, lag: 0, meter: 0, res: 0, guard: 1, lagT: 0, hit: 0, full: 0, empty: 0 })); this.combo = [null, null]; this.words.length = 0; this.big = null; this.title_ = null }
  bind(world, names) { this.w = world; this.names = names; this.reset() }
  /** Small hand-made swatches: thumbprints, dry brush, brushed enamel, bubbles. */
  texture(k) {
    const c = document.createElement('canvas'); c.width = 512; c.height = 32; const g = c.getContext('2d'), r = rng(k.length * 97), [a, b] = TONE[k], q = g.createLinearGradient(0, 0, 0, 32); q.addColorStop(0, a); q.addColorStop(1, b); g.fillStyle = q; g.fillRect(0, 0, 512, 32)
    if (k === 'clay') { g.lineWidth = 1; for (let i = 0; i < 26; i++) { const x = r() * 512, y = r() * 32; for (let j = 2; j < 16; j += 2.4) { g.strokeStyle = j % 4 < 2 ? 'rgba(255,220,190,.20)' : 'rgba(60,16,4,.20)'; g.beginPath(); g.ellipse(x, y, j * 1.5, j, r() * .3 + .4, 0, 5); g.stroke() } } }
    else if (k === 'ink') { for (let i = 0; i < 150; i++) { g.fillStyle = `rgba(${r() < .5 ? '10,6,8' : '196,30,40'},${.10 + r() * .28})`; const y = r() * 32; g.fillRect(r() * 512 - 60, y, 80 + r() * 260, .6 + r() * 1.8) } }
    else if (k === 'steel') { for (let i = 0; i < 260; i++) { g.fillStyle = `rgba(${r() < .5 ? '255,235,210' : '30,16,6'},${.05 + r() * .14})`; g.fillRect(r() * 512 - 40, r() * 32, 30 + r() * 160, .7) } for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(70,66,62,.75)'; g.fillRect(r() * 512, r() < .5 ? 0 : 29 + r() * 3, 2 + r() * 9, 1 + r() * 3) } }
    else { for (let i = 0; i < 70; i++) { g.strokeStyle = `rgba(235,252,255,${.15 + r() * .4})`; g.lineWidth = .8; g.beginPath(); g.arc(r() * 512, r() * 32, .6 + r() * 2.6, 0, 7); g.stroke() } g.fillStyle = 'rgba(255,255,255,.30)'; g.fillRect(0, 4, 512, 2.5) }
    return c
  }
  show(on) { this.on = on }
  // -- callbacks from the show ---------------------------------------------------------------------------------
  hit(e) { const a = e.a, n = e.combo || 1, d = this.w.fighters[e.d]; this.s[e.d].hit = 1; if (n > 1) this.combo[a] = { n, dmg: Math.round(d.comboDmg), t: 1.15, pop: 1 }; if (e.counter) this.word(a, 'COUNTER HIT') }
  word(i, text) { this.words = this.words.filter(w => w.i !== i); this.words.push({ i, text, t: 1.0 }) }
  title(text, id) { this.title_ = { text, id, t: 1.5 }; this.say(text) }
  round(n) { this.reset(); this.big = { a: `TAKE ${n}`, t: 0, T: 1.15, s: .5 }; this.say(`Take ${n}`) }
  fight() { this.big = { a: 'ACTION', t: 0, T: .75, s: 1, hot: true }; this.say('Action') }
  ko(e) { const why = e.why === 'ring' ? 'OUT OF FRAME' : e.why === 'time' ? 'OUT OF FILM' : e.winner === null ? 'BOTH DOWN' : e.perfect ? 'ONE TAKE' : 'CUT'; this.big = { a: why, t: 0, T: 1.7, s: why.length > 4 ? .72 : 1.05, hot: true, y: .80 }; this.say(e.winner === null ? 'Double knock-out' : `${this.names?.[e.winner] || ''} takes the round`) }
  empty(i) { this.s[i].empty = 1 }
  say(t) { this.live.textContent = t }
  // -- drawing ------------------------------------------------------------------------------------------------------
  update(dt, t) {
    this.alpha = clamp(this.alpha + (this.on ? dt * 4 : -dt * 5)); const w = this.w, c = this.c; if (c.style.opacity !== String(this.alpha)) c.style.opacity = this.alpha; if (this.alpha <= 0 || !w) return
    const W = innerWidth, H = innerHeight, D = Math.min(devicePixelRatio || 1, 2); if (c.width !== Math.round(W * D) || c.height !== Math.round(H * D)) { c.width = Math.round(W * D); c.height = Math.round(H * D) }
    const g = this.g; g.setTransform(D, 0, 0, D, 0, 0); g.clearRect(0, 0, W, H)
    const u = clamp(Math.min(W / 1280, H / 640), this.near ? .76 : .56, 1.7), boil = Math.floor(t * 8), pad = Math.max(16 * u, W * .022), mid = 46 * u, bw = Math.min(W / 2 - pad - mid, 560 * u), y = 17 * u
    w.fighters.forEach((f, i) => this.side(g, f, i, dt, u, boil, pad, bw, y, W, t))
    // timer, like a frame counter
    if (!w.rules.training) { g.textAlign = 'center'; g.textBaseline = 'middle'; const s = Math.max(0, Math.ceil(w.timer / 60)); g.font = `${30 * u}px Anton, Impact, "Arial Narrow", sans-serif`; const low = s <= 10 && w.phase === 'fight'; this.text(g, String(s).padStart(2, '0'), W / 2, y + 12 * u, low && t % 1 < .5 ? '#ff6a4a' : PAPER, 3 * u) }
    // short words by the player they belong to
    for (const q of this.words) { q.t -= dt; const a = clamp(q.t * 4), x = q.i === null ? W / 2 : q.i ? W - pad : pad; g.globalAlpha = a; g.font = `700 ${19 * u}px "Barlow Condensed", "Arial Narrow", sans-serif`; g.textAlign = q.i === null ? 'center' : q.i ? 'right' : 'left'; this.text(g, q.text, x + (q.i ? 1 : -1) * (1 - clamp((1.0 - q.t) * 9)) * 14 * u, H * .235, '#ffd9a0', 3 * u); g.globalAlpha = 1 } this.words = this.words.filter(q => q.t > 0)
    this.combo.forEach((q, i) => { if (!q) return; q.t -= dt; q.pop = Math.max(0, q.pop - dt * 7); if (q.t <= 0) { this.combo[i] = null; return } g.globalAlpha = clamp(q.t * 4); g.textAlign = i ? 'right' : 'left'; const x = i ? W - pad : pad; g.font = `${(34 + 12 * q.pop) * u}px Anton, Impact, "Arial Narrow", sans-serif`; this.text(g, String(q.n), x, H * .30, PAPER, 4 * u); const o = g.measureText(String(q.n)).width + 8 * u; g.font = `600 ${17 * u}px "Barlow Condensed", "Arial Narrow", sans-serif`; this.text(g, `HITS   ${q.dmg}`, x + (i ? -o : o), H * .30 + 6 * u, '#e6c79a', 3 * u); g.globalAlpha = 1 })
    if (this.title_) { const q = this.title_; q.t -= dt; if (q.t <= 0) this.title_ = null; else { const k = clamp((1.5 - q.t) * 7), a = clamp(q.t * 3); g.globalAlpha = a; g.textAlign = 'left'; g.font = `${58 * u}px Anton, Impact, "Arial Narrow", sans-serif`; const tw = g.measureText(q.text.toUpperCase()).width, x = pad + 10 * u, yy = H - 74 * u; g.save(); g.beginPath(); g.rect(x - 10 * u, yy - 60 * u, (tw + 40 * u) * k, 120 * u); g.clip(); g.fillStyle = TONE[MED[q.id]][0]; g.globalAlpha = a * .92; this.rough(g, x - 12 * u, yy + 22 * u, tw + 26 * u, 9 * u, boil); g.globalAlpha = a; this.text(g, q.text.toUpperCase(), x, yy, PAPER, 5 * u); g.restore(); g.globalAlpha = 1 } }
    if (this.big) { const b = this.big; b.t += dt; if (b.t > b.T) this.big = null; else { const k = clamp(b.t / .10), a = clamp((b.T - b.t) / .16), s = (b.hot ? lerp(1.35, 1, 1 - (1 - k) ** 3) : 1) * b.s; g.save(); g.globalAlpha = a * clamp(k * 1.6); g.translate(W / 2 + ((boil * 7) % 3 - 1) * .8, H * (b.y || .40)); g.scale(s, s); g.textAlign = 'center'; g.font = `${Math.min(118 * u, W * .15)}px Anton, Impact, "Arial Narrow", sans-serif`; this.text(g, b.a, 0, 0, b.hot ? '#fff1d8' : PAPER, 9 * u); g.restore() } }
  }
  text(g, s, x, y, col, o) { g.lineJoin = 'round'; g.lineWidth = o; g.strokeStyle = 'rgba(12,9,8,.82)'; g.strokeText(s, x, y); g.fillStyle = col; g.fillText(s, x, y) }
  /** A bar with hand-cut ends whose edge wobbles eight times a second. */
  rough(g, x, y, w, h, seed, flip) { if (w < .5) return; const r = rng(seed % 7 * 31 + Math.round(h * 9)), j = h * .10; g.beginPath(); const n = Math.max(2, Math.round(w / 60)); for (let i = 0; i <= n; i++) g.lineTo(x + w * i / n, y + (r() - .5) * j); g.lineTo(x + w + (flip ? 0 : h * .22), y + h * .45); for (let i = n; i >= 0; i--) g.lineTo(x + w * i / n, y + h + (r() - .5) * j); g.lineTo(x - (flip ? h * .22 : 0), y + h * .55); g.closePath(); g.fill() }
  side(g, f, i, dt, u, boil, pad, bw, y, W, t) {
    const s = this.s[i], R = f.world.rules, hp = f.hp / 1000, tone = TONE[MED[f.id]], flip = i === 1, X = (a, w) => flip ? W - pad - a - w : pad + a, h = 15 * u
    s.hp = s.hp < hp ? Math.min(hp, s.hp + dt * 1.6) : hp; if (s.hp >= s.lag) { s.lag = s.hp; s.lagT = .45 } else if ((s.lagT -= dt) < 0) s.lag = Math.max(s.hp, s.lag - dt * .7); if (f.combo > 0 && f.state !== 'idle') s.lagT = .35
    s.hit = Math.max(0, s.hit - dt * 5); s.empty = Math.max(0, s.empty - dt * 3); s.meter = lerp(s.meter, this.w.meter[i] / 100, 1 - Math.exp(-14 * dt)); s.res = lerp(s.res, f.res / f.def.res.max, 1 - Math.exp(-14 * dt)); const jy = y + s.hit * Math.sin(t * 90) * 2 * u
    g.fillStyle = DARK; this.rough(g, X(-3 * u, bw + 6 * u), jy - 3 * u, bw + 6 * u, h + 6 * u, 3, flip)
    if (s.lag > s.hp) { g.fillStyle = RED; this.rough(g, X(bw * (1 - s.lag), bw * s.lag), jy, bw * s.lag, h, boil, !flip) }
    const low = hp < .25 && hp > 0; g.fillStyle = s.hit > .4 ? '#fff' : low ? (t % .6 < .3 ? '#f3b08a' : PAPER) : PAPER; this.rough(g, X(bw * (1 - s.hp), bw * s.hp), jy, bw * s.hp, h, boil + i, !flip)
    // super meter: the fighter's own material
    const my = y + h + 7 * u, mw = bw * .62, mh = 6.5 * u, full = s.meter > .995; g.fillStyle = DARK; this.rough(g, X(bw - mw - 2 * u, mw + 4 * u), my - 2 * u, mw + 4 * u, mh + 4 * u, 5, flip)
    if (s.meter > .01) { const w = mw * s.meter, x = X(bw - w, w); g.save(); g.beginPath(); g.rect(x, my, w, mh); g.clip(); g.drawImage(this.tex[MED[f.id]], 0, 0, 512, 32, X(bw - mw, mw), my, mw, mh); if (full) { g.globalAlpha = .35 + .35 * Math.sin(t * 9); g.fillStyle = '#fff'; g.fillRect(x, my, w, mh); g.globalAlpha = 1 } g.restore() }
    if (full) {                                                // the word stands beside the bar, or on it where a phone leaves no room
      g.font = `${19 * u}px Anton, Impact, "Arial Narrow", sans-serif`; const nw = g.measureText(this.names?.[i] || NAMES[f.id]).width; g.font = `700 ${13 * u}px "Barlow Condensed", "Arial Narrow", sans-serif`; g.textBaseline = 'middle'; const tight = bw - mw - nw - 16 * u < g.measureText('SUPER').width
      g.textAlign = tight ? 'center' : flip ? 'left' : 'right'; this.text(g, 'SUPER', tight ? X(bw - mw / 2, 0) : X(bw - mw - 8 * u, 0), my + mh / 2, tight ? '#fff1d8' : tone[0] === '#a3121f' ? '#ff8a7c' : tone[0], 3 * u)
    }
    // class resource as ticks
    const ry = my + mh + 6 * u, n = 10, tw = 9 * u; for (let k = 0; k < n; k++) { const on = s.res * n > k + .02, x = X(bw - (k + 1) * (tw + 3 * u), tw); g.fillStyle = s.empty > .1 && Math.floor(t * 14) % 2 ? '#ff5a3a' : on ? tone[0] : 'rgba(20,16,14,.62)'; g.globalAlpha = on ? .95 : .8; g.fillRect(x, ry, tw * (on ? clamp(s.res * n - k, .25, 1) : 1), 3.4 * u); g.globalAlpha = 1 }
    if (f.guard < 99) { const gw = bw * .22; g.fillStyle = DARK; const x = X(bw - gw, gw); g.fillRect(x, ry + 7 * u, gw, 3 * u); g.fillStyle = f.guard < 35 ? '#ff6a4a' : '#cfd6d8'; const w = gw * f.guard / 100; g.fillRect(flip ? x : x + gw - w, ry + 7 * u, w, 3 * u) }
    // name and bulbs
    g.font = `${19 * u}px Anton, Impact, "Arial Narrow", sans-serif`; g.textBaseline = 'middle'; g.textAlign = flip ? 'right' : 'left'; const nm = this.names?.[i] || NAMES[f.id]; this.text(g, nm, X(0, 0), my + 9 * u, PAPER, 4 * u)
    if (!R.training) for (let k = 0; k < 2; k++) { const lit = f.wins > k, x = flip ? W / 2 + 38 * u + k * 17 * u : W / 2 - 38 * u - k * 17 * u, yy = y + h + 16 * u; if (lit) { const q = g.createRadialGradient(x, yy, 0, x, yy, 15 * u); q.addColorStop(0, 'rgba(255,190,96,.95)'); q.addColorStop(1, 'rgba(255,140,40,0)'); g.fillStyle = q; g.fillRect(x - 15 * u, yy - 15 * u, 30 * u, 30 * u) } g.beginPath(); g.arc(x, yy, 4.6 * u, 0, 7); g.fillStyle = lit ? '#fff0c8' : '#2a2320'; g.fill(); g.lineWidth = 1.4 * u; g.strokeStyle = lit ? '#ffcf86' : 'rgba(239,228,203,.55)'; g.stroke() }
  }
}
