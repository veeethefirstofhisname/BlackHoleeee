// FRAMEBREAK. One loop, one renderer, a handful of scenes: gate, opening, menu, pick, walk-on, fight, results, replay.
import * as THREE from 'three'
import { boot } from './game/boot.js'
import { Show } from './game/show.js'
import { Stations, Opening, WalkOn, RAIL, CARD, STATS } from './game/stations.js'
import { REPLAY } from './game/camera.js'
import { Training } from './game/training.js'
import { shared } from './render/materials.js'
import { Match, Replay } from './sim/match.js'
import { FIGHTERS } from './sim/moves/index.js'
import { Input, LABEL } from './ui/input.js'
import { word, caps, BUTTONS } from './ui/words.js'
import { Hud } from './ui/hud.js'
import { Film } from './ui/film.js'
import { Slate } from './ui/slate.js'
import { Touch } from './ui/touch.js'
import { Mixer } from './audio/mixer.js'
import { clamp, lerp, damp, smooth } from './core/math.js'

const TICK = 1 / 60, $ = (t, c, p) => { const e = document.createElement(t); if (c) e.className = c; p?.append(e); return e }
const store = { get(k, d) { try { return { ...d, ...JSON.parse(localStorage.getItem('framebreak.' + k) || '{}') } } catch { return { ...d } } }, set(k, v) { try { localStorage.setItem('framebreak.' + k, JSON.stringify(v)) } catch { } } }
const Q = new URLSearchParams(location.search)
const NAMES = { outlaw: 'OUTLAW', ronin: 'RONIN', hunter: 'HUNTER', tempest: 'TEMPEST' }

class Game {
  async init() {
    this.ui = document.getElementById('ui'); this.opt = store.get('options', { quality: 'auto', shake: 1, flash: 1, master: .9, sfx: 1, music: .55, voice: 1, level: 'normal', rounds: 2, pad: 1, seen: false, touch: false })
    const load = document.getElementById('load'), bar = load.querySelector('b'), strip = load.querySelector('.strip'), line = document.getElementById('loadline'), prog = p => { bar.style.width = `${Math.round(p * 100)}%`; strip.setAttribute('aria-valuenow', Math.round(p * 100)) }
    try {
      const q = Q.get('q') || (this.opt.quality === 'auto' ? (matchMedia('(pointer:coarse)').matches ? 'low' : 'high') : this.opt.quality); this.auto = !Q.get('q') && this.opt.quality === 'auto'
      const core = await boot({ canvas: document.getElementById('view'), base: '.', quality: q, progress: p => prog(p * .92) }); Object.defineProperty(this, 'time', { get: () => core.time }); delete core.audio; delete core.hud; const { time, ...rest } = core; Object.assign(this, rest)
      await Promise.all(['100px Anton', '24px "Special Elite"', '600 20px "Barlow Condensed"', '700 20px "Barlow Condensed"'].map(f => document.fonts.load(f, 'AÉ09')))
    } catch (e) { console.error(e); const shut = globalThis.FB_HOSTED && /\.(glb|bin)/.test(e.message); line.textContent = /webgl/i.test(e.message) ? 'This browser could not start WebGL 2, which the game needs.' : shut ? 'This copy only opens for people who were invited to it. There is one for everybody:' : 'The reel jammed while loading. Reload the page to try again.'; if (shut) { strip.hidden = true; const a = document.createElement('a'); a.href = globalThis.FB_HOSTED; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'Play it here'; line.after(a) } throw e }
    this.packs = Object.fromEntries(Object.entries(this.assets).map(([k, a]) => [k, a.pack]))
    this.audio = new Mixer(); this.audio.setVolumes(this.opt); this.audio.load().catch(e => console.warn('fb: audio unavailable', e.message))
    this.input = new Input(); this.input.onePadSeat = this.opt.pad; this.hud = new Hud(this.ui); this.film = new Film(this.arena); this.slate = new Slate(this.ui, this.audio); this.touch = new Touch(this.ui, this.input)
    this.gateEl = $('p', 'gate', this.ui); this.gateEl.hidden = true; this.pickEl = $('section', 'pick', this.ui); this.keysEl = $('div', 'keys', this.ui); this.takenEl = $('div', 'taken', this.ui); this.takenEl.hidden = true; this.toastEl = $('div', 'toast', this.ui); this.toastEl.setAttribute('role', 'status'); this.nav = $('nav', 'menu-a11y', this.ui); this.nav.setAttribute('aria-label', 'Main menu')
    this.show = new Show(this); this.stations = new Stations(this); this.training = new Training(this); this.dir.shake = this.opt.shake; shared.calm.value = this.opt.flash ? 1 : .2; this.acc = 0; this.timers = []; this.reel = store.get('replays', { list: [] }).list; this.perf = { ms: 16, n: 0, bad: 0, good: 0, log: [] }
    this.input.on('pad', e => this.pad(e)); this.input.on('blur', () => { if (this.s === 'fight' && !this.paused && !Q.has('auto')) this.pause('Paused while you were away') }); this.pointer(); addEventListener('resize', () => this.resize()); this.resize()
    prog(.97); this.warm(); prog(1); load.classList.add('gone'); setTimeout(() => load.remove(), 700)
    { const a = Object.fromEntries(Q); if (a.ids) a.ids = a.ids.split(','); this.go(a.scene || 'gate', a) } this.last = performance.now(); if (!Q.has('manual')) requestAnimationFrame(t => this.loop(t))
    window.fb = this; window.ready = true
  }
  /** Compile every shader before the first scene so nothing hitches mid-fight. */
  warm() { this.stations.show(...RAIL); this.dir.play((t, o) => { o.p.set(0, 3, 12); o.q.set(0, .5, -3); o.fov = 60 }, 0); this.arena.setMood({}, 0); this.vfx.many(2, i => ({ x: 0, y: 1, z: 0, life: .1, mode: i })); this.frame(null, 1, TICK, TICK, true); this.stations.show() }
  resize() { this.pipe.size(innerWidth, innerHeight, Math.min(devicePixelRatio || 1, 2)) }
  later(s, f) { this.timers.push([s, f]) }
  toast(t, ms = 2600) { this.toastEl.textContent = t; this.toastEl.classList.add('in'); clearTimeout(this.tt); this.tt = setTimeout(() => this.toastEl.classList.remove('in'), ms) }
  hush() { clearTimeout(this.tt); this.toastEl.classList.remove('in') }
  save() { store.set('options', this.opt) }
  /** Prompts along the bottom: [button, words]. On a phone they are buttons to press instead: [event, words, spoken, off]. */
  keys(list, glass = list) {
    this.prompt = [list, glass]; this.dev = this.input.last; const touch = this.dev === 'touch', L = LABEL[this.dev]
    this.keysEl.replaceChildren(...(touch ? glass : list).map(([k, t, say, off]) => { if (!touch) { const q = $('span'), b = $('kbd', '', q); b.textContent = L[k] || k; q.append(' ' + t); return q } const b = $('button'); b.type = 'button'; b.tabIndex = -1; b.textContent = t; b.disabled = !!off; if (say) b.setAttribute('aria-label', say); b.addEventListener('click', () => { this.audio.start(); this.event(k, { dev: 'touch' }) }); return b }))
    this.keysEl.classList.toggle('in', !!this.keysEl.childElementCount); this.ui.classList.toggle('glass', touch)
  }
  go(s, a = {}) { this.hush(); this.arena.detail?.(s === 'opening' || s === 'pick' ? true : false); this['out_' + this.s]?.(s); this.prev = this.s; this.s = s; this.st = 0; this.keys([]); this.timers.length = 0; this.input.flush(); this['in_' + s](a) }

