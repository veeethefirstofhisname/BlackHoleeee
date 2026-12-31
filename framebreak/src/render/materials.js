// Fighter surface shading on top of three's standard model: tiling micro-detail chosen per vertex, soft skin terminator,
// cloth fuzz, impact dents, and one special behaviour per medium (clay boil, ink skip, armour glow, water phase).
import * as THREE from 'three'

export const shared = {
  detail: { value: null }, time: { value: 0 }, boil: { value: 0 }, prev: { value: null }, res: { value: new THREE.Vector2(1, 1) }, env: { value: null }, calm: { value: 1 }          // calm: 1 full flashes, 0.2 reduced
}
export async function loadDetail(url) {
  const img = await createImageBitmap(await (await fetch(url)).blob())
  const n = img.width, layers = img.height / n, c = document.createElement('canvas'); c.width = n; c.height = img.height
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0)
  const t = new THREE.DataArrayTexture(new Uint8Array(g.getImageData(0, 0, n, img.height).data.buffer), n, n, layers)
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true
  shared.detail.value = t
  return t
}
// repeats per metre and strength for: none weave linen leather metal skin hair clay silk rubber
const SCALE = [1, 11, 8, 5.5, 3.2, 16, 9, 11, 7, 6], POWER = [0, .55, .62, .50, .30, .34, .55, .50, .30, .35]

