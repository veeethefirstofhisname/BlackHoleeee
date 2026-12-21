import * as THREE from 'three';
import { V, TAU, lerp, clamp, smooth, mesh } from './util.js';
import { createPelican } from './pelican.js';
import { createBike, pedalPos, WHEEL_R, LAMP_POS, glowTexture } from './bike.js';
import { createJuggler } from './juggle.js';
import { createFx } from './fx.js';
import { createPost } from './post.js';
import { ringChime } from './audio.js';
import { clock } from './env/common.js';
import { createSpring } from './env/spring.js';
import { createSummer } from './env/summer.js';
import { createAutumn } from './env/autumn.js';
import { createWinter } from './env/winter.js';

const $ = (s) => document.querySelector(s);
const ROAD_SPEED = 2.3;   // metres per second at 1x
const GEAR = 1.75;
const FOV = 30, YAW = 0.314, CAM_LIFT = 0.45;

const canvas = $('#scene');
const loader = $('#loader');
const step = (text) => new Promise((res) => { loader.querySelector('span').textContent = text; setTimeout(res, 30); });

async function boot() {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  } catch (err) {
    loader.querySelector('span').textContent = 'This scene needs WebGL 2. Try a recent Chrome, Edge, Firefox or Safari.';
    throw err;
  }
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;

  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xffffff, 0.01);
  const camera = new THREE.PerspectiveCamera(FOV, 1, 0.3, 900);

  /* ---------------- hero */
  await step('Laying feathers one by one…');
  const pelican = createPelican();
  scene.add(pelican.root);
  await step('Truing the spokes…');
  const bike = createBike();
  scene.add(bike.root);
  await step('Polishing the bowling balls…');
  let fx = null;
  const events = {
    emit(name, pos, ball, label) {
      if (!fx) return;
      if (name === 'catch') fx.onCatch(pos);
      if (name === 'trick') toast(label);
    },
  };
  const juggler = createJuggler(events);
  scene.add(juggler.group);

  /* ---------------- seasons */
  await step('Planting cherry trees…');
  const spring = createSpring();
  await step('Filling the ocean…');
  const summer = createSummer();
  await step('Turning the maples…');
  const autumn = createAutumn();
  await step('Waiting for snow…');
  const winter = createWinter();
  const seasons = [spring, summer, autumn, winter];
  seasons.forEach((s) => scene.add(s.group));
  fx = createFx(scene, juggler, pelican, bike);

  /* ---------------- light */
  const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1);
  const sun = new THREE.DirectionalLight(0xffffff, 3);
  sun.position.set(2.6, 6.5, 4.6);
  sun.target.position.set(0, 1.3, 0);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -3.2, right: 3.2, top: 3.6, bottom: -2.6, near: 1, far: 16 });
  sun.shadow.bias = -0.00035;
  sun.shadow.normalBias = 0.018;
  sun.shadow.radius = 3.5;
  const rim = new THREE.DirectionalLight(0xffffff, 1);
  rim.position.set(-3.5, 3.4, -4.2);
  const lamp = new THREE.SpotLight(0xffd59a, 0, 11, 0.42, 0.6, 1.3);
  lamp.position.copy(LAMP_POS).add(V(0.09, 0, 0));
  lamp.target.position.set(4.6, -0.2, 0);
  const cabinLight = new THREE.PointLight(0xff9a40, 0, 9, 1.6);
  scene.add(hemi, sun, sun.target, rim, lamp, lamp.target, cabinLight);

  /* headlight beam */
  const beamMat = new THREE.ShaderMaterial({
    uniforms: { uInt: { value: 0 }, uTime: clock.uTime },
    vertexShader: `varying float vL; varying vec3 vN, vV; varying vec3 vP;
      void main(){ vL = uv.y; vP = position; vN = normalize(normalMatrix*normal); vec4 mv = modelViewMatrix*vec4(position,1.0); vV = -mv.xyz; gl_Position = projectionMatrix*mv; }`,
    fragmentShader: `uniform float uInt, uTime; varying float vL; varying vec3 vN, vV; varying vec3 vP;
      float h(vec3 p){ return fract(sin(dot(p, vec3(12.9898,78.233,37.719)))*43758.5453); }
      float n(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.0-2.0*f);
        return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x), mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x), f.y),
                   mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x), mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x), f.y), f.z); }
      void main(){
        float soft = pow(abs(dot(normalize(vN), normalize(vV))), 2.2);
        float fall = pow(vL, 1.7);
        float dust = 0.7 + 0.6*n(vP*3.4 + vec3(uTime*2.2, uTime*0.7, 0.0));
        gl_FragColor = vec4(vec3(1.0,0.82,0.5)*soft*fall*dust*uInt, 1.0);
      }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  });
  const BEAM = 5.2;
  const beamGeo = new THREE.CylinderGeometry(0.075, 1.15, BEAM, 48, 1, true);
  beamGeo.translate(0, -BEAM / 2, 0);
  const beam = new THREE.Mesh(beamGeo, beamMat);
  beam.position.copy(LAMP_POS).add(V(0.05, 0, 0));
  beam.quaternion.setFromUnitVectors(V(0, -1, 0), V(1, -0.22, 0).normalize());
  beam.renderOrder = 2;
  scene.add(beam);

  /* soft contact shadows keep the tyres planted */
  const blob = glowTexture('rgba(255,255,255,1)', 'rgba(255,255,255,0.5)');
  const contact = new THREE.MeshBasicMaterial({ map: blob, color: 0x000000, transparent: true, opacity: 0.5, depthWrite: false, fog: false });
  for (const [x, w, h] of [[-0.86, 0.75, 0.24], [0.94, 0.75, 0.24], [0.04, 2.5, 0.7]]) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h).rotateX(-Math.PI / 2), w > 1 ? contact.clone() : contact);
    if (w > 1) m.material.opacity = 0.28;
    m.position.set(x, 0.016, 0);
    m.renderOrder = 1;
    scene.add(m);
  }

  /* ---------------- image-based light, one per season */
  await step('Mixing the season light…');
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envOf = (e) => {
    const s = new THREE.Scene();
    const u = {
      z: { value: new THREE.Color(e.zenith) }, h: { value: new THREE.Color(e.horizon) }, g: { value: new THREE.Color(e.ground) },
      s: { value: new THREE.Color(e.sun) }, p: { value: e.sunPow }, w: { value: new THREE.Color(e.warm || 0x000000) },
    };
    s.add(new THREE.Mesh(new THREE.SphereGeometry(20, 64, 48), new THREE.ShaderMaterial({
      uniforms: u, side: THREE.BackSide,
      vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
      fragmentShader: `uniform vec3 z,h,g,s,w; uniform float p; varying vec3 d;
        float box(vec3 n, vec3 c, float r){ return smoothstep(cos(r*1.5), cos(r*0.7), dot(n, normalize(c))); }
        void main(){ vec3 n = normalize(d);
          vec3 c = n.y > 0.0 ? mix(h, z, pow(n.y, 0.5)) : mix(h*0.6, g*0.55, pow(-n.y, 0.35));
          c += s * box(n, vec3(0.45,0.75,0.5), 0.16) * p * 0.6;     // key
          c += s * box(n, vec3(-0.7,0.3,-0.65), 0.22) * p * 0.18;   // back light
          c += vec3(1.0) * box(n, vec3(-0.5,0.55,0.7), 0.3) * 0.8;  // studio fill for glossy things
          c += w * box(n, vec3(-0.9,0.0,-0.2), 0.3) * 3.0;
          gl_FragColor = vec4(c, 1.0); }`,
    })));
    return pmrem.fromScene(s, 0.02).texture;
  };
  seasons.forEach((s) => { s.look.envMap = envOf(s.look.env); });

  const cFrame = new THREE.Color(), cTrim = new THREE.Color();
  function useSeason(i) {
    const s = seasons[i], L = s.look;
    seasons.forEach((o, k) => { o.group.visible = k === i; });
    for (const [id, g] of Object.entries(fx.groups)) g.visible = id === s.id;
    scene.environment = L.envMap;
    scene.environmentIntensity = 0.75;
    scene.fog.color.set(L.fog.color);
    scene.fog.density = L.fog.density;
    sun.color.set(L.sun.color); sun.intensity = L.sun.int;
    hemi.color.set(L.hemi.sky); hemi.groundColor.set(L.hemi.ground); hemi.intensity = L.hemi.int;
    rim.color.set(L.rim.color); rim.intensity = L.rim.int;
    bike.setColors(cFrame.set(L.accent.frame), cTrim.set(L.accent.trim));
    pelican.scarf.material.sheenColor.set(L.accent.sheen);
    lamp.intensity = L.lamp * 34;
    bike.glow.material.opacity = 0.12 + L.lamp * 0.8;
    bike.lensMat.color.setRGB(1, 0.86, 0.58).multiplyScalar(0.8 + L.lamp * 7);
    beamMat.uniforms.uInt.value = L.lamp * L.lamp * 0.34;
    beam.visible = L.lamp > 0.2;
    cabinLight.intensity = s.id === 'winter' ? 9 : 0;
    if (s.id === 'winter') cabinLight.position.copy(s.cabinLight);
    fx.tint(L);
    fx.dustColor(new THREE.Color(s.id === 'winter' ? 0xdfe8ff : s.id === 'summer' ? 0xf0d9a8 : 0xc9b598));
  }

  /* ---------------- camera + sizing */
  const post = createPost(renderer);
  const size = { w: 1, h: 1 };
  const target = V();
  let quality = 1, dist0 = 10;
  function resize() {
    const cw = window.innerWidth, ch = window.innerHeight;
    const pr = Math.min(window.devicePixelRatio || 1, 2) * quality;
    const cap = Math.min(1, Math.sqrt(3.4e6 * quality / (cw * pr * ch * pr)));
    size.w = Math.max(2, Math.round(cw * pr * cap));
    size.h = Math.max(2, Math.round(ch * pr * cap));
    renderer.setPixelRatio(1);
    renderer.setSize(size.w, size.h, false);
    post.setSize(size.w, size.h);
    document.documentElement.style.setProperty('--labels', `${$('#top').getBoundingClientRect().bottom + 10}px`);

    // frame the rider between the two bars, with head-room for five balls
    const topPx = $('#top').offsetHeight, botPx = $('#bottom').offsetHeight;
    const free = Math.max(ch * 0.4, ch - topPx - botPx);
    let visH = (4.55 * ch) / free;
    const aspect = cw / ch;
    if (visH * aspect < 3.55) visH = 3.55 / aspect;
    const perPx = visH / ch;
    const yBottom = -0.06 - botPx * perPx - Math.max(0, (free * perPx - 4.55) * 0.4);
    dist0 = visH / (2 * Math.tan((FOV * Math.PI) / 360));
    target.set(0.12, yBottom + visH / 2, 0);
    camera.aspect = aspect;
    camera.position.set(target.x + Math.sin(YAW) * dist0, target.y + CAM_LIFT * (dist0 / 10), Math.cos(YAW) * dist0);
    camera.lookAt(target);
    camera.clearViewOffset();
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    post.uniforms.uFocus.value = dist0;
    fx.setPointScale(size.h / (2 * Math.tan((FOV * Math.PI) / 360)));
  }

  /* ---------------- bands */
  let mode = -1;            // -1 = all four
  let drift = 0.125, wipe = null;
  const bandList = () => {
    const out = [];
    for (let i = 0; i < 4; i++) {
      const a = (((i * 0.25 - drift + 0.25) % 1) + 1) % 1;
      if (a + 0.25 > 1.0001) { out.push({ s: i, x0: a, x1: 1 }, { s: i, x0: 0, x1: a - 0.75 }); } else out.push({ s: i, x0: a, x1: a + 0.25 });
    }
    return out.filter((b) => b.x1 - b.x0 > 0.0005).sort((p, q) => p.x0 - q.x0);
  };
  const ownBand = (i) => bandList().filter((b) => b.s === i).sort((p, q) => (q.x1 - q.x0) - (p.x1 - p.x0))[0];
  function layout() {
    const base = mode >= 0 && !wipe ? [{ s: mode, x0: 0, x1: 1 }] : wipe ? wipe.under() : bandList();
    if (!wipe) return base;
    const k = smooth(0, 1, wipe.t);
    const x0 = lerp(wipe.from[0], wipe.to[0], k), x1 = lerp(wipe.from[1], wipe.to[1], k);
    const out = [];
    for (const b of base) {
      if (b.x0 < x0) out.push({ s: b.s, x0: b.x0, x1: Math.min(b.x1, x0) });
      if (b.x1 > x1) out.push({ s: b.s, x0: Math.max(b.x0, x1), x1: b.x1 });
    }
    if (x1 - x0 > 0.001) out.push({ s: wipe.season, x0, x1 });
    return out.filter((b) => b.x1 - b.x0 > 0.0005);
  }

  function choose(next) {
    if (next === mode) return;
    wipe = null;
    const prev = mode;
    if (next >= 0) {
      const from = prev < 0 ? ownBand(next) : null;
      wipe = {
        t: 0, season: next,
        from: from ? [from.x0, from.x1] : [1, 1], to: from ? [0, 1] : [0, 1],
        under: prev < 0 ? bandList : () => [{ s: prev, x0: 0, x1: 1 }],
      };
    } else {
      const home = ownBand(prev);
      wipe = { t: 0, season: prev, from: [0, 1], to: [home.x0, home.x1], under: bandList };
    }
    mode = next;
    document.querySelectorAll('[data-season]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.season) === next)));
  }

  /* ---------------- UI */
  let speed = 1, paused = false;
  const speedEl = $('#speed'), speedOut = $('#speedOut'), ballOut = $('#ballCount');
  speedEl.addEventListener('input', () => { speed = Number(speedEl.value); speedOut.textContent = `${speed.toFixed(1)}×`; });
  document.querySelectorAll('[data-season]').forEach((b) => b.addEventListener('click', () => choose(Number(b.dataset.season))));
  const syncBalls = () => {
    const n = juggler.count();
    ballOut.textContent = n;
    $('#addBall').disabled = n >= 5;
    $('#removeBall').disabled = n <= 1;
  };
  $('#addBall').addEventListener('click', () => { juggler.add(); syncBalls(); });
  $('#removeBall').addEventListener('click', () => { juggler.remove(); syncBalls(); });
  $('#trick').addEventListener('click', () => { juggler.trick(); toast('Get ready…'); });
  const bell = () => { bike.ring(); fx.ringBell(); ringChime(); };
  $('#bell').addEventListener('click', bell);
  $('#fish').addEventListener('click', () => fx.tossFish());
  $('#save').addEventListener('click', savePhoto);
  // A hosted claude.ai page cannot start a download itself; it has to go through this.
  const hosted = window.claude?.use?.('downloads');
  hosted?.then((d) => { if (!d) $('#save').hidden = true; });
  syncBalls();

  const hitSpheres = [[V(-0.3, 1.48, 0), 0.42], [V(0.05, 1.6, 0), 0.4], [V(0.28, 1.95, 0), 0.22], [V(0.42, 2.45, 0), 0.22], [V(0.9, 2.3, 0), 0.2], [V(1.2, 2.22, 0), 0.14]];
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(), tmp = V();
  const hitPelican = (e) => {
    ndc.set((e.clientX / window.innerWidth) * 2 - 1, -(e.clientY / window.innerHeight) * 2 + 1);
    camera.clearViewOffset();
    ray.setFromCamera(ndc, camera);
    return hitSpheres.some(([c, r]) => ray.ray.distanceSqToPoint(tmp.copy(c)) < r * r);
  };
  canvas.addEventListener('click', (e) => {
    if (hitPelican(e)) { fx.tossFish(); return; }
    if (mode < 0) {
      const x = e.clientX / window.innerWidth;
      const b = layout().find((q) => x >= q.x0 && x < q.x1);
      if (b) choose(b.s);
    }
  });
  canvas.addEventListener('pointermove', (e) => { canvas.style.cursor = hitPelican(e) || mode < 0 ? 'pointer' : 'default'; });
  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT' || e.metaKey || e.ctrlKey) return;
    const k = e.key.toLowerCase();
    if (k >= '0' && k <= '4') choose(Number(k) - 1);
    else if (k === 'b') bell();
    else if (k === 'f') fx.tossFish();
    else if (k === 't') $('#trick').click();
    else if (k === '+' || k === '=') $('#addBall').click();
    else if (k === '-') $('#removeBall').click();
    else if (k === ' ' && e.target.tagName !== 'BUTTON') { paused = !paused; e.preventDefault(); }
  });

  const labels = [...document.querySelectorAll('.band-label')];
  const subtitle = $('#subtitle');
  let shownSub = '';
  function syncText(bands) {
    const mid = bands.find((b) => 0.5 >= b.x0 && 0.5 < b.x1) || bands[0];
    const title = mode >= 0 ? seasons[mode].title : `FOUR SEASONS RIDE · ${seasons[mid.s].title}`;
    if (title !== shownSub) {
      shownSub = title;
      subtitle.textContent = title;
      subtitle.classList.remove('in'); void subtitle.offsetWidth; subtitle.classList.add('in');
    }
    labels.forEach((el, i) => {
      const own = bands.filter((b) => b.s === i).sort((p, q) => (q.x1 - q.x0) - (p.x1 - p.x0))[0];
      const show = mode < 0 && !wipe && own && own.x1 - own.x0 > 0.11;
      el.style.opacity = show ? 1 : 0;
      if (own) el.style.left = `${((own.x0 + own.x1) / 2) * 100}%`;
    });
  }

  /* ---------------- simulation */
  let t = 0, travelled = 0, wheel = 0;
  const gaze = V(0.3, 3.4, 0.3);
  function simulate(dt) {
    t += dt;
    travelled += ROAD_SPEED * dt;
    wheel = travelled / WHEEL_R;
    const crank = wheel / GEAR;
    clock.uTime.value = t;
    clock.uDist.value = travelled;

    juggler.update(dt);
    fx.update(dt, t, dt > 0 ? 1 : 0);
    bike.update({ dt, wheel, crank });

    let high = null;
    for (const b of juggler.balls) if (!b.leaving && (!high || b.g.position.y > high.g.position.y)) high = b;
    if (high) gaze.lerp(high.g.position, 1 - Math.exp(-dt * 7));
    const m = fx.mouthState();
    pelican.update({
      t, dt, crank, hands: juggler.hands, gaze, eyeUp: clamp((gaze.y - 2.6) * 0.5),
      pedal: (i) => pedalPos(i, crank), wind: 1, ...m,
    });
    seasons.forEach((s) => s.update(dt, t, travelled, { pointScale: size.h / (2 * Math.tan((FOV * Math.PI) / 360)) }));
  }

  /* ---------------- drawing */
  const sunScreen = V();
  function draw() {
    const bands = layout();
    const rt = post.target;
    const U = post.uniforms;
    renderer.shadowMap.needsUpdate = true;
    bands.forEach((b, i) => {
      const L = seasons[b.s].look;
      const x0 = Math.floor(b.x0 * size.w), x1 = Math.min(size.w, Math.ceil(b.x1 * size.w));
      useSeason(b.s);
      camera.setViewOffset(size.w, size.h, x0, 0, x1 - x0, size.h);
      rt.viewport.set(x0, 0, x1 - x0, size.h);
      rt.scissor.set(x0, 0, x1 - x0, size.h);
      rt.scissorTest = true;
      renderer.setRenderTarget(rt);
      renderer.render(scene, camera);
      camera.clearViewOffset();

      U.uBand.value[i].set(b.x0, b.x1 >= 0.999 ? 1.01 : b.x1, L.exposure, L.bloom);
      let flare = L.flare || 0;
      if (flare) {
        sunScreen.copy(L.sunDir).multiplyScalar(300).add(camera.position).project(camera);
        U.uSunPos.value[i].set(sunScreen.x * 0.5 + 0.5, sunScreen.y * 0.5 + 0.5, flare, 1.06);
      } else U.uSunPos.value[i].set(0, 0, 0, 1.06);
      U.uSunCol.value[i].set(L.sun.color);
    });
    U.uCount.value = bands.length;
    U.uTime.value = t;
    post.composite();
    return bands;
  }

  let toastTimer = 0;
  function toast(text) {
    const el = $('#toast');
    el.textContent = text;
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 1600);
  }

  function savePhoto() {
    draw();
    canvas.toBlob(async (blob) => {
      if (!blob) { toast('Could not save the photo'); return; }
      const filename = `pelican-juggler-${mode < 0 ? 'four-seasons' : seasons[mode].id}.png`;
      if (hosted) {
        try {
          await (await hosted).save({ filename, data: blob });
          toast('Photo saved');
        } catch (err) {
          if (err?.code !== 'declined') toast('Could not save the photo');
        }
        return;
      }
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      toast('Photo saved');
    }, 'image/png');
  }

  await step('Warming up the lens…');
  window.addEventListener('resize', resize);
  resize();
  const params = new URLSearchParams(location.search);
  const want = ['spring', 'summer', 'autumn', 'winter'].indexOf(params.get('season'));
  if (want >= 0) { mode = want; document.querySelectorAll('[data-season]').forEach((b) => b.setAttribute('aria-pressed', String(Number(b.dataset.season) === want))); }
  for (let i = 0; i < 90; i++) simulate(1 / 60);
  syncText(draw());
  loader.classList.add('gone');

  let last = performance.now(), slow = 0, frames = 0, acc = 0;
  function frame(now) {
    const raw = (now - last) / 1000;
    last = now;
    const dt = Math.min(raw, 1 / 20);
    if (!paused) {
      const sdt = dt * speed;
      // sub-step so fast playback stays accurate
      const n = Math.max(1, Math.ceil(sdt / (1 / 50)));
      for (let i = 0; i < n; i++) simulate(sdt / n);
      if (mode < 0 && !wipe) drift = (drift + sdt / 40) % 1;
    }
    if (wipe) { wipe.t += Math.min(raw, 0.12) / 1.05; if (wipe.t >= 1) wipe = null; }
    syncText(draw());

    // trade resolution for smoothness on slower machines
    if (raw < 0.25) { acc += raw; frames++; }
    if (frames >= 45) {
      const avg = acc / frames;
      if (avg > 1 / 45 && quality > 0.45) { quality = Math.max(0.45, quality * 0.82); resize(); }
      else if (avg < 1 / 57 && quality < 1) { slow++; if (slow > 3) { quality = Math.min(1, quality * 1.12); slow = 0; resize(); } }
      acc = 0; frames = 0;
    }
    handle = requestAnimationFrame(frame);
  }
  let handle = 0;
  if (!params.has('still')) handle = requestAnimationFrame(frame);

  // handy for automated checks and screenshots
  window.__ride = {
    renderer, scene, camera, juggler, fx, choose,
    advance(seconds, fps = 60) { for (let i = 0; i < seconds * fps; i++) { simulate(1 / fps); if (mode < 0 && !wipe) drift = (drift + 1 / fps / 40) % 1; if (wipe) { wipe.t += 1 / fps / 1.05; if (wipe.t >= 1) wipe = null; } } syncText(draw()); },
    stop() { cancelAnimationFrame(handle); },
    setQuality(q) { quality = q; resize(); },
    pause(p) { paused = p; },
  };
}

boot();
