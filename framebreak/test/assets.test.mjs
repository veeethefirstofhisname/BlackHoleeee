// Shipped assets: every clip the simulation and the show ask for exists, models are right side out, nothing is oversized.
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { packs, names } from './util.js'
import { FIGHTERS } from '../src/sim/moves/index.js'
const root = fileURLToPath(new URL('..', import.meta.url))
test('every move has its clip, active frames fall inside it, and strike points exist', () => {
  for (const n of names) for (const [k, m] of Object.entries(FIGHTERS[n].moves)) { const c = packs[n].get(m.clip); for (const h of m.hits) { assert.ok(h.at[1] <= c.frames, `${n} ${k}`); for (const p of h.pts) assert.ok(p in packs[n].index, `${n} ${k} ${p}`) } if (m.cancel) assert.ok(m.cancel.to <= c.frames, `${n} ${k} cancel`) }
})
test('at least twenty distinct states per fighter, none a mirror of another', () => {
  for (const n of names) { const p = packs[n], C = Object.values(p.clips), pick = c => Array.from({ length: 12 }, (_, i) => Math.round(i * (c.n - 1) / 11)); const f = C.map(c => pick(c).map(t => Array.from(c.q.subarray(t * p.nb * 4, (t + 1) * p.nb * 4)))); let distinct = 0; const sw = p.bones.map(b => p.bones.indexOf(b.endsWith('_l') ? b.slice(0, -1) + 'r' : b.endsWith('_r') ? b.slice(0, -1) + 'l' : b)); const body = p.bones.map((b, i) => i).filter(i => !/thumb|index|middle|ring|pinky|eye|ram|coil|blade|saya|weapon|root/.test(p.bones[i]) && sw[i] >= 0); const ang = (A, B, m) => { let s = 0, k = 0; for (let t = 0; t < 12; t++) for (const i of body) { const j = m ? sw[i] : i, a = i * 4, b = j * 4, x = A[t], y = B[t], d = m ? x[a] * y[b] - x[a + 1] * y[b + 1] - x[a + 2] * y[b + 2] + x[a + 3] * y[b + 3] : x[a] * y[b] + x[a + 1] * y[b + 1] + x[a + 2] * y[b + 2] + x[a + 3] * y[b + 3]; s += 2 * Math.acos(Math.min(1, Math.abs(d) / 32767 / 32767)); k++ } return s / k * 57.3 }
    for (let i = 0; i < C.length; i++) { let min = 99; for (let j = 0; j < i; j++) min = Math.min(min, ang(f[i], f[j], false), ang(f[i], f[j], true)); if (min > 3.0) distinct++ } assert.ok(distinct >= 20, `${n}: ${distinct}`); console.log(`# ${n}: ${C.length} clips, ${distinct} differ from every earlier clip and its mirror by more than 3 degrees per joint`) }
})
test('models are right side out', { skip: !readdirSync(root + 'tools').includes('node_modules') }, () => { const r = spawnSync(process.execPath, ['tools/winding.mjs', ...[...names, 'dragon'].map(n => `assets/fighters/${n}.glb`)], { cwd: root, encoding: 'utf8' }); assert.equal(r.status, 0, r.stdout) })
test('texture sheets are filled, and no two patches of cloth share texels', { skip: !readdirSync(root + 'tools').includes('node_modules') }, () => { const r = spawnSync(process.execPath, ['tools/sheetuse.mjs', ...names.map(n => `assets/fighters/${n}.glb`)], { cwd: root, encoding: 'utf8' }); assert.equal(r.status, 0, r.stdout + r.stderr) })
test('every sound cue the game plays exists', () => {
  const list = JSON.parse(readFileSync(root + 'assets/audio/sounds.json')), cues = Object.values(list.files).flat(), have = new Set(cues.map(c => c.name.split('~')[0])), songs = new Set(Object.values(list.songs).flat().map(c => c.name)), src = ['src/main.js', 'src/game/show.js', 'src/game/stations.js', 'src/ui/slate.js', 'src/game/training.js'].map(f => readFileSync(root + f, 'utf8')).join('\n')
  for (const m of src.matchAll(/(snd|play|au|song|ambience|sting)\('([a-z_0-9]+)'/g)) { if (/song|ambience|sting/.test(m[1])) assert.ok(songs.has(m[2]), `music ${m[2]}`); else if (!/_$/.test(m[2]) && !['entrance', 'select', 'idle', 'jump', 'fall', 'land', 'walk_f'].includes(m[2])) assert.ok(have.has(m[2]), m[2]) }
  for (const f of names) { for (const p of ['super_', 'charge_', 'win_', 'say_name_', 'say_wins_']) assert.ok(have.has(p + f), p + f); assert.ok(songs.has('mus_' + f), `${f} has a theme`) }
  for (const k of ['take1', 'take2', 'take3', 'action', 'cut', 'frame', 'film', 'onetake', 'both']) assert.ok(have.has('say_' + k), k)
  // people who fight do not moan: the women make no sound at all, the men only grunt, and briefly
  for (const c of cues) { assert.ok(!/^(vo|say)_(hunter|tempest)/.test(c.name), `${c.name}: no voice for her`); if (/^vo_/.test(c.name)) assert.ok(c.len < .66, `${c.name} goes on for ${c.len} s`) } for (const f of ['outlaw', 'ronin']) for (const k of ['light', 'heavy', 'hurt', 'pain']) assert.ok(have.has(`vo_${f}_${k}`), `${f} ${k}`)
  for (const c of cues) assert.ok(c.gain > .02 && c.gain < 4 && c.len > .05, `${c.name} gain ${c.gain} length ${c.len}`); for (const [c] of Object.values(list.songs)) if (c.loop) assert.ok(c.back > c.at && c.at + c.len > c.back + 8, `${c.name} goes round over at least eight seconds`)
  // blows are heard on the frame they land: nothing in front of them
  for (const [f, L] of Object.entries(list.files)) { const r = spawnSync('ffmpeg', ['-v', 'error', '-i', root + 'assets/audio/' + f, '-f', 'f32le', '-ac', '1', '-ar', '22050', '-'], { maxBuffer: 1 << 28 }); if (r.error) return; const d = new Float32Array(r.stdout.buffer, r.stdout.byteOffset, r.stdout.length >> 2); let k = 0; while (Math.abs(d[k]) < .3) k++; const shift = k / 22050 - list.click
    for (const c of L) if (/^(punch|slash|blade|splash|block|slam|bodyfall|parry|thump)_?/.test(c.name) && c.name !== 'blades_out') { const a = Math.round((c.at + shift) * 22050), n = Math.round(.25 * 22050); let top = 0; for (let i = 0; i < n; i++) top = Math.max(top, Math.abs(d[a + i])); let i = 0; while (i < n && Math.abs(d[a + i]) < top * .25) i++; assert.ok(i / 22050 < .03, `${c.name} lands ${(i / 22.05).toFixed(0)} ms late`) } }
})
test('no file is too big to host', () => { const walk = d => readdirSync(d, { withFileTypes: true }).flatMap(e => e.name === 'node_modules' ? [] : e.isDirectory() ? walk(d + '/' + e.name) : [d + '/' + e.name]); let t = 0; for (const f of walk(root + 'assets')) { const s = statSync(f).size; t += s; assert.ok(s < 25e6, f) } assert.ok(t < 70e6, `${(t / 1e6).toFixed(0)} MB`) })
test('limbs do not flip: no joint turns more than 125 degrees in one frame, no walk dips', () => {
  for (const n of names) { const p = packs[n], bones = p.bones.map((b, i) => i).filter(i => /arm|hand|thigh|calf|foot/.test(p.bones[i]))
    for (const c of Object.values(p.clips)) for (const i of bones) for (let f = 1; f < c.n; f++) { const a = ((f - 1) * p.nb + i) * 4, b = (f * p.nb + i) * 4, d = c.q[a] * c.q[b] + c.q[a + 1] * c.q[b + 1] + c.q[a + 2] * c.q[b + 2] + c.q[a + 3] * c.q[b + 3], g = 2 * Math.acos(Math.min(1, Math.abs(d) / 32767 / 32767)) * 57.3; assert.ok(g < 125, `${n} ${c.name} frame ${f} ${p.bones[i]} turns ${g.toFixed(0)} degrees`) }
    for (const w of ['walk_f', 'walk_b', 'side_l', 'side_r']) { const c = p.get(w), y = Array.from({ length: c.n }, (_, i) => c.pelvis[i * 3 + 1]); assert.ok(Math.max(...y) - Math.min(...y) < .06, `${n} ${w} dips ${((Math.max(...y) - Math.min(...y)) * 100).toFixed(0)} cm`) } }
})
test('arms stay human: elbows, wrists and forearms within what a person can do', () => {
  // angle between a bone's own axis and its parent's, straight from the shipped rotations: 0 is a straight arm or a straight wrist
  const bend = (q, k) => { const x = q[k] / 32767, z = q[k + 2] / 32767; return Math.acos(Math.max(-1, Math.min(1, 1 - 2 * (x * x + z * z)))) * 180 / Math.PI }
  for (const [n, p] of Object.entries(packs)) for (const s of ['l', 'r']) {
    const e = p.bones.indexOf('lowerarm_' + s), h = p.bones.indexOf('hand_' + s); let poses = 0, elbow = 0, wrist = 0, worst = [0, 0]
    for (const c of Object.values(p.clips)) for (let f = 0; f < c.n; f++) { const a = bend(c.q, (f * p.nb + e) * 4), b = bend(c.q, (f * p.nb + h) * 4); poses++; if (a > 148) elbow++; if (b > 72) wrist++; worst = [Math.max(worst[0], a), Math.max(worst[1], b)] }
    assert.ok(elbow / poses < .006, `${n} ${s}: elbow folds past 148 degrees in ${elbow} of ${poses} poses, worst ${worst[0].toFixed(0)}`); assert.ok(wrist / poses < .006, `${n} ${s}: wrist bends past 72 degrees in ${wrist} of ${poses} poses, worst ${worst[1].toFixed(0)}`)
  }
})
