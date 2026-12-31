import { hit, move, chain } from './common.js'
const L = ['palm_l', 'hand_l'], R = ['palm_r', 'hand_r'], B = [...L, ...R], c = { fx: 'water', r: .17 }
const SP = ['special', 'phase', 'counter', 'super_start']
export default {
  id: 'tempest', name: 'The Tempest', style: 'Water follows the hand', weight: .92, tough: 1.0, radius: .24, res: { name: 'Water', max: 100, start: 100, regen: .16 },
  moves: {
    light_1: move('light_1', [hit([6, 9], L, 32, { ...c, stun: 20, block: 12, push: 1.5, level: 'high', reach: .16 })], { warp: { from: 1, to: 6, max: .2 }, cancel: chain(8, 19, ['light_2', 'low', ...SP]) }),
    light_2: move('light_2', [hit([8, 13], R, 38, { ...c, stun: 33, block: 14, push: 1.5, level: 'mid', reach: .34 })], { warp: { from: 1, to: 8, max: .2 }, cancel: chain(11, 25, ['light_3', 'heavy', 'sweep', ...SP]) }),
    light_3: move('light_3', [hit([20, 27], R, 70, { ...c, r: .20, stun: 26, block: 17, push: 3.2, level: 'over', stop: 4, reach: .85 })], { track: 16, warp: { from: 8, to: 20, max: .3 }, cost: { res: 14 }, name: 'Water whip', cancel: chain(26, 38, ['super_start'], 'hit') }),
    low: move('low', [hit([8, 12], ['foot_l', 'knee_l'], 36, { ...c, r: .15, stun: 28, block: 13, push: 1.0, level: 'low' })], { crouch: true, warp: { from: 1, to: 8, max: .3 }, cancel: chain(11, 21, ['launcher', ...SP]) }),
    heavy: move('heavy', [hit([16, 22], B, 88, { ...c, r: .22, stun: 28, block: 20, push: 5.6, level: 'mid', stop: 5, guard: 34, reach: .35, stagger: true })], { track: 13, warp: { from: 9, to: 16, max: .4, min: -.2 }, cancel: chain(21, 36, SP, 'hit') }),
    launcher: move('launcher', [hit([15, 20], ['foot_r', 'knee_r'], 76, { ...c, r: .20, stun: 44, block: 17, push: .9, lift: 8.4, level: 'mid', stop: 5, name: 'Geyser kick' })], { track: 10, warp: { from: 4, to: 15, max: .35 }, cancel: chain(19, 34, ['jump', 'super_start'], 'hit') }),
    sweep: move('sweep', [hit([14, 21], ['foot_r', 'knee_r'], 64, { ...c, r: .19, stun: 30, block: 18, push: 1.4, lift: 2.6, level: 'low', stop: 4, kd: true })], { track: 8, name: 'Whirlpool' }),
    vortex: move('vortex', [], { grab: { at: [8, 13], range: 1.40, dmg: 108, release: 40, push: 6.8, lift: 4.6, escape: false, path: [[0, 1.0, 0, 0], [18, .78, .10, .30], [30, .70, .35, 0], [40, .95, .35, 0]], spin: [18, 40, 2], hits: [[30, 34], [40, 74]] }, cost: { res: 25 }, name: 'Vortex throw' }),
    air_light: move('air_light', [hit([6, 11], R, 36, { ...c, stun: 20, block: 14, push: 1.3, lift: 3.6, level: 'over', reach: .3 })], { air: true, cancel: chain(9, 17, ['air_heavy', 'air_special'], 'hit') }),
    air_heavy: move('air_heavy', [hit([10, 26], ['foot_l', 'knee_l'], 80, { ...c, r: .19, stun: 30, block: 18, push: 2.0, lift: -5, level: 'over', stop: 5, kd: true, slam: true })], { air: true, float: [3, 11, .4], land: 12 }),
    air_special: move('air_special', [hit([16, 48], ['chest', 'pelvis', 'foot_l'], 86, { ...c, r: .30, stun: 32, block: 19, push: 2.4, lift: 2.5, level: 'over', stop: 5, kd: true, name: 'Droplet dive' })], { air: true, float: [1, 14, .15], dive: { at: 15, vy: -10.5, vf: 4.4 }, land: 22, landHit: { r: 1.15, dmg: 34, push: 2.5, lift: 2.2 }, cost: { res: 22 } }),
    special: move('special', [], { track: 17, spawn: [{ at: 19, kind: 'lance' }], cost: { res: 26 }, name: 'Water lance' }),
    phase: move('phase', [], { invuln: [5, 26, 'all'], ghost: [5, 27], track: 4, cost: { res: 20 }, vuln: [27, 46], name: 'Water phase' }),
    counter: move('counter', [], { trap: [10, 38], next: 'counter_hit', track: 44, gain: 0, reflect: true }),
    counter_hit: move('counter_hit', [hit([13, 18], B, 82, { ...c, r: .24, stun: 34, block: 19, push: 6.0, level: 'mid', stop: 6, kd: true, reach: .4 })], { track: 11, warp: { from: 6, to: 13, max: .6 }, invuln: [0, 13, 'all'], name: 'Still water' }),
    throw: move('throw', [], { grab: { at: [6, 9], range: 1.10, dmg: 112, release: 38, push: 3.6, lift: 2.6, path: [[0, .82, 0, 0], [18, .62, .05, .30], [30, .05, .55, .60], [38, -.55, .20, .40]], hits: [[38, 112]] } }),
    super_start: move('super_start', [hit([32, 37], B, 40, { ...c, r: .26, stun: 60, block: 24, push: 2.4, level: 'mid', stop: 8, super: 'super', reach: .5 })], { track: 30, warp: { from: 27, to: 33, max: .8 }, invuln: [0, 33, 'all'], cost: { meter: 100 }, gain: 0 }),
    super: move('super', [], { gain: 0, name: 'Undertow', paired: { dist: 1.9, end: 'launch', push: 4.0, lift: 6.0, rise: [14, 40, 1.35, 94], hits: [[28, 40], [44, 30], [58, 30], [72, 30], [94, 165]], victim: [[0, 'stagger', 4], [14, 'launched', 6], [94, 'launched', 10]] } })
  },
  commands: [
    { move: 'super_start', all: ['H', 'S'] }, { move: 'throw', all: ['L', 'G'] }, { move: 'counter', hold: 'G', press: 'S' },
    { move: 'air_special', air: true, press: 'S' }, { move: 'air_heavy', air: true, press: 'H' }, { move: 'air_light', air: true, press: 'L' },
    { move: 'sweep', dir: 'down', press: 'H' }, { move: 'vortex', dir: 'fwd', press: 'H' }, { move: 'launcher', dir: 'back', press: 'H' }, { move: 'heavy', press: 'H' },
    { move: 'low', dir: 'down', press: 'L' }, { move: 'phase', dir: 'down', press: 'S' }, { move: 'special', press: 'S' }, { move: 'light_1', press: 'L' }
  ],
  chains: { light_1: { L: 'light_2' }, light_2: { S: 'light_3', H: 'heavy', 'down+H': 'sweep' }, low: { H: 'launcher' } },
  combos: [
    { name: 'High tide', seq: ['L', 'L', 'S'] },
    { name: 'Cloudburst', seq: ['b+H', 'J', 'L', 'H'] },
    { name: 'Long way down', seq: ['d+L', 'H', 'J', 'L', 'S'] },
    { name: 'Undertow', seq: ['L', 'L', 'H', 'H+S'], meter: 100 }
  ],
  guide: [['L L S', 'Two quick hits, then a water whip'], ['H', 'Big wave, pushes them far back'], ['b+H', 'Rising kick: throws them into the air'], ['f+H', 'Spins them round and throws them. Slow, but blocking does not stop it'], ['d+H', 'Whirlpool at the legs, knocks them flat. Duck to block it'], ['d+L', 'Hooks the ankle. Duck to block it'], ['S', 'Shoots a lance of water'], ['d+S', 'Turns to water and slips past. Easy to hit as she returns'], ['G+S', 'Turns a hit back on them'], ['J L/H/S', 'Ribbon, axe kick or dive from the air'], ['L+G', 'Throws them over the hip'], ['H+S', 'Undertow']]
}
