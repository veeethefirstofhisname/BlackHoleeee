// HDR frame: MSAA scene -> bloom chain -> optional depth of field -> film grade. No external post library.
import * as THREE from 'three'

const VS = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }'
const tri = new THREE.BufferGeometry()
tri.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3))
tri.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2))

class Pass {
  constructor(fragmentShader, uniforms = {}, defines = {}) {
    this.u = Object.fromEntries(Object.entries(uniforms).map(([k, v]) => [k, { value: v }]))
    this.mat = new THREE.ShaderMaterial({ vertexShader: VS, fragmentShader, uniforms: this.u, defines, depthTest: false, depthWrite: false, toneMapped: false })
    this.mesh = new THREE.Mesh(tri, this.mat); this.mesh.frustumCulled = false
    this.scene = new THREE.Scene(); this.scene.add(this.mesh)
  }
  draw(r, target, cam) { r.setRenderTarget(target); r.render(this.scene, cam) }
}
const LUMA = 'float luma(vec3 c){ return dot(c, vec3(.2126,.7152,.0722)); }'

export const QUALITY = {
  low: { scale: .72, msaa: 0, shadow: 1024, bloom: 4, dof: false, outline: false, soft: false, particles: .5 },
  medium: { scale: .9, msaa: 2, shadow: 1536, bloom: 5, dof: true, outline: true, soft: true, particles: .8 },
  high: { scale: 1, msaa: 4, shadow: 2048, bloom: 6, dof: true, outline: true, soft: true, particles: 1 },
  ultra: { scale: 1.25, msaa: 4, shadow: 4096, bloom: 6, dof: true, outline: true, soft: true, particles: 1.25 }
}

