export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x
export const lerp = (a, b, t) => a + (b - a) * t
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t) }
export const damp = (a, b, rate, dt) => b + (a - b) * Math.exp(-rate * dt)
export const ease = {
  in: t => t * t, out: t => 1 - (1 - t) * (1 - t), inOut: t => t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2,
  outCubic: t => 1 - (1 - t) ** 3, inCubic: t => t ** 3, inOutCubic: t => t < .5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2,
  outBack: t => 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2, outExpo: t => t >= 1 ? 1 : 1 - 2 ** (-10 * t)
}
/** Small deterministic generator (visual use; the simulation owns its own instance). */
export function rng(seed = 1) {
  let s = seed >>> 0 || 1
  const f = () => { s = (s + 0x6D2B79F5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
  f.range = (a, b) => a + (b - a) * f()
  f.sign = () => f() < .5 ? -1 : 1
  f.gauss = () => Math.sqrt(-2 * Math.log(1 - f() * .999999)) * Math.cos(6.283185 * f())
  return f
}