const HEAD_V = `
  attribute float _detail; attribute float _over; attribute float _ink; varying float vSteel; varying float vDet; varying vec2 vFab; varying vec3 vRest; varying vec3 vW;
  uniform vec4 uHit[2]; uniform vec4 uHitDir[2]; uniform float uSquash; uniform float uPhase; uniform float time;
`
const BODY_V = `
  vDet=_detail; vFab=uv1; vRest=position; vSteel=1.-step(.5,_ink);
  {
    mat3 mR=mat3(modelMatrix); vec3 w=(modelMatrix*vec4(transformed,1.)).xyz;
    // dents: push the surface away from the blow, bulge a ring around it so volume is roughly kept
    for(int i=0;i<2;i++){ float k=uHit[i].w; if(abs(k)>.0005){ vec3 d=w-uHit[i].xyz; float r=uHitDir[i].w; float q=dot(d,d)/(r*r); w += uHitDir[i].xyz*k*exp(-q*2.2) + normalize(d+1e-4)*k*.55*q*exp(-q*1.6); } }
    if(uPhase>.001){ float n=sin(w.y*13.+time*9.)*cos(w.x*11.-time*7.)+sin(w.z*17.+time*11.); w += normal*0. + vec3(sin(w.y*22.+time*14.),0.,cos(w.y*19.-time*12.))*.018*uPhase + normalize(vec3(0.,-1.,0.))*uPhase*uPhase*.10*(.5+.5*n)*smoothstep(0.,1.5,w.y); }
    vW=w; transformed=transpose(mR)*(w-modelMatrix[3].xyz);
  }
`
const HEAD_F = `
  varying float vSteel; varying float vDet; varying vec2 vFab; varying vec3 vRest; varying vec3 vW;
  uniform sampler2DArray uDetail; uniform float uBoil, uDetailAmt, uPhase, uGrime, uSkip, uGlow, uWet, time; uniform vec3 uTint; uniform vec4 uFlash; uniform sampler2D uPrev; uniform vec2 uRes; uniform float uMedium;
  float hsh(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
  float vns(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(hsh(i),hsh(i+vec2(1.,0.)),f.x),mix(hsh(i+vec2(0.,1.)),hsh(i+vec2(1.,1.)),f.x),f.y); }
  vec4 dtl;
`
const DETAIL = `
  {
    int id=int(vDet+.5); const float S[10]=float[10](${SCALE.map(v => v.toFixed(2)).join(',')}); const float P[10]=float[10](${POWER.map(v => v.toFixed(2)).join(',')});
    float fadeD=1.-smoothstep(3.,11.,length(vViewPosition));
    dtl=texture(uDetail,vec3(vFab*S[id],float(id)));
    vec2 dn=(dtl.xy*2.-1.)*P[id]*(id==4?mix(.22,1.,metalnessFactor):1.);
    #ifdef CLAY
      // thumbprints that shift a hair on every exposure, the way a hand-moved puppet shimmers
      vec2 bo=vec2(hsh(vec2(uBoil,1.7)),hsh(vec2(uBoil,9.2)))*.05;
      vec4 fp=texture(uDetail,vec3(vRest.xy*3.4+vRest.zx*2.1+bo,7.)); dn+=(fp.xy*2.-1.)*.42; dtl.b=mix(dtl.b,fp.b,.35);
    #endif
    dn*=uDetailAmt*mix(.15,1.,fadeD);
    vec3 tx=dFdx(-vViewPosition), ty=dFdy(-vViewPosition); vec2 ux=dFdx(vFab), uy=dFdy(vFab);
    float det=ux.x*uy.y-ux.y*uy.x; if(abs(det)>1e-14 && id>0){ vec3 T=normalize(tx*uy.y-ty*ux.y)*sign(det), B=normalize(ty*ux.x-tx*uy.x)*sign(det); normal=normalize(normal+T*dn.x+B*dn.y); }
  }
`
/** kind: skin | cloth | gear | hair | eye. medium: clay | ink | steel | water */
export function dress(mat, kind, medium, per) {
  const m = mat.isMeshPhysicalMaterial ? mat : mat.clone()
  m.defines = { ...(m.defines || {}), USE_UV1: '' }
  if (medium === 'clay' && (kind === 'skin' || kind === 'cloth')) m.defines.CLAY = ''
  m.envMapIntensity = kind === 'eye' ? 1.4 : kind === 'gear' ? 1.25 : .95
  if (kind === 'hair') { m.side = THREE.DoubleSide; m.roughness = 1 }
  const U = { ...per, uDetail: shared.detail, uBoil: shared.boil, time: shared.time, uPrev: shared.prev, uRes: shared.res, uMedium: { value: ['clay', 'ink', 'steel', 'water'].indexOf(medium) }, uDetailAmt: { value: kind === 'eye' ? 0 : 1 } }
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, U)
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + HEAD_V).replace('#include <project_vertex>', BODY_V + '\n#include <project_vertex>\n if(abs(_over)>.01){ vec4 q=mvPosition; q.z+=_over*.055; vec4 c=projectionMatrix*q; gl_Position.z=c.z/c.w*gl_Position.w; }')
    let f = s.fragmentShader.replace('#include <common>', '#include <common>\n' + HEAD_F)
    f = f.replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + DETAIL)
    f = f.replace('#include <map_fragment>', `#include <map_fragment>
      ${kind === 'skin' || kind === 'eye' ? '' : 'diffuseColor.rgb*=uTint;'}
      ${kind === 'eye' ? '' : `{ // wear: soft scuffs at three scales, each turned to its own angle so no weave shows through
        vec3 q=vRest+.05*vec3(vns(vRest.zy*6.3),vns(vRest.xz*5.1),vns(vRest.yx*5.7)); vec2 a=mat2(.80,.60,-.60,.80)*(q.xy+q.zz*.61), b=mat2(.33,.94,-.94,.33)*(q.zy+q.xx*.47), d=mat2(.96,.27,-.27,.96)*(q.xy-q.zz*.83);
        float g=smoothstep(.60-.12*uGrime,.86-.10*uGrime,vns(a*8.)*.50+vns(b*19.)*.31+vns(d*47.)*.19); diffuseColor.rgb=mix(diffuseColor.rgb,diffuseColor.rgb*vec3(.50,.42,.37)${kind === 'skin' ? '+vec3(.10,.004,.004)' : ''},g*uGrime*.75); }`}`)
    // skin: light wraps past the terminator and comes back red
    if (kind === 'skin') f = f.replace('#include <lights_physical_pars_fragment>', THREE.ShaderChunk.lights_physical_pars_fragment.replace('vec3 irradiance = dotNL * directLight.color;', `
        vec3 hard = dotNL * directLight.color;
        float ndl=dot(geometryNormal, directLight.direction); vec3 wrap=clamp((vec3(ndl)+vec3(.30,.13,.09))/(1.+vec3(.30,.13,.09)),0.,1.); wrap*=wrap*vec3(.65,.8,.85)+vec3(.35,.2,.15);
        vec3 irradiance = mix(wrap, vec3(dotNL), .35) * directLight.color;`).replace('reflectedLight.directSpecular += irradiance * specularBRDF', 'reflectedLight.directSpecular += hard * specularBRDF'))
    // baked occlusion also closes deep places (mouth, collar) to the lamps, which cannot see into them
    if (kind === 'skin' || kind === 'cloth') f = f.replace('#include <aomap_fragment>', '#include <aomap_fragment>\n#ifdef USE_AOMAP\n { float dk=mix(' + (kind === 'skin' ? '.34' : '.45') + ',1.,smoothstep(' + (kind === 'skin' ? '.005,.09' : '.03,.42') + ',ambientOcclusion)); reflectedLight.directDiffuse*=dk; reflectedLight.directSpecular*=dk*dk; reflectedLight.indirectSpecular*=dk; }\n#endif')
    if (kind === 'cloth') f = f.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        { float fz=pow(1.-saturate(dot(geometryNormal,geometryViewDir)),3.2); reflectedLight.indirectDiffuse += material.diffuseColor*fz*(.55+reflectedLight.directDiffuse*1.2); }`)
    if (kind === 'hair') f = f.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        { vec3 q=dFdx(vViewPosition), p=dFdy(vViewPosition); vec2 a=dFdx(vFab), b=dFdy(vFab); vec3 T=normalize(q*b.y-p*a.y+1e-6); float th=dot(T,geometryViewDir); reflectedLight.indirectSpecular += vec3(.10,.10,.11)*pow(max(0.,1.-abs(th-.18)*1.6),18.)*(.4+dtl.b); }`)
    f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor=clamp(roughnessFactor*mix(1.,.58,uWet)+.0,.04,1.);')
    f = f.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance*=uGlow;')
    if (kind === 'gear') f = f.replace('#include <opaque_fragment>', `
      if(vSteel>.5){ vec3 R=inverseTransformDirection(reflect(-normalize(vViewPosition),normalize(normal)),viewMatrix); float box=smoothstep(.10,.42,R.y)*smoothstep(.98,.60,R.y)+.55*smoothstep(-.25,-.05,R.y)*smoothstep(.12,.0,R.y); outgoingLight+=metalnessFactor*vec3(.46,.50,.56)*(.16+box*.85)*(1.-.5*roughnessFactor); }        // a long soft box, so a blade never reads as a black stick in a dark room
      #include <opaque_fragment>`)
    f = f.replace('#include <opaque_fragment>', `
      outgoingLight += uFlash.rgb*uFlash.a*(.06+.94*pow(1.-saturate(dot(normal,normalize(vViewPosition))),2.2));
      if(uSkip>.001){ // ink skip: the figure is only a few wet strokes for these frames
        float st=vns(vec2(vW.y*70.+uBoil*3.,dot(vW.xz,vec2(9.,7.))))*.7+vns(vW.xy*18.)*.4; if(st<uSkip*1.05) discard; outgoingLight=mix(outgoingLight,vec3(.012,.010,.013),smoothstep(0.,.5,uSkip)); }
      if(uPhase>.001){ // water phase: bend the room through the body
        vec3 N=normalize(normal), V=normalize(vViewPosition); float fr=pow(1.-saturate(dot(N,V)),2.6);
        vec2 uv=gl_FragCoord.xy/uRes+N.xy*.075; vec3 bg=texture2D(uPrev,uv).rgb; vec3 wc=bg*vec3(.46,.80,.92)+vec3(.01,.07,.10)+vec3(.55,.85,.95)*fr*.9+pow(saturate(dot(reflect(-V,N),normalize(vec3(-.4,.8,.45)))),60.)*2.2;
        outgoingLight=mix(outgoingLight,wc,smoothstep(0.,.55,uPhase)); }
      #include <opaque_fragment>`)
    s.fragmentShader = f
  }
  m.customProgramCacheKey = () => kind + '|' + (m.defines.CLAY !== undefined) + '|fb9'
  return m
}

