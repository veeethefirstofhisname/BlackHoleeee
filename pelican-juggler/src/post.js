import * as THREE from 'three';

const MAX_BANDS = 7;

const vert = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';

const downFrag = `
uniform sampler2D uSrc; uniform vec2 uTexel; uniform float uFirst; varying vec2 vUv;
vec3 s(float x, float y){ return texture2D(uSrc, vUv + vec2(x,y)*uTexel).rgb; }
void main(){
  vec3 c = s(0.0,0.0)*0.5 + (s(-1.0,-1.0)+s(1.0,-1.0)+s(-1.0,1.0)+s(1.0,1.0))*0.125;
  if (uFirst > 0.5) {
    c = min(c, vec3(24.0));
    float l = max(c.r, max(c.g, c.b));
    float knee = clamp(l - 0.85, 0.0, 0.7);
    c *= max(knee*knee/(1.4), l - 1.2) / max(l, 1e-4);
  }
  gl_FragColor = vec4(c, 1.0);
}`;

const upFrag = `
uniform sampler2D uSrc; uniform vec2 uTexel; varying vec2 vUv;
void main(){
  vec3 c = vec3(0.0);
  for (int y=-1;y<=1;y++) for (int x=-1;x<=1;x++)
    c += texture2D(uSrc, vUv + vec2(float(x),float(y))*uTexel).rgb * (2.0-abs(float(x))) * (2.0-abs(float(y)));
  gl_FragColor = vec4(c/16.0, 1.0);
}`;

const finalFrag = `
#define N ${MAX_BANDS}
uniform sampler2D uColor, uDepth, uBloom;
uniform vec2 uRes; uniform float uTime, uNear, uFar, uFocus, uDof;
uniform int uCount;
uniform vec4 uBand[N];   // x0, x1, exposure, bloom
uniform vec4 uSunPos[N]; // x, y, flare strength, saturation
uniform vec3 uSunCol[N];
varying vec2 vUv;

float viewZ(vec2 uv){ float d = texture2D(uDepth, uv).x; return (uNear*uFar)/(uFar - d*(uFar-uNear)); }
float coc(float z){ return clamp((z - uFocus - 1.8)/15.0, 0.0, 1.0) + clamp((uFocus - 3.0 - z)/3.0, 0.0, 1.0)*0.8; }
float hash(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }

vec3 aces(vec3 v){
  const mat3 inM = mat3(0.59719,0.07600,0.02840, 0.35458,0.90834,0.13383, 0.04823,0.01566,0.83777);
  const mat3 outM = mat3(1.60475,-0.10208,-0.00327, -0.53108,1.10813,-0.07276, -0.07367,-0.00605,1.07602);
  v = inM * v;
  vec3 a = v*(v+0.0245786) - 0.000090537;
  vec3 b = v*(0.983729*v + 0.4329510) + 0.238081;
  return clamp(outM*(a/b), 0.0, 1.0);
}
vec3 toSRGB(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1.0/2.4)) - 0.055, step(0.0031308, c)); }

void main(){
  vec4 band = uBand[0]; vec4 sp = uSunPos[0]; vec3 sc = uSunCol[0];
  float edge = 1e5;
  for (int i=0;i<N;i++){
    if (i >= uCount) break;
    if (vUv.x >= uBand[i].x && vUv.x < uBand[i].y) { band = uBand[i]; sp = uSunPos[i]; sc = uSunCol[i]; }
    if (uBand[i].x > 0.001) edge = min(edge, abs(vUv.x - uBand[i].x)*uRes.x);
  }
  vec2 px = 1.0/uRes;

  // shallow depth of field: distant scenery softens like through a long lens
  vec3 col = texture2D(uColor, vUv).rgb;
  float z = viewZ(vUv);
  float c0 = coc(z) * uDof;
  if (c0 > 0.35) {
    float tot = 1.0;
    float ang = hash(vUv*uRes)*6.2831;
    for (int i=1;i<=14;i++){
      float r = sqrt(float(i)/14.0);
      float a = ang + float(i)*2.39996;
      vec2 uv = vUv + vec2(cos(a), sin(a))*r*c0*px;
      float zz = viewZ(uv);
      float w = (zz > z - 1.5) ? 1.0 : coc(zz);
      col += texture2D(uColor, clamp(uv, vec2(0.001), vec2(0.999))).rgb * w;
      tot += w;
    }
    col /= tot;
  }
  col += texture2D(uBloom, vUv).rgb * band.w * 0.36;

  // warm glare around a low sun
  if (sp.z > 0.0) {
    vec2 d = (vUv - sp.xy) * vec2(uRes.x/uRes.y, 1.0);
    float r = length(d);
    float g = exp(-r*5.5)*0.34 + exp(-r*18.0)*0.45;
    g += exp(-abs(d.y)*170.0) * exp(-abs(d.x)*4.0) * 0.16;
    col += sc * g * sp.z;
  }

  col = aces(col * band.z * 1.05);
  float luma = dot(col, vec3(0.2126,0.7152,0.0722));
  col = mix(vec3(luma), col, sp.w);
  col = toSRGB(col);

  vec2 q = vUv - 0.5;
  col *= 1.0 - dot(q,q)*0.34;
  col += (hash(vUv*uRes + fract(uTime*7.13)*91.0) - 0.5) * 0.022;
  // light seam between seasons
  col += vec3(1.0,0.94,0.82) * (exp(-edge*edge*0.8)*0.42 + exp(-edge*0.2)*0.07);
  gl_FragColor = vec4(col, 1.0);
}`;

