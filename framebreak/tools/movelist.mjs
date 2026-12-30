// Writes docs/MOVES.md from the same records the game plays, so the document cannot drift.
import { writeFileSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { FIGHTERS } from '../src/sim/moves/index.js'
const root = fileURLToPath(new URL('..', import.meta.url)), L = ['# Move list', '', 'Generated from the game\'s own move records by `node tools/movelist.mjs`. Frames are 60 per second. Startup is the first active frame; recovery runs from the last active frame to the end of the clip. Damage is before scaling, and the defender\'s toughness is applied afterwards.', '', 'Buttons: **L** light, **H** heavy, **S** special, **G** guard, **J** jump, **D** dodge. Arrows are relative to the opponent: → toward, ← away, ↓ crouch.', '']
for (const id of ['outlaw', 'ronin', 'hunter', 'tempest']) {
  const F = FIGHTERS[id], clips = Object.fromEntries(JSON.parse(readFileSync(`${root}assets/fighters/${id}.anim.json`)).clips.map(c => [c.name, c.frames])), cmd = {}
  for (const c of F.commands) cmd[c.move] = (c.air ? 'air ' : '') + ({ down: '↓ ', fwd: '→ ', back: '← ' }[c.dir] || '') + (c.hold ? c.hold + ' + ' : '') + (c.all ? c.all.join(' + ') : c.press)
  for (const [a, m] of Object.entries(F.chains)) for (const [k, b] of Object.entries(m)) if (!cmd[b]) cmd[b] = `${a.replace('_', ' ')}, then ${k.replace('down+', '↓ ')}`
  L.push(`## ${F.name}`, '', `*${F.style}.* Weight ${F.weight}, takes ${Math.round(F.tough * 100)}% damage, ${F.res.name.toLowerCase()} gauge ${F.res.max}.`, '', '| Move | Input | Startup | Active | Recovery | Damage | Height | Notes |', '| --- | --- | ---: | ---: | ---: | ---: | --- | --- |')
  for (const [k, m] of Object.entries(F.moves)) {
    if (k === 'super_start') continue
    const h = m.hits, a = h[0]?.at[0] ?? m.grab?.at[0] ?? m.spawn?.[0].at, z = h.length ? h[h.length - 1].at[1] : m.grab?.at[1], T = clips[m.clip], P = k === 'super' ? FIGHTERS[id].moves.super_start : m, notes = []
    if (h.some(q => q.lift > 5)) notes.push('launches'); if (h.some(q => q.kd)) notes.push('knocks down'); if (m.armor) notes.push(`armour ${m.armor.join('–')}`); if (m.invuln) notes.push(`immune ${m.invuln[0]}–${m.invuln[1]}`); if (m.absorb) notes.push(`absorbs ${m.absorb.join('–')}`); if (m.trap) notes.push(`catches strikes ${m.trap.join('–')}`); if (m.shield) notes.push(`shield ${m.shield.join('–')}`); if (m.spawn) notes.push(m.spawn[0].kind); if (m.cost?.res) notes.push(`${m.cost.res} ${F.res.name.toLowerCase()}`); if (P.cost?.meter) notes.push('full meter'); if (m.grab) notes.push(m.grab.escape === false ? 'cannot be escaped' : 'escape with L + G'); if (m.ghost) notes.push('passes through')
    const dmg = m.paired ? P.hits[0].dmg + m.paired.hits.reduce((s, q) => s + q[1], 0) : m.grab ? m.grab.hits.reduce((s, q) => s + q[1], 0) : h.reduce((s, q) => s + q.dmg, 0), s = k === 'super' ? P.hits[0].at[0] : a
    L.push(`| ${m.name || k.replace(/_/g, ' ')} | ${cmd[k] || (k === 'super' ? 'H + S' : k === 'counter_hit' ? 'follow-up of the counter' : '')} | ${s ?? ''} | ${z !== undefined && a !== undefined && k !== 'super' ? z - a + 1 : ''} | ${z !== undefined && k !== 'super' ? T - z : ''} | ${dmg || ''} | ${h.length ? [...new Set(h.map(q => q.level))].join(', ') : m.grab ? 'throw' : ''} | ${notes.join(', ')} |`)
  }
  L.push('', '**Combos** (each is checked by the test suite on all three opponents)', '', ...F.combos.map(c => `- **${c.name}**: \`${c.inputs}\`${c.meter ? ' with full meter' : ''}`), '')
}
writeFileSync(root + 'docs/MOVES.md', L.join('\n')); console.log('docs/MOVES.md', L.length, 'lines')
