// What every button is called, in plain words. The buttons on a phone, the prompts, How to Fight, training and the documents all read them from here.
export const WORD = { L: 'Punch', H: 'Smash', S: 'Special', G: 'Block', J: 'Jump', D: 'Dodge', d: 'Duck', f: 'Forward', b: 'Back', 'L+G': 'Grab', 'H+S': 'Super' }
const BLADE = new Set(['ronin', 'hunter'])
/** Whoever carries a blade slashes, everybody else punches. */
export const word = (k, id) => k === 'L' && BLADE.has(id) ? 'Slash' : WORD[k] || k
/** One step of a move as buttons: 'f+H' is [[f, H]], 'L+G' is [[L+G]], 'L/H' is [[L], [H]]. */
export const step = s => s.split('/').map(o => o.length > 1 && WORD[o] ? [o] : o.split('+'))
const list = s => Array.isArray(s) ? s : s.split(' ')
/** 'L L f+H' for the Ronin: "Slash, Slash, Forward + Smash". */
export const spell = (s, id) => list(s).map(q => step(q).map(o => o.map(k => word(k, id)).join(' + ')).join(' or ')).join(', ')
/** The same as key caps. key(k) may add what the device in hand calls that button. */
export const caps = (s, id, key = () => '') => list(s).map(q => step(q).map(o => o.map(k => `<kbd>${word(k, id)}${key(k) ? `<i>${key(k)}</i>` : ''}</kbd>`).join('<b>+</b>')).join('<b>or</b>')).join('<b>›</b>')
/** What a move is called: its own name if it has one, otherwise the button that makes it. */
export const moveName = (id, m, who) => {
  if (m?.name) return m.name; const hit = word('L', who), low = hit.toLowerCase()
  return { light_1: hit, light_2: `${hit} 2`, light_3: `${hit} 3`, low: `Low ${low}`, heavy: 'Smash', launcher: 'Launcher', sweep: 'Sweep', air_light: `Jumping ${low}`, air_heavy: 'Jumping smash', counter: 'Counter', counter_hit: 'Counter hit', throw: 'Grab', super_start: 'Super', super: 'Super' }[id] || id.replace(/_/g, ' ').replace(/^./, q => q.toUpperCase())
}
/** What each button is for. */
export const BUTTONS = [
  ['L', 'Quick and safe. Start with this.'], ['H', 'Slow, but it hurts.'], ['S', 'Your fighter\'s own trick. It uses up the thin bar.'],
  ['G', 'Hold it to block. Tap it just before a hit lands and they stumble.'], ['J', 'Jump, then hit on the way down.'], ['d', 'Hold it to get low. Low hits slip under a standing block.'],
  ['D', 'Slip out of the way. Push a direction with it.'], ['L+G', 'Grab and throw. Blocking does not stop it. Grabbed yourself? Press it quickly.'], ['H+S', 'Your biggest attack, once the bar says SUPER.']
]