export function createPost(renderer) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
  quad.frustumCulled = false;
  const scene = new THREE.Scene();
  scene.add(quad);
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const pass = (material, target) => {
    quad.material = material;
    renderer.setRenderTarget(target);
    renderer.render(scene, cam);
  };
  const mk = (frag, uniforms, extra = {}) => new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, ...extra });
  const down = mk(downFrag, { uSrc: { value: null }, uTexel: { value: new THREE.Vector2() }, uFirst: { value: 0 } });
  const up = mk(upFrag, { uSrc: { value: null }, uTexel: { value: new THREE.Vector2() } }, { blending: THREE.AdditiveBlending, transparent: true });
  const arr = (f) => Array.from({ length: MAX_BANDS }, f);
  const final = mk(finalFrag, {
    uColor: { value: null }, uDepth: { value: null }, uBloom: { value: null }, uRes: { value: new THREE.Vector2() }, uTime: { value: 0 },
    uNear: { value: 0.3 }, uFar: { value: 900 }, uFocus: { value: 10 }, uDof: { value: 3 }, uCount: { value: 1 },
    uBand: { value: arr(() => new THREE.Vector4(0, 1, 1, 0.5)) }, uSunPos: { value: arr(() => new THREE.Vector4(0, 0, 0, 1)) },
    uSunCol: { value: arr(() => new THREE.Color()) },
  });

  let main = null, mips = [];
  function setSize(w, h) {
    main?.depthTexture.dispose();
    main?.dispose();
    mips.forEach((m) => m.dispose());
    const depthTexture = new THREE.DepthTexture(w, h);
    depthTexture.type = THREE.UnsignedIntType;
    main = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples: 4, depthTexture });
    mips = [];
    let mw = w, mh = h;
    for (let i = 0; i < 5; i++) {
      mw = Math.max(2, mw >> 1); mh = Math.max(2, mh >> 1);
      mips.push(new THREE.WebGLRenderTarget(mw, mh, { type: THREE.HalfFloatType, depthBuffer: false }));
    }
    final.uniforms.uRes.value.set(w, h);
    final.uniforms.uDof.value = h / 230;
  }

  function composite() {
    for (let i = 0; i < mips.length; i++) {
      const src = i === 0 ? main : mips[i - 1];
      down.uniforms.uSrc.value = src.texture;
      down.uniforms.uTexel.value.set(1 / src.width, 1 / src.height);
      down.uniforms.uFirst.value = i === 0 ? 1 : 0;
      pass(down, mips[i]);
    }
    renderer.autoClear = false;
    for (let i = mips.length - 1; i > 0; i--) {
      up.uniforms.uSrc.value = mips[i].texture;
      up.uniforms.uTexel.value.set(1 / mips[i].width, 1 / mips[i].height);
      pass(up, mips[i - 1]);
    }
    renderer.autoClear = true;
    final.uniforms.uColor.value = main.texture;
    final.uniforms.uDepth.value = main.depthTexture;
    final.uniforms.uBloom.value = mips[0].texture;
    pass(final, null);
  }

  return { setSize, composite, uniforms: final.uniforms, get target() { return main; } };
}