export function fighterUniforms() {
  return {
    uHit: { value: [new THREE.Vector4(0, 0, 0, 0), new THREE.Vector4(0, 0, 0, 0)] }, uHitDir: { value: [new THREE.Vector4(0, 0, 0, .2), new THREE.Vector4(0, 0, 0, .2)] },
    uSquash: { value: 0 }, uPhase: { value: 0 }, uGrime: { value: 0 }, uSkip: { value: 0 }, uGlow: { value: 1 }, uWet: { value: 0 }, uTint: { value: new THREE.Color(1, 1, 1) }, uFlash: { value: new THREE.Vector4(1, 1, 1, 0) }
  }
}

/** Uneven brush outline drawn as an inflated back-face hull. */
export function inkHull(per, width = .0058) {
  const m = new THREE.MeshBasicMaterial({ color: '#060507', side: THREE.BackSide, toneMapped: false })
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, per, { uBoil: shared.boil, uWidth: { value: width } })
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>
      attribute float _ink, _over; uniform float uBoil, uWidth, uSkip; uniform vec4 uHit[2]; uniform vec4 uHitDir[2];
      float hx(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }`)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n vec3 nn=normal;')
      .replace('#include <skinnormal_vertex>', '')
      .replace('#include <project_vertex>', `
        #ifdef USE_SKINNING
          mat4 sm=mat4(0.); sm+=skinWeight.x*boneMatX; sm+=skinWeight.y*boneMatY; sm+=skinWeight.z*boneMatZ; sm+=skinWeight.w*boneMatW; sm=bindMatrixInverse*sm*bindMatrix; nn=mat3(sm)*nn;
        #endif
        float v=hx(floor(position*13.)+floor(uBoil)); float w=uWidth*_ink*(.35+1.3*v*v)*(1.+uSkip*2.); 
        { vec3 W=(modelMatrix*vec4(transformed,1.)).xyz; for(int i=0;i<2;i++){ float k=uHit[i].w; vec3 d=W-uHit[i].xyz; float r=uHitDir[i].w; float q=dot(d,d)/(r*r); W+=uHitDir[i].xyz*k*exp(-q*2.2)+normalize(d+1e-4)*k*.55*q*exp(-q*1.6);} transformed=transpose(mat3(modelMatrix))*(W-modelMatrix[3].xyz); }
        float dist=length((modelViewMatrix*vec4(transformed,1.)).xyz); transformed+=normalize(nn)*w*clamp(dist*.22,.35,1.8);
        #include <project_vertex>
        if(_over<-.01){ vec4 q=mvPosition; q.z+=_over*.055; vec4 c=projectionMatrix*q; gl_Position.z=c.z/c.w*gl_Position.w; }          // what is worn underneath takes its outline along`)
  }
  m.customProgramCacheKey = () => 'inkhull5'
  return m
}
