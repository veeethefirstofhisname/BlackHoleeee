// Web Audio mixer: one compressed sprite per sound family, layered impacts, room reverb, looping ambience and music.
export class Mixer {
  constructor(base = './assets/audio/') { this.base = base; this.buf = {}; this.vol = { master: .9, sfx: 1, music: .55 }; this.ready = false; this.live = 0; this.last = {} }
  /** Decoding can start before a gesture; sound itself starts on the first key or click. */
  async load(progress = () => { }) {
    const list = await (await fetch(this.base + 'sounds.json')).json(); this.list = list; const C = window.OfflineAudioContext || window.webkitOfflineAudioContext, off = new C(1, 1, 44100)
    await Promise.all(Object.entries(list.files).map(async ([file, cues]) => { const b = await off.decodeAudioData(await (await fetch(this.base + file)).arrayBuffer()); let shift = 0; if (file.startsWith('sfx')) { const d = b.getChannelData(0), n = Math.min(d.length, b.sampleRate * .4 | 0); let i = 0; while (i < n && Math.abs(d[i]) < .3) i++; if (i < n) shift = i / b.sampleRate - list.click }                  // a click at a known time reveals this decoder's delay
      for (const c of cues) this.buf[c.name] = { b, at: Math.max(0, c.at + shift), len: c.len, gain: c.gain ?? 1, loop: c.loop, vars: null }; progress(1) }))
    for (const n in this.buf) { const m = /^(.*)~(\d)$/.exec(n); if (m) ((this.vars ||= {})[m[1]] ||= []).push(n) }
    this.ready = true; if (this.ctx) this.wake()
  }
  start() {
    if (this.ctx) { this.ctx.resume?.(); return } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const c = this.ctx = new C({ latencyHint: 'interactive' })
    this.out = c.createGain(); this.comp = c.createDynamicsCompressor(); this.comp.threshold.value = -13; this.comp.ratio.value = 5; this.comp.attack.value = .002; this.comp.release.value = .14; this.out.connect(this.comp).connect(c.destination)
    this.sfx = c.createGain(); this.music = c.createGain(); this.amb = c.createGain(); this.duck = c.createGain(); this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.music.connect(this.duck).connect(this.lp).connect(this.out); this.amb.connect(this.out); this.sfx.connect(this.out)
    const n = c.sampleRate * 1.5 | 0, ir = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); let s = 7 + k * 91; for (let i = 0; i < n; i++) { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; d[i] = (s / 0x3fffffff - 1) * Math.exp(-i / c.sampleRate * 4.6) * (i < 900 ? i / 900 : 1) } } this.rev = c.createConvolver(); this.rev.buffer = ir; const w = c.createGain(); w.gain.value = .13; this.sfx.connect(this.rev).connect(w).connect(this.out); this.setVolumes(); if (this.ready) this.wake()
  }
  wake() { for (const [n, o] of this.queue || []) this.play(n, o); this.queue = null; if (this.wantAmb) this.ambience(...this.wantAmb); if (this.wantMus) this.song(...this.wantMus) }
  setVolumes(v = {}) { Object.assign(this.vol, v); if (!this.ctx) return; const t = this.ctx.currentTime; this.out.gain.setTargetAtTime(this.vol.master, t, .03); this.sfx.gain.setTargetAtTime(this.vol.sfx, t, .03); this.amb.gain.setTargetAtTime(this.vol.sfx * .8, t, .05); this.music.gain.setTargetAtTime(this.vol.music, t, .05) }
  play(name, { gain = 1, rate = 1, pan = 0, when = 0 } = {}) {
    if (this.tap) { this.tap('sfx', name, { gain, rate, pan, when }); return null }                 // capture: cues are logged and mixed offline
    if (!this.ctx || !this.ready || this.muted) return null; const v = this.vars?.[name], key = v ? v[Math.floor(Math.random() * v.length)] : name, s = this.buf[key]; if (!s) { if (!(this.miss ||= new Set()).has(name)) { this.miss.add(name); console.warn('fb: no sound', name) } return null }
    const c = this.ctx, t = c.currentTime + when; if (this.live > 34 || (this.last[name] > t - .025 && gain < .7)) return null; this.last[name] = t
    const src = c.createBufferSource(), g = c.createGain(); src.buffer = s.b; src.playbackRate.value = rate; g.gain.value = gain * s.gain; let o = g; if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; g.connect(p); o = p } src.connect(g); o.connect(this.sfx); src.start(t, s.at, s.len); this.live++; src.onended = () => { this.live--; src.disconnect(); g.disconnect(); if (o !== g) o.disconnect() }; return { src, g }
  }
  loopOn(bus, name, gain, fade) { const s = this.buf[name]; if (!s) return null; const c = this.ctx, src = c.createBufferSource(), g = c.createGain(); src.buffer = s.b; src.loop = true; src.loopStart = s.at; src.loopEnd = s.at + s.len; g.gain.value = 0; g.gain.setTargetAtTime(gain * s.gain, c.currentTime, fade); src.connect(g).connect(bus); src.start(0, s.at); return { src, g, name } }
  swap(slot, bus, name, gain, fade) { const old = this[slot]; if (old?.name === name) { old.g.gain.setTargetAtTime(gain * (this.buf[name]?.gain ?? 1), this.ctx.currentTime, fade); return } if (old) { old.g.gain.setTargetAtTime(0, this.ctx.currentTime, fade); old.src.stop(this.ctx.currentTime + fade * 6) } this[slot] = name ? this.loopOn(bus, name, gain, fade) : null }
  ambience(name, gain = 1, fade = .5) { this.tap?.('amb', name, { gain, fade }); this.wantAmb = [name, gain, fade]; if (this.ctx && this.ready) this.swap('ambNode', this.amb, name, gain, fade) }
  song(name, gain = 1, fade = .4) { this.tap?.('mus', name, { gain, fade }); this.wantMus = [name, gain, fade]; if (this.ctx && this.ready) this.swap('musNode', this.music, name, gain, fade) }
  /** Slow motion and supers push the music under water for a moment. */
  dip(k, time = .5) { this.tap?.('dip', '', { k, time }); if (!this.ctx) return; const t = this.ctx.currentTime; this.duck.gain.cancelScheduledValues(t); this.duck.gain.setTargetAtTime(1 - k * .75, t, .03); this.duck.gain.setTargetAtTime(1, t + time, .25); this.lp.frequency.cancelScheduledValues(t); this.lp.frequency.setTargetAtTime(20000 - k * 19300, t, .03); this.lp.frequency.setTargetAtTime(20000, t + time, .3) }
}