export class Pipeline {
  constructor(canvas, quality = 'high') {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance', stencil: false, preserveDrawingBuffer: false })
    r.outputColorSpace = THREE.SRGBColorSpace; r.toneMapping = THREE.NoToneMapping
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = false
    this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1)
    this.look = { exposure: 1.22, bloom: .62, vignette: .85, grain: .045, sat: 1.04, contrast: 1.0, lift: 0, tint: new THREE.Color(1, 1, 1), bars: 0, flash: new THREE.Color(0, 0, 0), fade: 0, dof: 0, focus: 6, range: 3.2, ca: .0, mono: 0, ink: 0 }
    this.down = new Pass(`varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float first; ${LUMA}
      vec3 s(vec2 o){ vec3 c = texture2D(t, vUv + o*px).rgb; return min(c, vec3(60.)); }
      void main(){
        vec3 a=s(vec2(-1.,-1.)), b=s(vec2(1.,-1.)), c=s(vec2(-1.,1.)), d=s(vec2(1.,1.)), e=s(vec2(0.)), f=s(vec2(-2.,0.)), g=s(vec2(2.,0.)), h=s(vec2(0.,-2.)), i=s(vec2(0.,2.));
        vec3 o;
        if(first>.5){ // Karis weights stop single hot pixels from flickering
          float wa=1./(1.+luma(a)),wb=1./(1.+luma(b)),wc=1./(1.+luma(c)),wd=1./(1.+luma(d)),we=1./(1.+luma(e));
          o=(a*wa+b*wb+c*wc+d*wd+e*we)/(wa+wb+wc+wd+we);
          float l=luma(o); o*= smoothstep(.75,2.2,l);
        } else o=(a+b+c+d)*.155+e*.14+(f+g+h+i)*.06;
        gl_FragColor=vec4(max(o,0.),1.); }`, { t: null, px: new THREE.Vector2(), first: 0 })
    this.up = new Pass(`varying vec2 vUv; uniform sampler2D t, base; uniform vec2 px; uniform float k;
      void main(){ vec3 c=vec3(0.); for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++){ float w=(x==0?2.:1.)*(y==0?2.:1.); c+=texture2D(t,vUv+vec2(x,y)*px).rgb*w; }
        gl_FragColor=vec4(texture2D(base,vUv).rgb + c/16.*k,1.); }`, { t: null, base: null, px: new THREE.Vector2(), k: .85 })
    this.coc = new Pass(`varying vec2 vUv; uniform sampler2D t, d; uniform vec2 px; uniform float near, far, focus, range, amt; uniform float aspect;
      float z(vec2 u){ float n=texture2D(d,u).r*2.-1.; return 2.*near*far/(far+near-n*(far-near)); }
      float coc(vec2 u){ float q=z(u); return clamp((q-focus)/(q>focus?range:range*.45),-1.,1.); }
      void main(){
        float c0=coc(vUv); vec3 acc=texture2D(t,vUv).rgb; float w=1.; 
        for(int i=1;i<44;i++){ float f=float(i), r=sqrt(f/44.), a=f*2.39996;
          vec2 o=vec2(cos(a),sin(a))*r*amt*vec2(1./aspect,1.);
          float c=coc(vUv+o); float s=abs(c); 
          float k=(c<c0? s : min(s,abs(c0)));       // a sharp foreground never bleeds outward
          k=smoothstep(r*.9-.08, r*.9+.08, k);
          vec3 q=min(texture2D(t,vUv+o).rgb,vec3(24.)); acc+=q*k; w+=k; }
        gl_FragColor=vec4(acc/w,1.); }`, { t: null, d: null, px: new THREE.Vector2(), near: .1, far: 60, focus: 6, range: 3, amt: .012, aspect: 1.78 })
    this.grade = new Pass(`varying vec2 vUv; uniform sampler2D t, b; uniform float exposure, bloom, vignette, grain, sat, contrast, lift, bars, fade, time, ca, aspect, mono, ink; uniform vec3 tint, flash; ${LUMA}
      vec3 film(vec3 x){ // ACES fit with a slightly softer shoulder
        x*=.72; const mat3 A=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777); const mat3 B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);
        x=A*x; x=(x*(x+.0245786)-.000090537)/(x*(.983729*x+.4329510)+.238081); return clamp(B*x,0.,1.); }
      float h(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
      void main(){
        vec2 q=vUv-.5; vec2 dir=q*dot(q,q)*ca;
        vec3 c = ca>0. ? vec3(texture2D(t,vUv+dir).r, texture2D(t,vUv).g, texture2D(t,vUv-dir).b) : texture2D(t,vUv).rgb;
        c += texture2D(b,vUv).rgb*bloom;
        c *= exposure*tint;
        float v=dot(q*vec2(min(aspect,1.9)/1.6,1.),q*vec2(min(aspect,1.9)/1.6,1.)); c*=mix(1.,smoothstep(.72,.06,v),vignette);
        c = film(c);
        float l=luma(c); c=mix(vec3(l),c,sat);
        c = pow(max(c,0.),vec3(1./2.2)); l=luma(c);
        c = (c-.5)*contrast+.5+lift;
        // cool shadows, warm highlights
        c += mix(vec3(-.010,.0,.016),vec3(.014,.004,-.014),smoothstep(.12,.72,l))*smoothstep(0.,.12,l);
        if(mono>0.){ // two inks on paper: black by luminance, vermilion wherever the picture was already red
          float g=luma(c), red=smoothstep(.10,.26,c.r-max(c.g,c.b)*1.12)*smoothstep(.10,.30,c.r); vec3 p=mix(vec3(.045,.040,.048),vec3(.945,.905,.815),smoothstep(.26,.60,g)); p=mix(p,vec3(.70,.045,.05),red); c=mix(c,p,mono); }
        float n=h(gl_FragCoord.xy+fract(time*7.13)*517.)-.5; c += n*grain*(1.1-l);
        c = mix(c,vec3(1.),0.)+flash;
        float bar=bars*.5*max(0.,1.-aspect/2.39)*1.; if(vUv.y<bar||vUv.y>1.-bar) c=vec3(0.);
        c*=1.-fade; gl_FragColor=vec4(c,1.); }`, { t: null, b: null, exposure: 1, bloom: .6, vignette: .8, grain: .04, sat: 1, contrast: 1, lift: 0, bars: 0, fade: 0, time: 0, ca: 0, aspect: 1.78, mono: 0, ink: 0, tint: new THREE.Color(1, 1, 1), flash: new THREE.Color(0, 0, 0) })
    this.setQuality(quality)
  }
  setQuality(q) { this.qname = q; this.q = QUALITY[q]; this.size(this.w || 1280, this.h || 720, this.dpr || 1, true) }
  size(w, h, dpr = 1, force) {
    if (!force && w === this.w && h === this.h && dpr === this.dpr) return
    this.w = w; this.h = h; this.dpr = dpr
    const r = this.renderer; r.setPixelRatio(1)
    const s = Math.min(dpr, 2) * this.q.scale * (this.dyn || 1), W = Math.max(2, Math.round(w * s)), H = Math.max(2, Math.round(h * s))
    r.setSize(W, H, false); this.W = W; this.H = H
    this.dispose()
    const opt = { type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false }
    this.hdr = new THREE.WebGLRenderTarget(W, H, { ...opt, samples: this.q.msaa, depthBuffer: true })
    this.hdr.depthTexture = new THREE.DepthTexture(W, H, THREE.UnsignedIntType)
    this.blur = new THREE.WebGLRenderTarget(W, H, { ...opt, depthBuffer: false })
    this.prev = new THREE.WebGLRenderTarget(W >> 1, H >> 1, { ...opt, depthBuffer: false })   // last frame, half size: what water refracts
    this.mips = []; this.ups = []
    let a = W >> 1, b = H >> 1
    for (let i = 0; i < this.q.bloom && a > 4 && b > 4; i++) { this.mips.push(new THREE.WebGLRenderTarget(a, b, { ...opt, depthBuffer: false })); this.ups.push(new THREE.WebGLRenderTarget(a, b, { ...opt, depthBuffer: false })); a >>= 1; b >>= 1 }
  }
  dispose() { for (const t of [this.hdr, this.blur, this.prev, ...(this.mips || []), ...(this.ups || [])]) { t?.depthTexture?.dispose(); t?.dispose() } }
  render(scene, camera, time) {
    const r = this.renderer, L = this.look, asp = this.W / this.H
    r.info.reset()
    r.setRenderTarget(this.hdr); r.clear(); r.render(scene, camera)
    this.sceneInfo = { calls: r.info.render.calls, triangles: r.info.render.triangles }
    let src = this.hdr.texture
    if (L.dof > .001 && this.q.dof) {
      Object.assign(this.coc.u.t, { value: src }); this.coc.u.d.value = this.hdr.depthTexture
      this.coc.u.near.value = camera.near; this.coc.u.far.value = camera.far; this.coc.u.focus.value = L.focus; this.coc.u.range.value = L.range; this.coc.u.amt.value = L.dof; this.coc.u.aspect.value = asp
      this.coc.draw(r, this.blur, this.cam); src = this.blur.texture
    }
    let t = src
    this.mips.forEach((m, i) => { const w = i ? this.mips[i - 1].width : this.W, h = i ? this.mips[i - 1].height : this.H; this.down.u.t.value = t; this.down.u.px.value.set(1 / w, 1 / h); this.down.u.first.value = i ? 0 : 1; this.down.draw(r, m, this.cam); t = m.texture })
    for (let i = this.mips.length - 2; i >= 0; i--) { this.up.u.t.value = i === this.mips.length - 2 ? this.mips[i + 1].texture : this.ups[i + 1].texture; this.up.u.base.value = this.mips[i].texture; this.up.u.px.value.set(1 / this.mips[i + 1].width, 1 / this.mips[i + 1].height); this.up.draw(r, this.ups[i], this.cam) }
    const u = this.grade.u
    u.t.value = src; u.b.value = this.ups[0].texture
    for (const k of ['exposure', 'vignette', 'grain', 'sat', 'contrast', 'lift', 'bars', 'fade', 'ca', 'mono', 'ink']) u[k].value = L[k]
    u.bloom.value = L.bloom * .28; u.time.value = time % 60; u.aspect.value = asp; u.tint.value.copy(L.tint); u.flash.value.copy(L.flash)
    this.grade.draw(r, null, this.cam)
    // keep a small copy for refraction next frame
    this.copy ||= new Pass('varying vec2 vUv; uniform sampler2D t; void main(){ gl_FragColor=texture2D(t,vUv); }', { t: null })
    this.copy.u.t.value = src; this.copy.draw(r, this.prev, this.cam); r.setRenderTarget(null)
  }
}
