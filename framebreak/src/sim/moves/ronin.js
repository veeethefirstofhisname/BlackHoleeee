import { hit, move, chain } from './common.js'
const B = ['tip', 'mid', 'guard'], c = { fx: 'ink', r: .09 }
const SP = ['special', 'dash_slash', 'counter', 'super_start']
export default {
  id: 'ronin', name: 'The Ronin', style: 'Ink and patience', weight: 1.0, tough: .97, radius: .26, res: { name: 'Ink', max: 90, start: 90, regen: .16 },
  moves: {
    light_1: move('light_1', [hit([6, 10], B, 36, { ...c, stun: 19, block: 12, push: 1.5, level: 'high' })], { warp: { from: 1, to: 6, max: .18 }, cancel: chain(9, 21, ['light_2', 'low', ...SP]) }),
    light_2: move('light_2', [hit([7, 12], B, 40, { ...c, r: .12, stun: 28, block: 14, push: 1.4, level: 'mid' })], { warp: { from: 1, to: 7, max: .18 }, cancel: chain(10, 24, ['light_3', 'heavy', 'sweep', ...SP]) }),
    light_3: move('light_3', [hit([14, 19], B, 66, { ...c, r: .12, stun: 24, block: 17, push: 2.2, level: 'mid', stop: 4 })], { warp: { from: 6, to: 14, max: .3 }, spawn: [{ at: 18, kind: 'stroke' }], cost: { res: 12 }, name: 'Brush blade', cancel: chain(24, 36, ['super_start'], 'hit') }),
    low: move('low', [hit([9, 12], B, 38, { ...c, stun: 27, block: 13, push: 1.3, level: 'low' })], { crouch: true, cancel: chain(11, 22, ['launcher', ...SP]) }),
    heavy: move('heavy', [hit([17, 22], B, 112, { ...c, r: .12, stun: 30, block: 19, push: 3.6, level: 'over', stop: 6, guard: 36, stagger: true })], { track: 13, warp: { from: 9, to: 17, max: .35, min: -.25 }, cancel: chain(21, 36, SP, 'hit') }),
    launcher: move('launcher', [hit([15, 20], B, 78, { ...c, r: .12, stun: 44, block: 17, push: .9, lift: 8.0, level: 'mid', stop: 5 })], { track: 10, warp: { from: 4, to: 15, max: .3, min: -.15 }, cancel: chain(19, 36, ['jump', 'super_start'], 'hit') }),
    sweep: move('sweep', [hit([13, 20], B, 70, { ...c, r: .11, stun: 30, block: 18, push: 1.6, lift: 2.6, level: 'low', stop: 4, kd: true })], { track: 9 }),
    air_light: move('air_light', [hit([6, 11], B, 40, { ...c, stun: 20, block: 14, push: 1.4, lift: 3.6, level: 'over' })], { air: true, cancel: chain(9, 18, ['air_heavy'], 'hit') }),
    air_heavy: move('air_heavy', [hit([10, 14], B, 48, { ...c, r: .12, stun: 24, block: 14, push: 1.0, lift: 4.2, level: 'over', stop: 3 }), hit([20, 25], B, 60, { ...c, r: .12, stun: 34, block: 18, push: 2.6, lift: -4, level: 'over', stop: 5, kd: true })], { air: true, float: [4, 24, .45], land: 12 }),
    special: move('special', [hit([18, 21], B, 40, { ...c, r: .12, stun: 20, block: 14, push: 2.0, level: 'mid' })], { track: 16, spawn: [{ at: 20, kind: 'crescent' }], cost: { res: 30 }, name: 'Ink crescent' }),
    dash_slash: move('dash_slash', [hit([18, 24], [...B, 'chest'], 88, { ...c, r: .24, stun: 34, block: 18, push: 1.4, lift: 3.0, level: 'mid', stop: 6, kd: true })], { track: 14, ghost: [15, 26], invuln: [14, 21, 'all'], cost: { res: 34 }, warp: { from: 15, to: 25, max: .5, min: -.4, behind: .75 }, name: 'Frame-skip' }),
    counter: move('counter', [], { shield: [14, 50], follow: { L: 'counter_hit', H: 'counter_hit', S: 'counter_hit' }, cost: { res: 24 }, track: 44, gain: 0, name: 'Drawn shield' }),
    counter_hit: move('counter_hit', [hit([10, 15], B, 74, { ...c, r: .16, stun: 30, block: 18, push: 5.2, level: 'mid', stop: 5, kd: true, reach: 1.1 })], { track: 8, warp: { from: 4, to: 10, max: .5 }, name: 'Stretch attack' }),
    throw: move('throw', [], { grab: { at: [6, 9], range: 1.12, dmg: 116, release: 41, push: 3.6, lift: 3.4, path: [[0, .84, 0, 0], [14, .72, 0, 0], [28, .55, .10, .45], [36, -.10, .35, .75], [41, -.70, .30, .30]], hits: [[14, 36], [41, 80]] } }),
    super_start: move('super_start', [hit([30, 35], [...B, 'chest'], 40, { ...c, r: .22, stun: 60, block: 24, push: 2.4, level: 'mid', stop: 8, super: 'super' })], { track: 28, warp: { from: 26, to: 31, max: .8 }, invuln: [0, 31, 'all'], cost: { meter: 100 }, gain: 0 }),
    super: move('super', [], { gain: 0, name: 'Dragon Stroke', paired: { dist: 1.35, end: 'knockdown', push: 3.0, lift: 4.5, hits: [[14, 45], [39, 45], [66, 55], [106, 145]], victim: [[0, 'stagger', 4], [14, 'hit_high', 2], [39, 'hit_mid', 2], [66, 'stagger', 3], [106, 'hit_mid', 2]] } })
  },
  commands: [
    { move: 'super_start', all: ['H', 'S'] }, { move: 'throw', all: ['L', 'G'] }, { move: 'counter', hold: 'G', press: 'S' },
    { move: 'air_heavy', air: true, press: 'H' }, { move: 'air_light', air: true, press: 'L' },
    { move: 'sweep', dir: 'down', press: 'H' }, { move: 'launcher', dir: 'fwd', press: 'H' }, { move: 'heavy', press: 'H' },
    { move: 'low', dir: 'down', press: 'L' }, { move: 'dash_slash', dir: 'fwd', press: 'S' }, { move: 'special', press: 'S' }, { move: 'light_1', press: 'L' }
  ],
  chains: { light_1: { L: 'light_2' }, light_2: { S: 'light_3', H: 'heavy', 'down+H': 'sweep' }, low: { H: 'launcher' } },
  combos: [
    { name: 'Three strokes', seq: ['L', 'L', 'S'] },
    { name: 'Signature', seq: ['L', 'L', 'H', 'f+S'] },
    { name: 'Falling leaves', seq: ['f+H', 'J', 'L', 'H'] },
    { name: 'Dragon Stroke', seq: ['L', 'L', 'H', 'H+S'], meter: 100 }
  ],
  guide: [['L L S', 'Two quick cuts, then a brush stroke that hangs in the air'], ['H', 'Big overhead cut. Stand up to block it'], ['f+H', 'Rising cut: throws them into the air'], ['d+H', 'Kneeling cut at the legs, knocks them flat. Duck to block it'], ['d+L', 'Quick cut at the shin. Duck to block it'], ['S', 'Throws a crescent of ink'], ['f+S', 'Vanishes, and cuts straight through them'], ['G+S', 'Draws a shield of ink. Then press any attack to stab out of it'], ['J L/H', 'Cut or cross-cut from the air'], ['L+G', 'Hits them with the hilt and throws them'], ['H+S', 'Dragon Stroke']]
}
