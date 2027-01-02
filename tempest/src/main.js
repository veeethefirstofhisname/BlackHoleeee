// Start-up and the main loop.
import { initGPU, NoWebGPU } from './core/gpu.js';
import { Renderer } from './render/renderer.js';
import { World } from './world/world.js';
import { CameraRig } from './world/camera.js';
import { createSystems } from './systems.js';
import { createGame } from './game.js';
import { SHOTS } from './shots.js';

const params = new URLSearchParams(location.search), canvas = document.getElementById('view'), veil = document.getElementById('veil'), note = document.getElementById('note');
const manual = params.has('manual');                         // a tool steps the clock (see tools/shot.mjs)

async function start() {
  const gpu = await initGPU(canvas), world = new World({ seed: +(params.get('seed') ?? 1) }), rig = new CameraRig();
  const renderer = new Renderer(gpu, { scale: +(params.get('scale') ?? 1), shadow: +(params.get('shadow') ?? (gpu.software ? 2048 : 4096)) }); await renderer.init();
  const ctx = { gpu, renderer, world, rig, params, canvas }; await createSystems(ctx); const game = await createGame(ctx); await gpu.ready();
  const size = () => { const fixedW = +params.get('w'), k = Math.min(devicePixelRatio || 1, 2), w = fixedW || Math.round(canvas.clientWidth * k), h = +params.get('h') || Math.round(canvas.clientHeight * k); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; } renderer.resize(w, h); };
  const setShot = (name) => { const s = SHOTS[name]; if (!s) throw new Error('No shot ' + name); rig.shot = name; s.set(world, rig); }; size();

  const STEP = 1 / 60; let acc = 0;
  /** Move the world on by dt in fixed steps, so that play, tests and films behave alike. */
  const advance = (dt) => { acc += Math.min(dt, 0.25); let n = 0; while (acc >= STEP - 1e-9 && n++ < 15) { game.step(STEP); acc -= STEP; } };
  const draw = (dt, target) => renderer.frame(world, rig.update(world, dt), dt, target);
  if (params.has('shot')) setShot(params.get('shot'));

  window.tempest = {
    gpu, world, rig, renderer, game, shots: SHOTS, setShot, errors: gpu.errors,
    /** Simulate `seconds` at `fps` steps; the last `draws` steps are also drawn (temporal effects need several frames to settle). */
    async run(seconds, fps = 30, draws = 0) { const n = Math.max(draws, Math.round(seconds * fps)); for (let i = 0; i < n; i++) { advance(1 / fps); if (i >= n - draws) draw(1 / fps, this.target()); else renderer.tick(world, rig.update(world, 1 / fps), 1 / fps); await this.settled(); } },
    /** Wait for the GPU, and for anything systems read back from it. */
    async settled() { await gpu.queue.onSubmittedWorkDone(); for (const s of renderer.systems) await s.settle?.(); },
    target() { if (!this.tex || this.tex.width !== canvas.width || this.tex.height !== canvas.height) this.tex = gpu.texture('capture', canvas.width, canvas.height, gpu.format, 'rcs'); return this.tex; },
    /** Draw one frame and return its pixels as RGBA bytes. */
    async frame(dt = 0) { const t = this.target(); if (dt > 0) advance(dt); draw(dt, t); await this.settled(); const p = await gpu.readPixels(t); if (gpu.format.startsWith('bgra')) for (let i = 0; i < p.length; i += 4) { const a = p[i]; p[i] = p[i + 2]; p[i + 2] = a; } return p; },
    async png(dt = 0) { const p = await this.frame(dt), c = new OffscreenCanvas(canvas.width, canvas.height); c.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(p.buffer), canvas.width, canvas.height), 0, 0); const b = new Uint8Array(await (await c.convertToBlob({ type: 'image/png' })).arrayBuffer()); let s = ''; for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768)); return btoa(s); },
    /** Send one frame's raw pixels to the film tool. */
    async send(url, dt) { await fetch(url, { method: 'POST', body: await this.frame(dt) }); }, advance,
  };
  veil.classList.add('gone'); window.tempestReady = true; if (manual) return;
  let last = performance.now(); const loop = (now) => { const dt = Math.min(0.1, (now - last) / 1000); last = now; size(); advance(dt); draw(dt); requestAnimationFrame(loop); }; requestAnimationFrame(loop);
}
start().catch((e) => { console.error(e); window.tempestError = String(e.stack ?? e); note.textContent = e instanceof NoWebGPU ? e.message + ' Tempest needs a recent version of Chrome, Edge or Safari on a device with a graphics chip.' : 'Something went wrong while starting: ' + e.message; });
