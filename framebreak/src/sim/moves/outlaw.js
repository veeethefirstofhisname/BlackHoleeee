import { hit, move, chain } from './common.js'
const L = ['fist_l', 'hand_l'], R = ['fist_r', 'hand_r'], B = [...L, ...R], c = { fx: 'clay' }
const SP = ['special', 'counter', 'super_start']
export default {
  id: 'outlaw', name: 'The Outlaw', style: 'Pneumatic heavyweight', weight: 1.24, tough: .87, radius: .30, res: { name: 'Spring', max: 100, start: 0, regen: 0 },
  walk: 1,
  moves: {
    light_1: move('light_1', [hit([6, 8], L, 34, { ...c, r: .17, stun: 17, block: 12, push: 1.6, level: 'high', stop: 2 })], { warp: { from: 1, to: 6, max: .22 }, cancel: chain(8, 19, ['light_2', 'low', ...SP]) }),
    light_2: move('light_2', [hit([8, 11], R, 46, { ...c, r: .18, stun: 26, block: 14, push: 1.9, level: 'high', stop: 3 })], { warp: { from: 1, to: 8, max: .3 }, cancel: chain(10, 24, ['light_3', 'sweep', 'heavy', ...SP]) }),
    light_3: move('light_3', [hit([14, 18], L, 74, { ...c, r: .19, stun: 40, block: 16, push: 1.1, lift: 7.4, level: 'mid', stop: 4, name: 'Elastic uppercut' })], { warp: { from: 3, to: 14, max: .4 }, cancel: chain(17, 32, ['jump', 'super_start'], 'hit') }),
    low: move('low', [hit([8, 10], R, 40, { ...c, r: .17, stun: 28, block: 13, push: 1.5, level: 'low', stop: 3 })], { crouch: true, warp: { from: 1, to: 8, max: .3 }, cancel: chain(10, 20, ['launcher', ...SP]) }),
    heavy: move('heavy', [hit([15, 19], R, 108, { ...c, r: .21, stun: 30, block: 20, push: 5.4, level: 'mid', stop: 6, guard: 40, stagger: true })], { track: 12, warp: { from: 9, to: 15, max: .5, min: -.15 }, cancel: chain(18, 34, SP, 'hit') }),
    launcher: move('launcher', [hit([17, 21], L, 82, { ...c, r: .20, stun: 44, block: 17, push: 1.0, lift: 8.2, level: 'mid', stop: 5 })], { track: 10, warp: { from: 4, to: 17, max: .4 }, cancel: chain(20, 36, ['jump', 'super_start'], 'hit') }),
    sweep: move('sweep', [hit([14, 22], ['chest', 'pelvis'], 28, { ...c, r: .30, stun: 16, block: 12, push: 1.2, level: 'mid', stop: 2 }), hit([29, 33], B, 88, { ...c, r: .26, stun: 34, block: 22, push: 2.6, lift: 3.2, level: 'over', stop: 6, kd: true, guard: 34, shock: .72 })], { track: 6, invuln: [9, 18, 'proj'], through: false }),
    air_light: move('air_light', [hit([6, 10], R, 44, { ...c, r: .19, stun: 20, block: 14, push: 1.6, lift: 3.4, level: 'over', stop: 3 })], { air: true, cancel: chain(9, 18, ['air_heavy'], 'hit') }),
    air_heavy: move('air_heavy', [hit([13, 36], [...B, 'chest'], 92, { ...c, r: .28, stun: 34, block: 20, push: 2.4, lift: -5, level: 'over', stop: 6, kd: true, slam: true })], { air: true, dive: { at: 12, vy: -9.5, vf: 3.0 }, land: 20 }),
    special: move('special', [hit([20, 26], R, 104, { ...c, r: .22, stun: 34, block: 22, push: 6.2, level: 'mid', stop: 6, guard: 45, stagger: true, spring: 1.0, name: 'Spring punch' })], { track: 15, warp: { from: 13, to: 20, max: .8 }, armor: [8, 19], gain: 8 }),
    counter: move('counter', [], { absorb: [4, 32], next: 'counter_hit', track: 40, gain: 0 }),
    counter_hit: move('counter_hit', [hit([9, 14], B, 84, { ...c, r: .24, stun: 36, block: 24, push: 7.0, level: 'mid', stop: 7, guard: 50, kd: true, spring: 1.6, name: 'Absorption counter' })], { track: 8, warp: { from: 3, to: 9, max: .7 }, armor: [0, 9] }),
    throw: move('throw', [], { grab: { at: [6, 9], range: 1.18, dmg: 120, release: 40, push: 4.2, lift: 3.6, path: [[0, .86, 0, 0], [14, .74, 0, 0], [18, .80, 0, 0], [28, .60, .25, .25], [34, .1, .95, .55], [40, -.62, .55, .62]], hits: [[18, 40], [40, 80]] } }),
    super_start: move('super_start', [hit([31, 36], R, 40, { ...c, r: .24, stun: 60, block: 26, push: 3.0, level: 'mid', stop: 8, super: 'super' })], { track: 29, warp: { from: 26, to: 31, max: .9 }, invuln: [0, 31, 'all'], cost: { meter: 100 }, gain: 0 }),
    super: move('super', [], { gain: 0, name: 'Clay Avalanche', paired: { dist: .92, end: 'launch', push: 5.5, lift: 8.5, hits: [[6, 14], [12, 14], [18, 14], [24, 14], [30, 14], [36, 14], [42, 14], [48, 14], [66, 60], [93, 120]], victim: [[0, 'hit_high', 2], [6, 'hit_high', 2], [12, 'hit_mid', 2], [18, 'hit_high', 2], [24, 'hit_mid', 2], [30, 'hit_high', 2], [36, 'hit_mid', 2], [42, 'hit_high', 2], [48, 'stagger', 2], [66, 'hit_mid', 2], [93, 'launched', 2]] } })
  },
  commands: [
    { move: 'super_start', all: ['H', 'S'] }, { move: 'throw', all: ['L', 'G'] }, { move: 'counter', hold: 'G', press: 'S' },
    { move: 'air_heavy', air: true, press: 'H' }, { move: 'air_light', air: true, press: 'L' },
    { move: 'sweep', dir: 'down', press: 'H' }, { move: 'launcher', dir: 'fwd', press: 'H' }, { move: 'heavy', press: 'H' },
    { move: 'low', dir: 'down', press: 'L' }, { move: 'special', press: 'S' }, { move: 'light_1', press: 'L' }
  ],
  chains: { light_1: { L: 'light_2' }, light_2: { H: 'light_3', 'down+H': 'sweep', 'L': 'heavy' }, low: { H: 'launcher' } },
  combos: [
    { name: 'Bell ringer', seq: ['L', 'L', 'H'] },
    { name: 'Floor to rafters', seq: ['f+H', 'J', 'L', 'H'] },
    { name: 'Overtime', seq: ['d+L', 'H', 'J', 'L', 'H'] },
    { name: 'Clay Avalanche', seq: ['L', 'L', 'H+S'], meter: 100 }
  ],
  guide: [['L L H', 'Two quick hits, then an uppercut that lifts them off the floor'], ['H', 'Big straight punch'], ['f+H', 'Uppercut: throws them into the air'], ['d+H', 'Rolls in and slams down, knocks them flat. Stand up to block it'], ['d+L', 'Low punch to the body. Duck to block it'], ['S', 'Spring punch. Small hits do not stop it'], ['G+S', 'Catches a hit, stores it and fires it back'], ['J L/H', 'Hook or body press from the air'], ['L+G', 'Grabs them and slams them down'], ['H+S', 'Clay Avalanche']]
}
