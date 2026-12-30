// Move records are plain data. Frames are 60 Hz and index the clip of the same name one to one.
//
// hit: { at:[from,to] active frames, pts: strike points (from the baked tracks), r: radius,
//        dmg, stun, block (blockstun), push (m/s), lift (m/s up, launches), level: high|mid|low|over|throw,
//        stop: hit-stop frames, kd: knocks down, chip, guard: guard damage, fx: material effect, name }
// move: { clip, hits, cancel:{from,to,on,into}, warp:{from,to,max,min}, track: last frame that still turns,
//         cost:{meter|res}, gain, armor:[a,b], invuln:[a,b,'strike'|'all'], air, crouch, spawn:[...], next }

export const hit = (at, pts, dmg, o = {}) => ({
  at, pts, dmg, r: .15, stun: 17, block: 12, push: 2.2, lift: 0, level: 'mid', stop: dmg >= 80 ? 5 : 2, kd: false, chip: 0, guard: dmg * .5, fx: 'body', heavy: dmg >= 80, ...o
})
export const move = (clip, hits, o = {}) => ({ clip, hits, gain: 6, track: 5, cancel: null, warp: null, ...o })

export const SCALE = [1, 1, .88, .76, .66, .57, .49, .42, .36, .31, .27]
export const scale = n => SCALE[Math.min(n, SCALE.length - 1)]

export const RULES = {
  space: .20,                                        // standing room between two grounded bodies, on top of their radii
  hp: 1000, meter: 100, guard: 100, juggle: 6, gravity: 25, jump: 8.4, airDrift: 1.9,
  ring: 5.6, lip: .28, drop: -1.15, parry: 6, throwEscape: 12, walls: [[.70, 2.44]], rounds: 2, time: 60 * 60
}

/** Chains shared by everyone; `into` lists what a successful hit may cancel into. */
export const chain = (from, to, into, on = 'contact') => ({ from, to, into, on })
