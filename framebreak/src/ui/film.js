// What the workshop projector throws on the canvas screen: leader countdown, the main menu marked up in grease pencil, the round clock.
import * as THREE from 'three'
import { clamp, rng, ease } from '../core/math.js'

const W = 1280, H = 692, INK = '#1b1512', PAPER = '#e9dcbd', RED = '#c22a17'

export class Film {
  constructor(arena) {
    this.c = document.createElement('canvas'); this.c.width = W; this.c.height = H; this.g = this.c.getContext('2d', { willReadFrequently: false })
    this.tex = new THREE.CanvasTexture(this.c); this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 8; this.tex.flipY = false; this.tex.generateMipmaps = true; this.tex.minFilter = THREE.LinearMipmapLinearFilter
    this.u = { map: { value: this.tex }, k: { value: 0 }, t: { value: 0 }, weave: { value: 1 }, amb: { value: new THREE.Vector3(.10, .085, .07) } }
    this.mat = new THREE.ShaderMaterial({ uniforms: this.u, side: THREE.DoubleSide, toneMapped: false, vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
      fragmentShader: `varying vec2 vUv; uniform sampler2D map; uniform float k, t, weave; uniform vec3 amb; float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
        void main(){ float f=floor(t*16.); vec2 u=vUv; u+=(vec2(h(vec2(f,1.)),h(vec2(f,7.)))-.5)*vec2(.0016,.0030)*weave; vec3 c=texture2D(map,clamp(u,0.,1.)).rgb;
          float flick=.94+.06*h(vec2(f,3.)); vec2 q=(vUv-.5)*2.; float v=1.-.42*pow(length(q*vec2(.82,.92)),2.4);
          float scr=0.; for(int i=0;i<3;i++){ float x=h(vec2(floor(t*3.)+float(i),11.)); scr+=smoothstep(.0011,.0,abs(vUv.x-x-.002*sin(vUv.y*9.+t)))*step(.55,h(vec2(f,float(i)))); }
          float dust=step(.9992,h(floor(vUv*vec2(320.,173.))+f)); float g=(h(floor(vUv*vec2(900.,486.))+f*.37)-.5)*.10;
          float edge=smoothstep(0.,.012,vUv.x)*smoothstep(1.,.988,vUv.x)*smoothstep(0.,.020,vUv.y)*smoothstep(1.,.980,vUv.y);
          vec3 film=(c*(1.+g)+scr*.16-dust*.5*c)*flick*v; gl_FragColor=vec4(film*edge*k*vec3(1.,.93,.80)*1.75+amb,1.); }` })
    if (arena.screen) arena.screen.material = this.mat
    this.mode = 'off'; this.t = 0; this.dirty = true; this.f = -1; this.rand = rng(3); this.menu = null; this.k = 0; this.want = 0; this.sel = 0; this.draw_ = 0
  }
  set(mode, data = {}) { if (mode !== this.mode || data.force) { this.mode = mode; this.mt = 0 } this.data = { ...data }; this.want = mode === 'off' ? 0 : data.k ?? 1 }
  pencil(x, y, w, h, prog, seed) {                           // a red china-marker loop, redrawn on every other frame
    const g = this.g, r = rng(seed), a0 = -2.6 + (r() - .5) * .2, n = 60; g.strokeStyle = RED; g.lineCap = 'round'; for (let pass = 0; pass < 2; pass++) { g.lineWidth = pass ? 3 : 7; g.globalAlpha = pass ? .9 : .55; g.beginPath(); for (let i = 0; i <= n * prog; i++) { const u = i / n, a = a0 + u * 6.9, k = 1 + .05 * Math.sin(a * 2 + seed) + u * .035; g.lineTo(x + Math.cos(a) * w * k + (r() - .5) * 1.6, y + Math.sin(a) * h * k + (r() - .5) * 1.6) } g.stroke() } g.globalAlpha = 1
  }
  frameMarks() { const g = this.g; g.fillStyle = 'rgba(27,21,18,.85)'; for (let i = 0; i < 15; i++) for (const y of [14, H - 40]) { g.beginPath(); g.roundRect(24 + i * 84, y, 44, 26, 6); g.fill() } }
  update(dt, t, extra = {}) {
    this.t = t; this.mt = (this.mt || 0) + dt; this.k += (this.want - this.k) * (1 - Math.exp(-(this.want > this.k ? 7 : 5) * dt)); this.u.k.value = this.k * (extra.gain ?? 1); this.u.t.value = t
    const f = Math.floor(t * 12); if (f === this.f && !this.force) return; this.f = f; this.force = false
    const fn = this['d_' + this.mode]; if (fn) { this.g.setTransform(1, 0, 0, 1, 0, 0); this.g.globalAlpha = 1; fn.call(this, this.data, extra); this.tex.needsUpdate = true }
  }
  bg(c = PAPER) { const g = this.g; g.fillStyle = c; g.fillRect(0, 0, W, H) }
  d_off() { this.bg('#000') }
  d_blank() { this.bg('#d8c8a4') }
  /** Classic countdown leader: cross hair, rings, sweeping arm. */
  d_leader() {
    const g = this.g, T = this.mt, from = this.data.from ?? 5, n = Math.max(1, from - Math.floor(T)), s = T % 1; this.bg('#cbbd9c'); g.fillStyle = 'rgba(27,21,18,.34)'; g.beginPath(); g.moveTo(W / 2, H / 2); g.arc(W / 2, H / 2, 900, -Math.PI / 2, -Math.PI / 2 + s * Math.PI * 2); g.closePath(); g.fill()
    g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(0, H / 2); g.lineTo(W, H / 2); g.moveTo(W / 2, 0); g.lineTo(W / 2, H); g.stroke(); g.lineWidth = 9; for (const r of [250, 215]) { g.beginPath(); g.arc(W / 2, H / 2, r, 0, 7); g.stroke() }
    g.fillStyle = INK; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '330px Anton, Impact, "Arial Narrow", sans-serif'; g.fillText(String(n), W / 2, H / 2 + 14); g.font = '26px "Special Elite", "Courier New", monospace'; g.textAlign = 'left'; g.fillText('FRAMEBREAK  REEL 1', 46, 44); g.textAlign = 'right'; g.fillText('HEAD  OUT', W - 46, H - 44)
    if (this.rand() < .12) { g.fillStyle = INK; g.beginPath(); g.arc(W - 120, 90, 26, 0, 7); g.fill() }
  }
  d_card(d) {
    const g = this.g; this.bg(d.dark ? '#17110f' : PAPER); this.frameMarks(); g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = d.dark ? PAPER : INK; g.font = `${d.size || 200}px Anton, Impact, "Arial Narrow", sans-serif`; g.fillText(d.a, W / 2, H / 2 + (d.b ? -20 : 14)); if (d.b) { g.font = '44px "Special Elite", "Courier New", monospace'; g.fillText(d.b, W / 2, H / 2 + 128) } if (d.ring) this.pencil(W / 2, H / 2 - 24, d.ring, 150, clamp(this.mt * 3), 4 + this.f % 3)
  }
  /** Round clock during a fight: the leader's arm sweeps once a second. */
  d_clock(d) {
    const g = this.g, w = d.world; if (!w) return; const left = Math.max(0, Math.ceil(w.timer / 60)), s = 1 - (w.timer % 60) / 60; this.bg('#b9ab8b'); g.fillStyle = 'rgba(27,21,18,.20)'; g.beginPath(); g.moveTo(W / 2, H / 2); g.arc(W / 2, H / 2, 900, -Math.PI / 2, -Math.PI / 2 + (w.phase === 'fight' && !w.rules.training ? s : 0) * Math.PI * 2); g.closePath(); g.fill()
    g.strokeStyle = 'rgba(27,21,18,.55)'; g.lineWidth = 4; g.beginPath(); g.moveTo(0, H / 2); g.lineTo(W, H / 2); g.moveTo(W / 2, 0); g.lineTo(W / 2, H); g.stroke(); g.lineWidth = 7; for (const r of [250, 215]) { g.beginPath(); g.arc(W / 2, H / 2, r, 0, 7); g.stroke() }
    g.fillStyle = INK; g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = '290px Anton, Impact, "Arial Narrow", sans-serif'; g.fillText(w.rules.training ? 'TEST' : String(left).padStart(2, '0'), W / 2, H / 2 + 14); g.font = '30px "Special Elite", "Courier New", monospace'; g.textAlign = 'left'; g.fillText(w.rules.training ? 'CAMERA TEST' : `TAKE ${w.round}`, 48, 48)
    if (d.names) { g.fillText(d.names[0], 48, H - 46); g.textAlign = 'right'; g.fillText(d.names[1], W - 48, H - 46) }
  }
  /** Contact-sheet menu. */
  d_menu(d) {
    if (d.menu?.big) return this.bigMenu(d); const g = this.g, m = d.menu; if (!m) return; this.bg(); this.frameMarks(); g.textBaseline = 'middle'; g.textAlign = 'left'; g.fillStyle = INK; g.font = '27px "Special Elite", "Courier New", monospace'; g.fillText(m.kicker || 'REEL 1   SCENE 1', 84, 96); g.textAlign = 'right'; g.fillText(m.note || '', W - 84, 96)
    g.strokeStyle = 'rgba(27,21,18,.5)'; g.lineWidth = 2; g.beginPath(); g.moveTo(84, 122); g.lineTo(W - 84, 122); g.stroke()
    const L = m.items, y0 = 178, dy = Math.min(82, 430 / L.length), sz = Math.min(66, dy * .84), prog = clamp(this.mt < .5 && !d.quick ? this.mt * 3 : 1); m.rects = []
    L.forEach((it, i) => { const y = y0 + i * dy, on = i === m.sel, a = clamp(this.mt * 6 - i * .6 + (d.quick ? 9 : 0)); g.globalAlpha = a * (it.off ? .35 : 1); g.textAlign = 'left'; g.font = `${sz}px Anton, Impact, "Arial Narrow", sans-serif`; g.fillStyle = INK; const j = on ? ((this.f * 5 + i) % 3 - 1) * .8 : 0; g.fillText(it.label, 112 + j, y); const w = g.measureText(it.label).width; g.font = '27px "Special Elite", "Courier New", monospace'; g.fillStyle = 'rgba(27,21,18,.72)'; g.textAlign = 'left'; if (on && it.hint) this.wrap(it.hint, 690, y0 + 40, 480, 38); g.globalAlpha = 1; m.rects.push([90, y - dy / 2, Math.max(w + 60, 420), dy]); if (on) { const p = clamp((this.t - (m.selT || 0)) * 5); this.pencil(112 + w / 2, y - 2, w / 2 + 34, sz * .64, Math.max(.05, p) * prog, 3 + i * 7 + (this.f % 4 < 2 ? 0 : 1)) } })
    if (m.foot) { g.font = '25px "Special Elite", "Courier New", monospace'; g.textAlign = 'left'; g.fillStyle = 'rgba(27,21,18,.72)'; g.fillText(m.foot, 84, H - 82) }
    if (m.art) this.sketch(m, 690, 330)
  }
  /** The same menu for thumbs: two columns, letters twice the size, every entry a target you can hit on a phone. */
  bigMenu(d) {
    const g = this.g, m = d.menu, n = 4, dy = 140, y0 = 137, sz = 104; this.bg(); this.frameMarks(); g.textBaseline = 'middle'; g.textAlign = 'left'; g.font = `${sz}px Anton, Impact, "Arial Narrow", sans-serif`; m.rects = []
    m.items.forEach((it, i) => { const x = i < n ? 96 : 660, y = y0 + i % n * dy, on = i === m.sel, w = g.measureText(it.label).width; g.globalAlpha = clamp(this.mt * 6 - i * .6 + (d.quick ? 9 : 0)) * (it.off ? .3 : 1); g.fillStyle = INK; g.fillText(it.label, x + (on ? ((this.f * 5 + i) % 3 - 1) * 1.2 : 0), y + 4); g.globalAlpha = 1; m.rects.push([x - 50, y - dy / 2, 560, dy]); if (on) this.pencil(x + w / 2, y, w / 2 + 40, sz * .62, Math.max(.05, clamp((this.t - (m.selT || 0)) * 5)), 3 + i * 7 + (this.f % 4 < 2 ? 0 : 1)) })
  }
  wrap(s, x, y, w, lh) { const g = this.g; let line = ''; for (const q of s.split(' ')) { if (g.measureText(line + q).width > w) { g.fillText(line, x, y); y += lh; line = '' } line += q + ' ' } g.fillText(line, x, y) }
  /** Pencil-test figures: two stick animators' roughs trading blows, one drawing per film frame. */
  sketch(m, x, y) {
    const g = this.g, f = this.f % 24, P = (a, b) => a + (b - a) * (.5 - .5 * Math.cos(f / 24 * 6.283)); g.save(); g.translate(x + 235, y + 120); g.strokeStyle = 'rgba(40,58,96,.62)'; g.lineWidth = 5; g.lineCap = g.lineJoin = 'round'
    const fig = (dir, k) => { const s = dir, hip = [s * -110 + s * k * 34, 40], ch = [hip[0] + s * (20 + k * 34), -34], hd = [ch[0] + s * 12, -76], ha = [ch[0] + s * (46 + k * 74), -36 - k * 10], hb = [ch[0] + s * 30, 2], fa = [hip[0] + s * 52, 128], fb = [hip[0] - s * 58, 128]; const L = (...p) => { g.beginPath(); p.forEach(q => g.lineTo(q[0] + ((this.f * 13 + q[0]) % 3 - 1), q[1] + ((this.f * 7 + q[1]) % 3 - 1))); g.stroke() }; L(hip, ch); L(ch, [(ch[0] + ha[0]) / 2, ch[1] + 22 - k * 20], ha); L(ch, [(ch[0] + hb[0]) / 2 - s * 12, ch[1] + 40], hb); L(hip, [hip[0] + s * 40, 82], fa); L(hip, [hip[0] - s * 18, 84], fb); g.beginPath(); g.arc(hd[0], hd[1], 21, 0, 7); g.stroke() }
    fig(1, P(0, 1)); fig(-1, P(1, 0) * .9); g.beginPath(); g.moveTo(-240, 130); g.lineTo(240, 130); g.stroke(); g.fillStyle = 'rgba(40,58,96,.62)'; g.font = '22px "Special Elite", "Courier New", monospace'; g.textAlign = 'left'; g.fillText(`rough ${String(f + 1).padStart(2, '0')} / 24`, -240, 160); g.restore()
  }
  /** Menu row under a screen uv, for pointer and touch. */
  hit(uv) { const m = this.data?.menu; if (this.mode !== 'menu' || !m?.rects) return -1; const x = uv.x * W, y = uv.y * H; return m.rects.findIndex(([a, b, w, h]) => x > a && x < a + w && y > b && y < b + h) }
}
