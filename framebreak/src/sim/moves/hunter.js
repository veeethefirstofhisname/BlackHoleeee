import { hit, move, chain } from './common.js'
const L = ['tip_l', 'mid_l', 'hand_l'], R = ['tip_r', 'mid_r', 'hand_r'], B = [...L, ...R], c = { fx: 'spark', r: .10 }
const SP = ['special', 'detach', 'counter', 'super_start']
export default {
  id: 'hunter', name: 'The Hunter', style: 'Modular assassin', weight: .98, tough: 1.06, radius: .25, res: { name: 'Armour', max: 100, start: 100, regen: 0 },
  moves: {
    light_1: move('light_1', [hit([5, 7], R, 32, { ...c, stun: 25, block: 11, push: 1.4, level: 'high' })], { warp: { from: 1, to: 5, max: .2 }, cancel: chain(7, 17, ['light_2', 'launcher', 'low', ...SP]) }),
    light_2: move('light_2', [hit([7, 11], L, 38, { ...c, stun: 25, block: 14, push: 1.5, level: 'high' })], { warp: { from: 1, to: 7, max: .22 }, cancel: chain(10, 21, ['light_3', 'launcher', 'sweep', ...SP]) }),
    light_3: move('light_3', [hit([11, 15], B, 68, { ...c, r: .12, stun: 28, block: 17, push: 3.0, level: 'mid', stop: 4, kd: true })], { warp: { from: 4, to: 11, max: .35 }, cancel: chain(14, 28, ['super_start', 'special'], 'hit') }),
    low: move('low', [hit([7, 9], R, 34, { ...c, stun: 26, block: 12, push: 1.2, level: 'low' })], { crouch: true, cancel: chain(9, 18, ['launcher', ...SP]) }),
    heavy: move('heavy', [hit([16, 21], B, 98, { ...c, r: .13, stun: 30, block: 19, push: 4.0, level: 'mid', stop: 5, guard: 36, stagger: true })], { track: 13, warp: { from: 11, to: 17, max: .5, min: -.2 }, cancel: chain(20, 34, SP, 'hit') }),
    launcher: move('launcher', [hit([14, 19], [...B, 'knee_l'], 76, { ...c, r: .14, stun: 44, block: 17, push: 1.0, lift: 8.3, level: 'mid', stop: 5, name: 'Hydraulic launch' })], { track: 9, warp: { from: 3, to: 14, max: .35 }, invuln: [6, 14, 'high'], cancel: chain(18, 34, ['jump', 'special', 'super_start'], 'hit') }),
    sweep: move('sweep', [hit([14, 20], ['foot_l', 'knee_l'], 44, { ...c, r: .15, stun: 24, block: 15, push: .8, lift: 1.8, level: 'low', stop: 3 }), hit([25, 31], R, 48, { ...c, r: .13, stun: 28, block: 16, push: 2.0, lift: 2.2, level: 'low', stop: 4, kd: true })], { track: 6, invuln: [8, 26, 'high'] }),
    air_light: move('air_light', [hit([5, 9], R, 38, { ...c, r: .13, stun: 19, block: 13, push: 1.3, lift: 1.8, level: 'over' })], { air: true, cancel: chain(8, 16, ['air_heavy'], 'hit') }),
    air_heavy: move('air_heavy', [hit([11, 38], ['foot_r', 'knee_r', 'pelvis', 'chest'], 84, { ...c, r: .24, stun: 32, block: 19, push: 2.8, lift: -5, level: 'over', stop: 5, kd: true, slam: true, name: 'Piston dive' })], { air: true, dive: { at: 11, vy: -11.5, vf: 5.6 }, land: 14 }),
    special: move('special', [], { track: 13, spawn: [{ at: 14, kind: 'fist' }], arm: [14, 46], name: 'Rocket fist' }),
    detach: move('detach', [hit([13, 17], ['chest', 'hand_l', 'hand_r', 'pelvis'], 58, { ...c, r: .62, stun: 26, block: 17, push: 5.0, level: 'mid', stop: 4, kd: true })], { track: 10, spawn: [{ at: 14, kind: 'plates' }], cost: { res: 25 }, armor: [2, 13], name: 'Armour detach' }),
    counter: move('counter', [], { trap: [3, 32], next: 'counter_hit', track: 40, gain: 0 }),
    counter_hit: move('counter_hit', [hit([7, 13], [...R, 'chest'], 86, { ...c, r: .24, stun: 34, block: 18, push: 1.2, lift: 2.8, level: 'mid', stop: 6, kd: true })], { track: 5, ghost: [4, 16], invuln: [0, 14, 'all'], warp: { from: 4, to: 13, max: .4, min: -.6, behind: .8 }, name: 'Flash counter' }),
    throw: move('throw', [], { grab: { at: [6, 9], range: 1.12, dmg: 114, release: 37, push: 3.0, lift: 2.4, path: [[0, .82, 0, 0], [14, .74, 0, 0], [22, .20, .05, 0], [31, -.20, .30, 0], [37, .72, .05, 0]], hits: [[22, 30], [37, 84]] } }),
    super_start: move('super_start', [hit([30, 35], [...R, 'chest'], 40, { ...c, r: .24, stun: 60, block: 24, push: 2.4, level: 'mid', stop: 8, super: 'super' })], { track: 28, warp: { from: 26, to: 31, max: 1.0 }, invuln: [0, 31, 'all'], cost: { meter: 100 }, gain: 0 }),
    super: move('super', [], { gain: 0, name: 'Overdrive', paired: { dist: 1.05, end: 'launch', push: 6.0, lift: 7.2, hits: [[12, 50], [35, 55], [67, 55], [88, 135]], victim: [[0, 'stagger', 4], [12, 'hit_high', 2], [35, 'hit_high', 2], [67, 'hit_mid', 2], [88, 'launched', 2]] } })
  },
  commands: [
    { move: 'super_start', all: ['H', 'S'] }, { move: 'throw', all: ['L', 'G'] }, { move: 'counter', hold: 'G', press: 'S' },
    { move: 'air_heavy', air: true, press: 'H' }, { move: 'air_light', air: true, press: 'L' },
    { move: 'sweep', dir: 'down', press: 'H' }, { move: 'launcher', dir: 'fwd', press: 'H' }, { move: 'heavy', press: 'H' },
    { move: 'low', dir: 'down', press: 'L' }, { move: 'detach', dir: 'back', press: 'S' }, { move: 'special', press: 'S' }, { move: 'light_1', press: 'L' }
  ],
  chains: { light_1: { L: 'light_2', H: 'launcher' }, light_2: { L: 'light_3', H: 'launcher', 'down+H': 'sweep' }, low: { H: 'launcher' }, launcher: { S: 'special' } },
  combos: [
    { name: 'Launch code', seq: ['L', 'H', 'S'] },
    { name: 'Shear', seq: ['L', 'L', 'L'] },
    { name: 'Press fit', seq: ['L', 'H', 'J', 'L', 'H'] },
    { name: 'Overdrive', seq: ['L', 'L', 'H+S'], meter: 100 }
  ],
  guide: [['L H S', 'Slash, throw them into the air, then fire the rocket fist'], ['L L L', 'Three slashes, the last with both blades'], ['H', 'Lunges in with both blades'], ['f+H', 'Rising blades: throws them into the air'], ['d+H', 'Spinning cut at the legs, knocks them flat. Duck to block it'], ['d+L', 'Low stab. Duck to block it'], ['S', 'Fires her fist. The arm is gone until it comes back'], ['b+S', 'Blows her armour off in a burst, then calls it back'], ['G+S', 'Catches a hit and cuts straight through them'], ['J L/H', 'Slash or dive from the air'], ['L+G', 'Vaults over them and throws them'], ['H+S', 'Overdrive']]
}
