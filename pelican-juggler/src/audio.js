/* A two-strike bicycle bell, synthesised: inharmonic partials with their own decays. */
let ctx = null;

export function ringChime() {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC) return;
  ctx ||= new AC();
  if (ctx.state === 'suspended') ctx.resume();
  const out = ctx.createGain();
  out.gain.value = 0.22;
  const comp = ctx.createDynamicsCompressor();
  out.connect(comp).connect(ctx.destination);
  const f0 = 1960;
  const partials = [[1, 1, 1.5], [1.006, 0.7, 1.4], [2.02, 0.42, 0.9], [2.76, 0.28, 0.6], [4.07, 0.16, 0.34], [5.43, 0.09, 0.22]];
  for (const [when, level] of [[0, 1], [0.17, 0.85]]) {
    const t = ctx.currentTime + when + 0.01;
    for (const [ratio, amp, decay] of partials) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.type = 'sine';
      o.frequency.value = f0 * ratio;
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(amp * level, t + 0.004);
      g.gain.exponentialRampToValueAtTime(0.0001, t + decay);
      o.connect(g).connect(out);
      o.start(t);
      o.stop(t + decay + 0.05);
    }
    // the metallic tick of the striker
    const len = Math.floor(ctx.sampleRate * 0.02);
    const buf = ctx.createBuffer(1, len, ctx.sampleRate);
    const d = buf.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** 3;
    const n = ctx.createBufferSource(), hp = ctx.createBiquadFilter(), g = ctx.createGain();
    n.buffer = buf; hp.type = 'highpass'; hp.frequency.value = 4000; g.gain.value = 0.5 * level;
    n.connect(hp).connect(g).connect(out);
    n.start(t);
  }
}