  // -- loop -------------------------------------------------------------------------------------------------------------------
  loop(now) { requestAnimationFrame(t => this.loop(t)); const raw = (now - this.last) / 1000; this.last = now; this.advance(clamp(raw, .001, .05)); this.tune(raw * 1000) }
  /** One displayed frame. Also the entry point for deterministic capture. */
  advance(dt) {
    this.st += dt; if (this.dev !== this.input.last) this.keys(...(this.prompt || [[]])); for (let i = this.timers.length - 1; i >= 0; i--) if ((this.timers[i][0] -= dt) <= 0) this.timers.splice(i, 1)[0][1]()
    for (const e of this.input.events(performance.now() / 1000)) this.event(e.a, e)
    const f = this['do_' + this.s]; f.call(this, dt); this.film.update(dt, this.time, { gain: this.s === 'fight' ? .62 : 1 }); this.hud.update(dt, this.time); this.touch.update(this, dt)
    this.dir.shake = this.opt.shake
  }
  draw(show, alpha, dt, simDt, ctx) { this.stations.update(this.s === 'fight' || this.s === 'replay' ? 0 : dt, this.camera.position); this.frame(show, alpha, dt, simDt, this.drawing !== false, ctx) }
  tune(ms) {
    const p = this.perf; if (ms > 250) return; p.ms = lerp(p.ms, ms, .06); if (!this.auto || document.hidden) return; p.n++
    if (p.ms > 21.5) p.bad++; else p.bad = 0; if (p.ms < 14.2) p.good++; else p.good = 0
    const k = this.pipe.dyn || 1; if (p.bad > 90) { p.bad = 0; if (k > .62) this.pipe.dyn = k - .13; else if (this.pipe.qname !== 'low') { this.quality({ ultra: 'high', high: 'medium', medium: 'low' }[this.pipe.qname]); this.pipe.dyn = 1 } this.pipe.size(innerWidth, innerHeight, Math.min(devicePixelRatio || 1, 2), true); p.ms = 16 } else if (p.good > 1500 && k < 1) { p.good = 0; this.pipe.dyn = Math.min(1, k + .1); this.pipe.size(innerWidth, innerHeight, Math.min(devicePixelRatio || 1, 2), true) }
  }
  quality(q) { this.pipe.setQuality(q); this.arena.quality(this.pipe.q); this.vfx.k = this.pipe.q.particles }
  event(a, e) { if (this.slate.open) { this.slate.event(a); return } this['ev_' + this.s]?.(a, e) }
  pad(e) { if (e.on) { this.toast('Controller connected'); if (this.padLost && this.s === 'fight') { this.padLost = false; this.toast('Controller back. Resume when you are ready') } } else { this.toast('Controller unplugged'); if (this.s === 'fight' && !this.paused) { this.padLost = true; this.pause('Controller unplugged. Plug it back in, or carry on with the keyboard') } } }
  pointer() {
    const v = this.pipe.renderer.domElement, ray = new THREE.Raycaster(), uv = e => { const q = new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2); ray.setFromCamera(q, this.camera); const h = ray.intersectObject(this.arena.screen, false)[0]; return h?.uv }
    v.addEventListener('pointermove', e => { if (this.s !== 'menu' || this.slate.open) { v.style.cursor = ''; return } const u = uv(e), i = u ? this.film.hit(u) : -1; v.style.cursor = i >= 0 ? 'pointer' : ''; if (i >= 0) this.sel(i) })
    v.addEventListener('pointerdown', e => { this.audio.start(); if (this.slate.open) return; if (this.s === 'menu') { const u = uv(e), i = u ? this.film.hit(u) : -1; if (i >= 0) { this.sel(i); this.ev_menu('ok') } } else if (this.s === 'pick') { const x = e.clientX / innerWidth; this.ev_pick(x < .3 ? 'left' : x > .7 ? 'right' : 'ok', { dev: 'touch' }) } else if (this.s !== 'fight') this.event('ok', { dev: 'touch' }) })
    for (const n of ['keydown', 'pointerup', 'touchend', 'click']) addEventListener(n, () => this.audio.start(), { capture: true })      // phones only count a lifted finger as leave to play sound
  }
  light(on, k) { const L = { outlaw: { key: [2.2, -2.3, 2.7, '#ffcf9f', 50], fill: [2.6, 2.2, 1.9, '#ffb98a', 13], rimL: [-2.0, -1.7, 2.9, '#ff9a5a', 44], rimR: [-1.7, 2.0, 2.6, '#a9ccff', 50] }, ronin: { key: [2.4, 2.1, 3.0, '#ffe0b6', 74], rimL: [-1.8, -2.0, 2.8, '#ffb27a', 46], rimR: [-2.0, 1.8, 2.7, '#ff7a66', 40] }, hunter: { key: [2.4, -1.9, 3.3, '#dbeaff', 78], fill: [2.6, 2.3, 1.6, '#ffb27a', 16], rimL: [-1.9, -1.8, 2.8, '#8fc4ff', 74], rimR: [-1.8, 2.0, 2.6, '#ff9a4a', 50] }, tempest: { key: [2.5, 2.0, 3.0, '#ffe9d2', 46], fill: [2.6, -2.2, 1.4, '#7fd4ff', 20], rimL: [-1.9, -1.9, 2.6, '#58c8ff', 50], rimR: [-1.9, 1.9, 2.9, '#ffd2a0', 40] } }; this.arena.aim(on ? this.stations.at[k] : null, L[k], on === 2 ? 5 : 0) }

  // -- gate: the first key press is the projector switch (and unlocks sound) -------------------------------------------------------
  in_gate(a) { this.stations.show(); this.film.set('off'); this.arena.setMood({ house: .05, spots: 0, sign: 0, bulbs: 0, glow: .12, env: .1, tint: [.75, .85, 1.1] }, .01); this.dir.play((t, o) => { o.p.set(1.35 + .05 * Math.sin(t * .3), 1.95, 12.2); o.q.set(0, 1.35, 8.2); o.fov = 38 }, 0); this.gateEl.hidden = false; this.gateEl.textContent = this.input.last === 'pad' ? 'Press a button to start the projector' : matchMedia('(pointer:coarse)').matches ? 'Tap to start the projector' : 'Press any key to start the projector'; this.any = true }
  ev_gate() { this.audio.start(); this.go(this.opt.seen ? 'menu' : 'opening', { reveal: true }) }
  do_gate(dt) { this.draw(null, 1, dt, dt) ; if (this.input.tap.size && this.st > .2) { this.input.tap.clear(); this.ev_gate() } if (this.input.pads().some(p => p.buttons.some(b => b.pressed))) this.ev_gate() }
  out_gate() { this.gateEl.hidden = true }
  in_opening() { this.audio.ambience('room', 1, .6); this.audio.song(null, 0, .2); this.audio.sting('mus_open'); this.reelOpen = new Opening(this, this.stations); this.keys([['ok', 'Skip']]) }
  do_opening(dt) { if (!this.reelOpen.update(dt)) { this.opt.seen = true; this.save(); this.go('menu', { from: 'opening' }); return } this.draw(null, 1, dt, dt) }
  ev_opening(a) { if (['ok', 'back', 'start'].includes(a) && this.st > .4) { this.opt.seen = true; this.save(); this.go('menu', { reveal: true }) } }
  out_opening() { this.audio.sting(null); this.dir.release(0); this.light(0); this.stations.show(); this.stations.mend(); this.stations.ringOn = false; for (const k of RAIL) { this.stations.rest(k); this.stations.cast[k].fall = null } }

  // -- main menu, thrown on the physical screen -----------------------------------------------------------------------------------------
  menuItems() {
    const L = ['easy', 'normal', 'hard'], turn = d => { this.opt.level = L[(L.indexOf(this.opt.level) + d + 3) % 3]; this.save(); this.film.force = true }
    const touch = this.input.last === 'touch', alone = touch && !this.input.pads().length
    return { kicker: 'FRAMEBREAK   REEL 1', note: 'ANIMATION FIGHT CLUB', big: touch, sel: this.msel ?? (touch ? 1 : 0), items: [
      { label: 'VERSUS', hint: 'Two people, one keyboard or two controllers.', act: () => alone ? this.toast('Two people need a keyboard or controllers. Tap VS CPU to play on your own.', 4200) : this.go('pick', { mode: 'versus' }) },
      { label: 'VS CPU', get hint() { return touch ? 'Against the computer.' : `Against the machine. Left and right set how hard it fights: ${G.opt.level}.` }, act: () => this.go('pick', { mode: 'cpu' }), left: () => turn(-1), right: () => turn(1) },
      { label: 'TRAINING', hint: 'Frame data, hit volumes, input history and a patient dummy.', act: () => this.go('pick', { mode: 'training' }) },
      { label: 'REPLAYS', off: !this.reel.length, hint: this.reel.length ? 'Watch a saved fight through the workshop cameras.' : 'Finish a fight and it is kept here.', act: () => this.replays() },
      { label: 'HOW TO FIGHT', hint: 'Controls, and every move for all four fighters.', act: () => this.help() },
      { label: 'OPTIONS', hint: 'Picture, sound, camera shake, controllers.', act: () => this.options(() => this.slate.hide()) },
      { label: 'CREDITS', hint: 'Who and what made this.', act: () => this.credits() }] }
  }
  in_menu(a) {
    this.menu = this.menuItems(); if (this.menu.items[this.menu.sel].off) this.menu.sel = 0; this.input.solo = true; this.stations.show(); this.light(0); this.training.end(); this.show.end(); this.world = null; this.hud.show(false); this.film.set('menu', { menu: this.menu, force: true, quick: a.from !== 'opening' }); this.arena.setMood({ house: .52, spots: .22, sign: 1.05, bulbs: .9, chase: .6, beam: .035, scaffold: .8 }, a.reveal ? .4 : .7); this.audio.ambience('projector', .32, .8); this.audio.song('mus_menu', 1, .5)
    this.dir.play(this.stations.menuShot(), a.reveal || a.cut ? 0 : 1.15, 'menu'); this.menu.selT = this.time
    this.nav.innerHTML = ''; this.menu.items.forEach((it, i) => { const b = $('button', '', this.nav); b.textContent = it.label; b.disabled = !!it.off; b.tabIndex = -1; b.addEventListener('focus', () => this.sel(i)); b.addEventListener('click', () => { this.sel(i); this.ev_menu('ok') }) }); this.live()
  }
  live() { this.hud.say(`${this.menu.items[this.menu.sel].label}. ${this.menu.items[this.menu.sel].hint}`) }
  sel(i) { const m = this.menu; if (i === m.sel || m.items[i].off) return; m.sel = i; this.msel = i; m.selT = this.time; this.film.force = true; this.audio.play('ui_move', { gain: .5 }); this.live() }
  ev_menu(a) { const m = this.menu, it = m.items[m.sel]; if (a === 'up' || a === 'down') { let i = m.sel; do i = (i + (a === 'up' ? -1 : 1) + m.items.length) % m.items.length; while (m.items[i].off); this.sel(i) } else if ((a === 'left' || a === 'right') && it[a]) { it[a](); this.audio.play('ui_move', { gain: .5 }); this.live() } else if (a === 'ok') { this.audio.play('ui_ok', { gain: .8 }); it.act() } }
  do_menu(dt) { this.draw(null, 1, dt, dt) }
  out_menu() { this.nav.innerHTML = ''; this.slate.hide() }

  // -- choosing: a camera rail past the four benches --------------------------------------------------------------------------------------
  in_pick({ mode, ids }) { this.mode = mode; this.turnOf = 0; this.ids = [null, null]; this.pos = this.goal = clamp(RAIL.indexOf(this.lastIds?.[0] ?? 'outlaw'), 0, 3); this.locked = 0; this.input.solo = mode !== 'versus'; this.film.set('blank', { k: .4 }); this.audio.ambience('room', 1, .6); this.audio.song('mus_menu', .8, .4); this.swoop = 1; this.pickCam(); this.card() }
  pickCam() {
    const S = this.stations, from = { p: this.dir.p.clone(), q: this.dir.q.clone() }, first = this.prev === 'menu' && this.swoop; this.swoop = 0; const T = first ? 1.5 : .5, start = S.rail(this.pos), via = new THREE.Vector3(-4.9 * (start.p.x < 0 ? 1 : -1), 3.3, start.p.z > 0 ? 3 : -4.6), crv = first ? new THREE.CatmullRomCurve3([from.p, via, start.p], false, 'centripetal') : null
    this.dir.play((t, o) => { const r = S.rail(this.pos), u = clamp(t / T), k = u * u * (3 - 2 * u); if (first && u < 1) { crv.getPoint(k, o.p); o.q.lerpVectors(from.q, r.q, smooth(.15, .9, u)) } else { o.p.copy(r.p); o.q.copy(r.q) } o.p.y += .012 * Math.sin(t * 1.1); o.fov = first ? lerp(46, r.fov, k) : r.fov; o.dof = .004 * k; o.focus = null; o.range = 2.2 }, first ? 0 : T, 'pick')
  }
  get who() { return RAIL[Math.round(this.goal)] }
  card() {
    const k = this.who, c = CARD[k], who = this.mode === 'versus' ? `Player ${this.turnOf + 1} chooses` : this.turnOf ? (this.mode === 'training' ? 'Choose the dummy' : 'Choose your opponent') : 'Choose your fighter', e = this.pickEl; e.classList.remove('in')
    e.innerHTML = `<span class="who"></span><h1></h1><p></p><p class="made"></p><dl>${STATS.map((s, i) => `<div><dt>${s}</dt><dd aria-label="${c.stat[i]} of 5">${[1, 2, 3, 4, 5].map(n => `<i class="${n <= c.stat[i] ? 'f' : ''}"></i>`).join('')}</dd></div>`).join('')}</dl>`; e.children[0].textContent = who; e.children[1].textContent = c.name; e.children[2].textContent = c.line; e.children[3].textContent = c.made; void e.offsetWidth; setTimeout(() => this.s === 'pick' && e.classList.add('in'), 130); this.hud.say(`${who}. ${c.name}. ${c.line}`)
    this.keys([['lr', 'Next fighter'], ['ok', 'Choose'], ['back', 'Back']], [['back', 'Back'], ['left', '◀', 'Previous fighter', !this.goal], ['right', '▶', 'Next fighter', this.goal > 2], ['ok', 'Choose']]); this.light(2, k); const q = { house: .52, spots: .92, sign: .8, bulbs: .8, beam: .012 }; for (const n of RAIL) q['st_' + n] = n === k ? 1.35 : .5; this.arena.setMood(q, .35); const st = this.stations; if (st.cast[k].p.clipName !== 'idle') st.rest(k)
  }
  ev_pick(a, e = {}) {
    if (this.locked > 0) { if (a === 'ok' && this.locked < .75) this.locked = .01; return }
    if (a === 'left' || a === 'right') { const g = clamp(Math.round(this.goal) + (a === 'left' ? -1 : 1), 0, 3); if (g !== this.goal) { this.goal = g; this.audio.play('ui_move', { gain: .6 }); this.audio.play('whoosh_heavy', { gain: .25, rate: .8 }); this.card() } }
    else if (a === 'ok') { const k = this.who; this.ids[this.turnOf] = k; if (this.mode === 'versus' && e.dev?.startsWith('pad')) { const i = +e.dev.slice(3); if (this.input.pads().length > 1 || this.turnOf === 0) this.input.claim(i, this.turnOf) } this.audio.play('ui_ok', { gain: .9 }); this.audio.say('director', 'say_name_' + k, { when: .14, rank: 5 }); this.stations.play(k, 'select', { blend: 6, then: 'idle' }); this.dir.play(this.stations.closeShot(k), .28, 'close'); this.locked = 1.15; this.pickEl.classList.remove('in'); this.keys([]); this.arena.setMood({ house: .30, spots: 1.05, sign: .6, bulbs: .6, ['st_' + k]: 1.5, chase: 1 }, .2); const c = this.stations.cast[k]; c.v.emote('brow_down', .5, 1) }
    else if (a === 'back' || a === 'start') { this.audio.play('ui_back', { gain: .7 }); if (this.turnOf) { this.turnOf = 0; this.takenEl.hidden = true; this.goal = RAIL.indexOf(this.ids[0]); this.ids = [null, null]; this.card() } else this.go('menu') }
  }
  do_pick(dt) {
    this.pos = Math.abs(this.goal - this.pos) < .002 ? this.goal : damp(this.pos, this.goal, 5.6, dt); const lo = Math.floor(this.pos), v = new Set([RAIL[lo], RAIL[Math.min(3, Math.ceil(this.pos))], this.who]); if (this.st < 1.6) { v.add('outlaw') } this.stations.show(...v)
    if (this.locked > 0 && (this.locked -= dt) <= 0) { this.locked = 0; if (this.turnOf === 0) { this.turnOf = 1; this.takenEl.textContent = `${this.mode === 'versus' ? 'Player 1' : 'You'}: ${CARD[this.ids[0]].name.replace('THE ', '')}`; this.takenEl.hidden = false; this.goal = this.goal < 2 ? this.goal + 1 : this.goal - 1; this.pickCam(); this.card() } else { this.lastIds = [...this.ids]; this.go('walkon', { ids: this.ids }); return } }
    this.draw(null, 1, dt, dt)
  }
  out_pick() { this.pickEl.classList.remove('in'); this.takenEl.hidden = true; this.stations.show(); this.light(0) }

  // -- on to the stage ------------------------------------------------------------------------------------------------------------------------
  in_walkon({ ids }) { this.ids = ids; this.show.end(); this.walk = new WalkOn(this, this.assets, ids); this.arena.setMood({ chase: 1, bulbs: 1.2 }, .5); this.film.set('card', { a: `${NAMES[ids[0]]}`, b: `versus ${NAMES[ids[1]].toLowerCase()}`, size: 170, k: .7 }); this.audio.ambience('room', .8, .6); this.audio.song(this.theme, .8, .35); this.keys([['ok', 'Skip']]) }
  /** The opponent's music, the way a film gives its villain a theme. */
  get theme() { return 'mus_' + (this.ids?.[1] || 'ronin') }
  do_walkon(dt) { this.acc += dt; let n = 0; while (this.acc >= TICK && n++ < 4) { this.acc -= TICK; this.walk.tick() } if (n > 4) this.acc = 0; this.walk.frame(clamp(this.acc / TICK), dt); if (this.walk.done || this.st > 4.5) { this.go('fight', { ids: this.ids, mode: this.mode }); return } this.draw(null, 1, dt, dt) }
  ev_walkon(a) { if (['ok', 'back', 'start'].includes(a) && this.st > .15) this.go('fight', { ids: this.ids, mode: this.mode }) }
  out_walkon() { this.audio.hush(0); this.audio.hush(1); this.walk.end(); this.walk = null }

  // -- the fight ------------------------------------------------------------------------------------------------------------------------------------
  in_fight({ ids, mode = 'cpu', a, b, seed, cpu }) {
    ids ||= [a || 'ronin', b || 'outlaw']; this.ids = this.lastIds = ids; this.mode = mode; const tr = mode === 'training', sides = ids.map(id => ({ id })); if (mode === 'cpu') sides[1].cpu = this.opt.level; if (mode === 'demo') { const l = (cpu || 'hard,hard').split(','); sides[0].cpu = l[0]; sides[1].cpu = l[1] || l[0] } if (tr) sides[1].dummy = this.training.set.dummy
    this.input.solo = mode !== 'versus'; this.match = new Match(this.packs, sides, { seed: seed ? +seed : (Date.now() % 1e6) + 1, training: tr, infinite: tr && this.training.set.meter }); this.world = this.match.world; this.hud.bind(this.world, ids.map(k => NAMES[k])); this.show.begin(this.world, this.assets); this.dir.shot = null; this.dir.blend = 1; this.light(0); this.arena.setMood({}, .3)
    this.hud.show(true); this.film.set('clock', { world: this.world, names: ids.map(k => NAMES[k]), k: .8 }); this.acc = 0; this.paused = false; this.over = false; this.audio.ambience('room', .8, .5); this.audio.sting(null); this.audio.song(this.theme, tr ? .5 : .84, .3); this.show.tick(this.world.events); if (tr) this.training.begin(this.match, this.show); else { this.dir.intro(true); this.hud.round(1); this.audio.play('round', { gain: .9 }); this.audio.say('director', 'say_take1', { when: .5, rank: 5 }) }
    if (!this.taught && !tr && mode !== 'demo') { this.taught = true; this.keys(['L', 'H', 'S', 'G', 'J', 'd', 'D', 'L+G', 'H+S'].map(k => [k, word(k, ids[0])]), []); this.later(9, () => this.s === 'fight' && this.keys([])); if (this.input.last === 'touch') this.later(1.6, () => this.s === 'fight' && this.toast(`Walk up to them with the stick, then press ${word('L', ids[0])}`, 5200)) } else if (tr) this.keys([['back', 'Dummy and display'], ['Backspace', 'Reset']], [])
  }
  do_fight(dt) {
    const w = this.world; let rate = this.paused ? 0 : this.show.rate(dt) * (this.training.on ? this.training.set.speed : 1); if (this.training.step) { rate = 0; this.training.step = false; this.tick1() } this.acc += dt * rate; let n = 0
    while (this.acc >= TICK - 1e-9 && n++ < 4) { this.acc -= TICK; this.tick1() } if (n > 4) this.acc = 0
    if (this.show.slow > 0 && !this.dipped) { this.dipped = true; this.audio.dip(.8, .5) } else if (this.show.slow <= 0) this.dipped = false
    if (this.training.on) this.training.frame(dt); this.draw(this.show, clamp(this.acc / TICK), dt, dt * rate)
  }
  tick1() { const e = this.match.step(this.input.read()); this.show.tick(e); if (this.training.on) this.training.tick(e); for (const x of e) { if (x.t === 'ko' && !this.training.on) this.film.set('card', { a: x.winner === null ? 'BOTH' : 'CUT', b: x.winner === null ? '' : `${NAMES[this.ids[x.winner]].toLowerCase()} takes it`, k: 1 }); if (x.t === 'round' && !this.training.on) this.film.set('clock', { world: this.world, names: this.ids.map(k => NAMES[k]), k: .8 }); if ((x.t === 'hit' || x.t === 'launch' || x.t === 'superhit') && x.d !== undefined) this.input.rumble(x.d, x.heavy || x.big ? .9 : .35, x.heavy || x.big ? 150 : 70) } }
  ev_fight(a, e) { if (this.over) return; if (a === 'start' || (a === 'back' && e.code !== 'KeyK' && !(e.dev || '').startsWith('pad'))) { if (e.code === 'Backspace' && this.training.on) { this.training.reset(); return } this.pause() } }
  pause(why) {
    if (this.paused || this.over) return; this.paused = true; this.hush(); this.audio.play('ui_back', { gain: .7 }); this.audio.dip(.6, .1); const back = () => { this.slate.hide(); this.paused = false; this.input.flush(); this.input.down.clear() }
    const items = [{ label: 'Resume', act: back }]; if (this.training.on) items.push(...this.training.items()); items.push({ label: 'Move list', act: () => this.help(this.ids[0], () => { this.paused = false; this.pause(why) }) }, { label: 'Options', act: () => this.options(() => { this.paused = false; this.pause(why) }) }, { label: this.training.on ? 'Change fighters' : 'Start over', act: () => { this.slate.hide(); this.paused = false; if (this.training.on) this.go('pick', { mode: 'training' }); else this.go('fight', { ids: this.ids, mode: this.mode }) } }, { label: 'Main menu', act: () => { this.slate.hide(); this.paused = false; this.go('menu') } })
    this.slate.show({ title: this.training.on ? 'TRAINING' : 'PAUSED', sub: why || `${NAMES[this.ids[0]]} v ${NAMES[this.ids[1]]}`, items, back })
  }
  onMatch(e) {
    if (this.s !== 'fight' || this.over) return; this.over = true; const rec = { ...this.match.record(), when: Date.now(), winner: e.winner, wins: this.world.fighters.map(f => f.wins) }; this.reel.unshift(rec); this.reel.length = Math.min(this.reel.length, 6); store.set('replays', { list: this.reel }); this.results(e.winner)
  }
  results(w) {
    if (w !== null) { this.audio.song(null, 0, .5); this.audio.sting('mus_win'); this.audio.say('director', 'say_wins_' + this.ids[w], { when: .9, rank: 8 }) }
    const again = () => { this.slate.hide(); this.go('fight', { ids: this.ids, mode: this.mode }) }; this.keys([])
    this.slate.show({ title: w === null ? 'BOTH DOWN' : `${NAMES[this.ids[w]]} WINS`, sub: this.world.fighters.map(f => f.wins).join(' : '), items: [{ label: 'Rematch', act: again }, { label: 'Watch the replay', act: () => { this.slate.hide(); this.go('replay', { rec: this.reel[0] }) } }, { label: 'Change fighters', act: () => { this.slate.hide(); this.go('pick', { mode: this.mode === 'demo' ? 'cpu' : this.mode }) } }, { label: 'Main menu', act: () => { this.slate.hide(); this.go('menu') } }] })
  }
  out_fight(next) { this.audio.sting(null); for (const i of [0, 1]) this.audio.hush(i); this.hud.show(false); this.paused = false; this.slate.hide(); this.dir.release(0); this.show.look.mono = this.show.look.monoW = 0; if (this.training.on && next !== 'fight') this.training.end(); if (next !== 'replay' && next !== 'fight') this.show.end(); this.vfx.clear() }

  // -- replay: the whole fight is known in advance, so cameras and slow motion are cut to it ------------------------------------------------------------
  replays() { const back = () => this.slate.hide(); this.slate.show({ title: 'REPLAYS', sub: `${this.reel.length} on the shelf`, items: [...this.reel.map(r => ({ label: `${NAMES[r.sides[0]]} v ${NAMES[r.sides[1]]}`, value: () => `${r.wins.join(' : ')}   ${Math.round(r.ticks / 60)} s`, act: () => { this.slate.hide(); this.go('replay', { rec: r }) }, hint: new Date(r.when).toLocaleString() })), { label: 'Back', act: back }], back }) }
  in_replay({ rec }) {
    this.rec = rec; this.input.solo = true; const scan = new Replay(this.packs, rec), beats = [], fight = [[0, 0]]; while (!scan.done) for (const e of scan.step()) { if (e.t === 'superhit' && e.big) beats.push([scan.t, 1]); else if ((e.t === 'hit' || e.t === 'launch') && (e.dmg > 88 || e.counter)) beats.push([scan.t, .55]); else if (e.t === 'ko' || e.t === 'ringout') beats.push([scan.t, 1]); else if (e.t === 'parry' || e.t === 'trap') beats.push([scan.t, .7]); if (e.t === 'super') fight.push([scan.t, 1]) }
    this.beats = beats.filter((b, i) => i === 0 || b[0] - beats[i - 1][0] > 40); this.rep = new Replay(this.packs, rec); this.world = this.rep.world; this.ids = rec.sides; this.hud.bind(this.world, rec.sides.map(k => NAMES[k])); this.show.begin(this.world, this.assets); this.hud.show(false); this.film.set('card', { a: 'PLAYBACK', b: `${NAMES[rec.sides[0]]} v ${NAMES[rec.sides[1]]}`.toLowerCase(), size: 160, k: .6 }); this.acc = 0; this.rp = { play: true, speed: 1, cam: 'auto', hud: false, seg: -1, until: 0 }; this.audio.song(this.theme, .8, .3); this.rkeys(); this.light(0); this.arena.setMood({}, .3)
  }
  rkeys() { const r = this.rp, play = ['ok', r.play ? 'Pause' : 'Play'], sp = `Speed ${r.speed}×`, cam = `Camera: ${r.cam}`, end = ['back', 'Done']; this.keys([play, ['lr', sp], ['ud', cam], end], [end, ['down', cam], ['slower', sp], play]) }
  ev_replay(a) { const r = this.rp, S = [.1, .25, .5, 1], C = ['auto', 'game', 'low', 'orbit', 'shoulder', 'long']; if (a === 'ok') r.play = !r.play; else if (a === 'left' || a === 'right') r.speed = S[clamp(S.indexOf(r.speed) + (a === 'left' ? -1 : 1), 0, 3)]; else if (a === 'slower') r.speed = S[(S.indexOf(r.speed) + 3) % 4]; else if (a === 'up' || a === 'down') { r.cam = C[(C.indexOf(r.cam) + (a === 'up' ? -1 : 1) + C.length) % C.length]; r.until = 0 } else if (a === 'back' || a === 'start') { this.go(this.prev === 'fight' ? 'menu' : 'menu'); return } this.rkeys() }
  do_replay(dt) {
    const r = this.rp, p = this.rep; let k = 1; if (r.cam !== 'game') for (const [t, w] of this.beats) { const d = p.t + this.acc / TICK - t; if (d > -7 && d < 16) k = Math.min(k, lerp(1, .22, w * smooth(-7, -2, d) * (1 - smooth(8, 16, d)))) }
    const rate = r.play ? r.speed * k * (this.show.slow > 0 ? .8 : 1) : 0; if (this.show.slow > 0) this.show.slow -= dt; this.acc += dt * rate; let n = 0; while (this.acc >= TICK && n++ < 4 && !p.done) { this.acc -= TICK; const e = p.step(); this.show.tick(e) }
    this.replayCam(dt); this.hud.show(r.hud); this.draw(this.show, clamp(this.acc / TICK), dt, dt * rate); if (p.done && !this.slate.open) { r.play = false; this.slate.show({ title: 'END OF REEL', sub: `${NAMES[this.ids[0]]} v ${NAMES[this.ids[1]]}`, items: [{ label: 'Play it again', act: () => { this.slate.hide(); this.go('replay', { rec: this.rec }) } }, { label: 'Rematch', act: () => { this.slate.hide(); this.go('fight', { ids: this.ids, mode: this.mode && this.mode !== 'demo' ? this.mode : 'cpu' }) } }, { label: 'Main menu', act: () => { this.slate.hide(); this.go('menu') } }], back: () => { this.slate.hide(); this.go('menu') } }) }
  }
  /** Cut on quiet moments, never while a combo is landing. Authored super, KO and victory shots keep priority. */
  replayCam(dt) { const r = this.rp, d = this.dir; if (d.shot && !d.name.startsWith('replay')) return; r.until -= dt; const busy = this.world.fighters.some(f => f.combo > 1 || f.stop > 0); if (r.cam === 'game') { if (d.name.startsWith('replay')) d.release(.5); return } if ((r.until > 0 || (busy && d.name.startsWith('replay'))) && d.shot) return; const plan = r.cam === 'auto' ? ['low', 'long', 'orbit', 'shoulder', 'low', 'orbit'] : [r.cam]; r.seg++; const nm = plan[r.seg % plan.length]; d.play(REPLAY[nm](r.seg), 0, 'replay-' + nm); r.until = r.cam === 'auto' ? 3.4 + (r.seg * 7 % 5) * .35 : 1e9 }
  out_replay() { this.slate.hide(); this.dir.release(0); this.show.end(); this.vfx.clear() }

  // -- written on the slate --------------------------------------------------------------------------------------------------------------------------------
  options(back) {
    const o = this.opt, pct = k => ({ value: () => `${Math.round(o[k] * 100)}%`, left: () => set(k, clamp(o[k] - .1)), right: () => set(k, clamp(o[k] + .1)) }), set = (k, v) => { o[k] = Math.round(v * 100) / 100; this.audio.setVolumes(o); this.save() }, pick = (k, L, f) => ({ value: () => L.find(q => q[0] === o[k])?.[1] ?? L[0][1], left: () => { o[k] = L[(L.findIndex(q => q[0] === o[k]) - 1 + L.length) % L.length][0]; f?.(); this.save() }, right: () => { o[k] = L[(L.findIndex(q => q[0] === o[k]) + 1) % L.length][0]; f?.(); this.save() } })
    this.slate.show({ title: 'OPTIONS', items: [
      { label: 'Picture', hint: 'Auto lowers resolution, then detail, only if frames run late.', ...pick('quality', [['auto', 'Auto'], ['low', 'Low'], ['medium', 'Medium'], ['high', 'High'], ['ultra', 'Ultra']], () => { this.auto = o.quality === 'auto'; this.pipe.dyn = 1; this.quality(o.quality === 'auto' ? 'high' : o.quality) }) },
      { label: 'Camera impact', hint: 'How far a heavy blow moves the camera.', ...pick('shake', [[1, 'Full'], [.5, 'Half'], [0, 'None']]) }, { label: 'Flashes', hint: 'Turns down hit flashes and strobing bulbs.', ...pick('flash', [[1, 'On'], [0, 'Reduced']], () => { shared.calm.value = o.flash ? 1 : .2 }) },
      { label: 'Computer opponent', hint: 'How hard it fights.', ...pick('level', [['easy', 'Easy'], ['normal', 'Normal'], ['hard', 'Hard']]) }, { label: 'Volume', ...pct('master') }, { label: 'Effects', ...pct('sfx') }, { label: 'Voices', ...pct('voice') }, { label: 'Music', ...pct('music') },
      { label: 'One controller plays', hint: 'In Versus, when only one controller is plugged in.', ...pick('pad', [[1, 'Player 2'], [0, 'Player 1']], () => { this.input.onePadSeat = o.pad; this.input.padSeat = {} }) },
      ...(this.s === 'menu' ? [{ label: 'Watch the opening', act: () => { this.slate.hide(); this.go('opening') } }] : []), { label: 'Back', act: back }], back })
  }
  help(first, back = () => this.slate.hide()) {
    const L = LABEL[this.input.last], touch = this.input.last === 'touch', key = k => L[k] || ''; let i = Math.max(0, RAIL.indexOf(first || 'outlaw'))
    const row = (k, t) => `<li><span>${k}</span><p>${t}</p></li>`, page = () => {
      const id = RAIL[i], F = FIGHTERS[id], all = [row(`<kbd>${touch ? 'Stick' : `Walk<i>${L.walk}</i>`}</kbd>`, touch ? 'Walk. Up steps around them, down is the same as Duck.' : 'Up steps around them.'), ...BUTTONS.map(([k, t]) => row(caps(k, id, key), t))]
      return `<div class="cols"><div><h3>THE BUTTONS</h3><ul class="moves${touch ? '' : ' keyed'}">${all.join('')}</ul><p>${touch ? 'A + means both at once. Hold the first and slide your thumb onto the second, or use two fingers.' : 'A + means both at once.'} Forward is towards the other fighter, Back is away.</p><p>Knock them off an open edge and you win the round. The padded wall at the back bounces them in again.</p></div><div><h3>${CARD[id].name}</h3><ul class="moves long">${F.guide.map(([k, t]) => row(caps(k, id), t)).join('')}</ul><h3>COMBOS</h3><ul class="moves long">${F.combos.map(c => row(caps(c.seq, id), c.name + (c.meter ? ', with a full SUPER bar' : ''))).join('')}</ul></div></div>`
    }
    const menu = { title: 'HOW TO FIGHT', sub: 'Every move, in words', wide: true, get body() { return page() }, items: [{ label: 'Fighter', value: () => NAMES[RAIL[i]], left: () => { i = (i + 3) % 4; redo() }, right: () => { i = (i + 1) % 4; redo() } }, { label: 'Back', act: back }], back }, redo = () => { this.slate.el.querySelector('.body').innerHTML = page() }; this.slate.show(menu)
  }
  credits() { const back = () => this.slate.hide(); this.slate.show({ title: 'CREDITS', wide: true, body: `<div class="cols"><div><h3>MADE FOR THIS GAME</h3><p>Fighters, costumes, weapons, rigs, animation, workshop and effects were built from code in Blender and Python. No motion capture, no store-bought characters.</p><h3>SOUND</h3><p>Sound effects, voices and music were made with ElevenLabs, then chosen, cut and mixed for this game. The voices are AI voices.</p><h3>THE FIGHTERS</h3><p>The Outlaw, the Ronin, the Hunter and the Tempest are original characters.</p></div><div><h3>STANDING ON</h3><p>MakeHuman base mesh and body shapes (CC0). Poly Haven props, textures and light references (CC0). three.js, meshoptimizer and fflate (MIT). Anton, Barlow Condensed and Special Elite typefaces (Open Font License and Apache 2.0). Rig practice studied from Nightglass Kestrel by Kevin Ngo.</p><p>Full list with links: CREDITS.md</p></div></div>`, items: [{ label: 'Back', act: back }], back }) }
}
const G = new Game()
G.init()
