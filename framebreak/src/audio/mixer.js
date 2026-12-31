// Web Audio mixer: sprites of short sounds, one mouth per fighter, a room to put them in, and music that is fetched when a scene wants it.
const TRIM = .56                                               // browsers make a compressor louder by themselves; this takes that back
const KEEP = 3                                                 // songs held in memory: a minute and a half of stereo is about 30 MB unpacked

export class Mixer {
  constructor(base = './assets/audio/') { this.base = base; this.buf = {}; this.songs = new Map(); this.vol = { master: .9, sfx: 1, music: .55, voice: 1 }; this.ready = false; this.live = 0; this.last = {}; this.mouth = {}; this.slots = {} }
  /** Decoding can start before a gesture; sound itself starts on the first key, click or lifted finger. */
  async load(progress = () => { }) {
    const list = this.list = await (await fetch(this.base + 'sounds.json')).json(), C = window.OfflineAudioContext || window.webkitOfflineAudioContext; this.off = new C(1, 1, 44100)
    await Promise.all(Object.entries(list.files).map(async ([file, cues]) => { const b = await this.fetch(file), d = b.getChannelData(0), n = Math.min(d.length, b.sampleRate * .4 | 0); let i = 0, shift = 0; while (i < n && Math.abs(d[i]) < .3) i++; if (i < n) shift = i / b.sampleRate - list.click                  // a click at a known time reveals this decoder's delay
      for (const c of cues) this.buf[c.name] = { b, at: Math.max(0, c.at + shift), len: c.len, gain: c.gain ?? 1 }; progress(1) }))
    for (const n in this.buf) { const m = /^(.*)~(\d)$/.exec(n); if (m) ((this.vars ||= {})[m[1]] ||= []).push(n) }
    this.ready = true; if (this.ctx) this.wake()
  }
  async fetch(file) { return this.off.decodeAudioData(await (await fetch(this.base + file)).arrayBuffer()) }
  /** One piece of music, unpacked. The oldest one that is not playing is let go. */
  async piece(name) {
    const c = this.list?.songs?.[name + '.mp3']?.[0]; if (!c) return null; let p = this.songs.get(name); this.songs.delete(name); p ||= this.fetch(name + '.mp3').then(b => ({ b, ...c })).catch(e => { this.songs.delete(name); console.warn('fb: no music', name, e.message); return null }); this.songs.set(name, p)
    for (const k of this.songs.keys()) { if (this.songs.size <= KEEP + 2) break; if (k !== name && !/room|projector/.test(k) && !Object.values(this.slots).some(s => s?.name === k)) this.songs.delete(k) } return p
  }
  start() {
    if (this.ctx) { if (this.ctx.state !== 'running' && !document.hidden) this.ctx.resume?.(); return } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const c = this.ctx = new C({ latencyHint: 'interactive' }), G = () => c.createGain(), comp = (t, r, a, e, k) => { const q = c.createDynamicsCompressor(); q.threshold.value = t; q.ratio.value = r; q.attack.value = a; q.release.value = e; q.knee.value = k; return q }
    this.out = G(); this.out.connect(comp(-11, 3.5, .003, .16, 8)).connect(comp(-2.5, 20, .001, .07, 1)).connect(c.destination)                  // glue, then a ceiling
    this.sfx = G(); this.talk = G(); this.music = G(); this.amb = G(); this.duck = G(); this.under = G(); this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.music.connect(this.duck).connect(this.under).connect(this.lp).connect(this.out); for (const b of [this.amb, this.sfx, this.talk]) b.connect(this.out)
    const n = c.sampleRate * 1.3 | 0, ir = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const d = ir.getChannelData(k); let s = 7 + k * 91, y = 0; for (let i = 0; i < n; i++) { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; const t = i / n; y += ((s / 0x3fffffff - 1) - y) * (.75 - .6 * t); d[i] = y * Math.exp(-i / c.sampleRate * 5.2) * (i < 500 ? i / 500 : 1) } } this.rev = c.createConvolver(); this.rev.buffer = ir; const w = G(), h = c.createBiquadFilter(); h.type = 'highpass'; h.frequency.value = 220; w.gain.value = .42; this.sfx.connect(h); this.talk.connect(h); h.connect(this.rev).connect(w).connect(this.out)      // a brick hall that darkens as it fades
    document.addEventListener('visibilitychange', () => document.hidden ? c.suspend?.() : c.resume?.()); this.setVolumes(); if (this.ready) this.wake()
  }
  wake() { if (this.wantAmb) this.ambience(...this.wantAmb); if (this.wantMus) this.song(...this.wantMus); if (this.cueing) this.sting(...this.cueing) }
  setVolumes(v = {}) { for (const k in this.vol) if (Number.isFinite(v[k])) this.vol[k] = v[k]; if (!this.ctx) return; const t = this.ctx.currentTime, q = (g, x) => g.gain.setTargetAtTime(x, t, .04); q(this.out, this.vol.master * TRIM); q(this.sfx, this.vol.sfx * 1.12); q(this.amb, this.vol.sfx * .8); q(this.music, this.vol.music); q(this.talk, this.vol.voice * .84) }
  has(name) { return !!(this.vars?.[name] || this.buf[name]) }
  pick(name) { const v = this.vars?.[name]; if (!v) return this.buf[name]; let i = Math.floor(Math.random() * v.length); if (v.length > 1 && v[i] === this.last['~' + name]) i = (i + 1) % v.length; this.last['~' + name] = v[i]; return this.buf[v[i]] }           // never the same take twice running
  play(name, { gain = 1, rate = 1, pan = 0, when = 0 } = {}) {
    if (this.tap) { this.tap('sfx', name, { gain, rate, pan, when }); return null }                 // capture: cues are logged and mixed offline
    if (!this.ctx || !this.ready || this.muted) return null; const s = this.pick(name); if (!s) { if (!(this.miss ||= new Set()).has(name)) { this.miss.add(name); console.warn('fb: no sound', name) } return null }
    const t = this.ctx.currentTime + when; if (this.live > 34 || (this.last[name] > t - .025 && gain < .7)) return null; this.last[name] = t; return this.shoot(s, this.sfx, gain, rate, pan, t)
  }
  shoot(s, bus, gain, rate, pan, t) {
    const c = this.ctx, src = c.createBufferSource(), g = c.createGain(); src.buffer = s.b; src.playbackRate.value = rate; g.gain.value = gain * s.gain; let o = g; if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; g.connect(p); o = p } src.connect(g); o.connect(bus); src.start(t, s.at, s.len); this.live++; src.onended = () => { this.live--; src.disconnect(); g.disconnect(); if (o !== g) o.disconnect() }; return { src, g }
  }
  /** A shout, a grunt or a line. Nobody talks over themselves: something more important cuts off what is less so. */
  say(who, name, { gain = 1, rate = 1, pan = 0, when = 0, rank = 1 } = {}) {
    if (this.tap) { this.tap('say', name, { who, gain, rate, pan, when, rank }); return null } if (!this.ctx || !this.ready || this.muted) return null; const s = this.pick(name); if (!s) return null
    const t = this.ctx.currentTime + when, m = this.mouth[who]; if (m && m.end > t + .04) { if (m.rank >= rank) return null; m.g.gain.cancelScheduledValues(t); m.g.gain.setTargetAtTime(0, t, .018); m.src.stop(t + .12) }
    const v = this.shoot(s, this.talk, gain, rate, pan, t); this.mouth[who] = { ...v, rank, end: t + s.len / rate }; if (who === 'director' || rank > 6) { const u = this.under.gain; u.cancelScheduledValues(t); u.setTargetAtTime(.55, t, .05); u.setTargetAtTime(1, t + s.len, .25) } return v
  }
  hush(who) { const m = this.mouth[who]; if (m && this.ctx && m.end > this.ctx.currentTime) { m.g.gain.setTargetAtTime(0, this.ctx.currentTime, .05); m.end = 0 } }
  async swap(slot, bus, name, gain, fade) {
    const old = this.slots[slot], c = this.ctx; if (old?.name === name) { if (old.g) old.g.gain.setTargetAtTime(gain * old.gain, c.currentTime, fade); else old.want = gain; return }
    if (old?.g) { old.g.gain.cancelScheduledValues(c.currentTime); old.g.gain.setTargetAtTime(0, c.currentTime, fade); old.src.stop(c.currentTime + fade * 6 + .1) } const me = this.slots[slot] = name ? { name, want: gain } : null; if (!me) return
    const s = await this.piece(name); if (!s || this.slots[slot] !== me) return; const src = c.createBufferSource(), g = c.createGain(), t = c.currentTime; src.buffer = s.b; src.loop = true; src.loopStart = s.back; src.loopEnd = s.at + s.len; g.gain.value = 0; g.gain.setTargetAtTime(me.want * s.gain, t, fade); src.connect(g).connect(bus); src.start(t, s.at); Object.assign(me, { src, g, gain: s.gain })
  }
  ambience(name, gain = 1, fade = .5) { this.tap?.('amb', name, { gain, fade }); this.wantAmb = [name, gain, fade]; if (this.ctx && this.ready) this.swap('amb', this.amb, name, gain, fade) }
  song(name, gain = 1, fade = .4) { this.tap?.('mus', name, { gain, fade }); this.wantMus = [name, gain, fade]; if (this.ctx && this.ready) this.swap('mus', this.music, name, gain, fade) }
  /** Music that plays once, in step with the picture: if it arrives late it joins at the right place. */
  async sting(name, gain = 1, from = performance.now()) {
    if (this.tap) { this.tap('sting', name, { gain }); return } this.cueing = [name, gain, from]; if (!name || !this.ctx || !this.ready) { if (!name) this.drop(); return } const s = await this.piece(name), late = (performance.now() - from) / 1000; if (!s || this.cueing?.[2] !== from) return; this.cueing = null; if (late > s.len - .5) return; this.drop()
    const c = this.ctx, src = c.createBufferSource(), g = c.createGain(); src.buffer = s.b; g.gain.value = gain * s.gain; src.connect(g).connect(this.music); src.start(0, s.at + (late > .06 ? late : 0), s.len); this.once = { src, g }
  }
  drop(fade = .25) { const o = this.once; this.once = null; if (this.tap) { this.tap('sting', null, { fade }); return } if (o) { o.g.gain.setTargetAtTime(0, this.ctx.currentTime, fade); o.src.stop(this.ctx.currentTime + fade * 6) } }
  /** Slow motion and supers push the music under water for a moment. */
  dip(k, time = .5) { this.tap?.('dip', '', { k, time }); if (!this.ctx) return; const t = this.ctx.currentTime; this.duck.gain.cancelScheduledValues(t); this.duck.gain.setTargetAtTime(1 - k * .75, t, .03); this.duck.gain.setTargetAtTime(1, t + time, .25); this.lp.frequency.cancelScheduledValues(t); this.lp.frequency.setTargetAtTime(20000 - k * 19300, t, .03); this.lp.frequency.setTargetAtTime(20000, t + time, .3) }
}
