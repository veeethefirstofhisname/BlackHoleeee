// Ties play together: input, the bottle in the hands, ships, guns, the player on deck. First version: everything floats and the view can be switched.
import { quat, v3, damp, clamp } from './core/math.js';

export async function createGame({ world, rig, canvas }) {
  const keys = new Set(); let drag = null;
  addEventListener('keydown', (e) => { keys.add(e.code); if (e.code === 'Tab') { e.preventDefault(); world.view = world.view === 'deck' ? 'hold' : 'deck'; } if (e.code === 'KeyE') world.bottle.want = world.bottle.want ? 0 : 1; }); addEventListener('keyup', (e) => keys.delete(e.code));
  canvas.addEventListener('pointerdown', (e) => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); }); canvas.addEventListener('pointerup', () => { drag = null; });
  canvas.addEventListener('pointermove', (e) => { if (!drag) return; const dx = (e.clientX - drag[0]) * 0.004, dy = (e.clientY - drag[1]) * 0.004; drag = [e.clientX, e.clientY]; if (world.view === 'deck') { world.player.yaw -= dx; world.player.pitch = clamp(world.player.pitch - dy, -1.3, 1.4); } else if (world.bottle.held > 0.5) { world.bottle.roll += dy; world.bottle.pitch -= dx; } else rig.hold.yaw -= dx; });
  return {
    step(dt) {
      const b = world.bottle; if (b.want !== undefined) { b.held = damp(b.held, b.want, 4, dt); b.p = v3.damp(b.p, b.want ? [0, 72, 19] : [0, 54, 0], 4, dt); } world.step(dt);
      world.ships.forEach((s) => { // ride the sea
        const f = quat.rot(s.q, [1, 0, 0]), yaw = Math.atan2(-f[2], f[0]), h = world.sea.height, c = Math.cos(yaw), n = Math.sin(yaw), at = (x, z) => h(s.p[0] + x * c + z * n, s.p[2] - x * n + z * c), fore = at(11, 0), aft = at(-11, 0), port = at(0, -3.6), star = at(0, 3.6);
        s.yaw = (s.yaw ?? yaw) + dt * 0.02; s.pt = damp(s.pt ?? 0, Math.atan2(fore - aft, 22), 2.2, dt); s.rl = damp(s.rl ?? 0, Math.atan2(port - star, 7.2) * 0.7, 1.6, dt); s.p[1] = damp(s.p[1], (fore + aft + port + star) / 4, 3, dt); s.q = quat.ypr(s.yaw, s.pt, s.rl); s.p[0] += Math.cos(s.yaw) * 1.2 * dt; s.p[2] -= Math.sin(s.yaw) * 1.2 * dt;
      });
      const d = world.player, sp = 2.2 * dt; if (world.view === 'deck') { const fx = (keys.has('KeyW') ? 1 : 0) - (keys.has('KeyS') ? 1 : 0), fz = (keys.has('KeyD') ? 1 : 0) - (keys.has('KeyA') ? 1 : 0); d.p[0] = clamp(d.p[0] + (Math.cos(d.yaw) * fx + Math.sin(d.yaw) * fz) * sp, -15.5, 15); d.p[2] = clamp(d.p[2] + (-Math.sin(d.yaw) * fx + Math.cos(d.yaw) * fz) * sp, -3.2, 3.2); }
    },
  };
}
