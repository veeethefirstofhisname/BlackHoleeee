// Drives a combo through real button presses: the next button goes down as soon as the current move connects.
import { duel, bits } from './util.js'
export function runCombo(a, foe, combo, { gap = 1.25, block = 0, ticks = 330 } = {}) {
  const w = duel(a, foe, gap)
  if (combo.meter) w.meter[0] = 100
  const A = w.fighters[0], D = w.fighters[1], hp = D.hp, log = []
  let i = 0, hold = 0, cur = 0, since = 99, max = 0, low = hp, gapInCombo = false
  for (let t = 0; t < ticks; t++) {
    let b = 0
    since++
    const tok = combo.seq[i]
    if (tok && !hold && since > 4) {
      const chained = combo.seq[i - 1] !== 'J' && A.state === 'attack' && A.move?.cancel && A.hitWhat && A.f >= A.move.cancel.from - 3
      const air = tok !== 'J' && A.state === 'air' && A.vy < 5.6
      if (i === 0 || chained || air) { hold = 3; cur = bits(tok); i++; since = 0 }
    }
    if (hold) { b = cur; hold-- }
    for (const e of w.step(b, block)) if ((e.t === 'hit' || e.t === 'launch' || e.t === 'superhit') && e.a === 0) {
      if (max && e.combo <= max && e.combo === 1) gapInCombo = true
      log.push(e.move || (e.t === 'superhit' ? 'super' : e.throw ? 'throw' : '?')); max = Math.max(max, e.combo)
    }
    low = Math.min(low, D.hp)
  }
  return { hits: max, damage: hp - low, log, pressed: i, dropped: gapInCombo }
}
