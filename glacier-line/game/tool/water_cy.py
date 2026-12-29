"""the moving water of the game (water_hl.py) as Blender materials, for pictures of one moment: the same patterns, colours and layers"""
import bpy,sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py'); from lib import *
PIC=ROOT+'game/packed/'; NOW=3.
def img(t,n,vec,alpha=False):
    q=t('TexImage'); q.image=bpy.data.images.load(PIC+n,check_existing=True); q.image.colorspace_settings.name='Non-Color'; q.image.alpha_mode='CHANNEL_PACKED'; t.t.links.new(vec,q.inputs[0]); s=t('SeparateColor',{0:q.outputs[0]}); return s.outputs[0],s.outputs[1],s.outputs[2],q.outputs[1]
class Calc:
    """short sums with nodes"""
    def __init__(s,t): s.t=t
    def __getattr__(s,k): return lambda *a:s.t.math(k.upper(),*a)
    def sat(s,a): return s.t.math('ADD',a,0.,clamp=True)
    def lerp(s,a,b,w): return s.t.math('ADD',s.t.math('MULTIPLY',a,s.t.math('SUBTRACT',1.,w)),s.t.math('MULTIPLY',b,w))
    def sst(s,a,b,x): n=s.t('MapRange',{0:x,1:a,2:b,3:0.,4:1.},interpolation_type='SMOOTHSTEP'); return n.outputs[0]
def uv(t,x,y): return t('CombineXYZ',{0:x,1:y}).outputs[0]
def look_down(t,T,body,nrm,rough):
    """light that goes through the surface to the ground and back, plus the colour of the water itself; shadows of the surface let the sun in"""
    fr=t('Fresnel',{'IOR':1.333,'Normal':nrm}); lp=t('LightPath'); free=t.math('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']); r=t('MixShader',{0:free,1:t('BsdfRefraction',{'Color':T,'Roughness':0.,'IOR':1.333,'Normal':nrm}),2:t('BsdfTransparent',{'Color':T})}); inside=t('AddShader',{0:r,1:t('BsdfDiffuse',{'Color':body})}); return t('MixShader',{0:t.math('MULTIPLY',fr,t.math('SUBTRACT',1.,free)),1:inside,2:t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':rough,'Normal':nrm})})
def stream(shore=False):
    m,t=material('stream_game'); c=Calc(t); at=lambda n:t('Attribute',attribute_name=n).outputs['Fac']; U=t('SeparateXYZ',{0:t('UVMap',uv_map='UVMap').outputs[0]}); qx,qy=U.outputs[0],U.outputs[1]; foam,dep,spd,lake=at('foam'),at('dep'),at('spd'),at('lake'); life=1.15
    go=c.add(NOW/life,c.multiply(img(t,'water_foam.png',uv(t,c.divide(qx,32.),c.divide(qy,-32.)))[3],1.7)); p0=c.fract(go); p1=c.fract(c.add(go,.5)); w1=c.absolute(c.subtract(c.multiply(p0,2.),1.)); w0=c.subtract(1.,w1); a0x=c.subtract(qx,c.multiply(c.multiply(spd,life),c.subtract(p0,.5))); a1x=c.add(c.subtract(qx,c.multiply(c.multiply(spd,life),c.subtract(p1,.5))),3.37); a0y=qy; a1y=c.add(qy,1.91)
    P=lambda n,x,y,k,o=0.:img(t,n,uv(t,c.add(c.multiply(x,k[0]/6.4),o),c.multiply(c.add(c.multiply(y,k[1]/6.4),o),-1.))); ka,kb=(.6,1.),(2.1,2.7); fa,fb=P('water_foam.png',a0x,a0y,ka),P('water_foam.png',a1x,a1y,ka); fc,fd=P('water_foam.png',a0x,a0y,kb,.37),P('water_foam.png',a1x,a1y,kb,.37); ra,rb=P('water_relief.png',a0x,a0y,ka),P('water_relief.png',a1x,a1y,ka); rc,rd=P('water_relief.png',a0x,a0y,kb,.37),P('water_relief.png',a1x,a1y,kb,.37)
    cov=c.sat(c.add(c.subtract(c.multiply(foam,1.10),.09),c.multiply(c.multiply(c.sst(.10,.02,dep),.16),c.sat(c.multiply(spd,.8))))); k=c.subtract(1.,cov); so=.085; r0=c.add(c.multiply(fa[0],.66),c.multiply(fc[0],.34)); r1=c.add(c.multiply(fb[0],.66),c.multiply(fd[0],.34)); st=lambda r:c.sat(c.divide(c.add(c.subtract(r,k),so),2*so)); F=c.add(c.multiply(st(r0),w0),c.multiply(st(r1),w1)); F=c.multiply(c.sat(c.divide(c.subtract(F,.10),.75)),c.sat(c.multiply(cov,14.)))
    mixw=lambda a,b:c.add(c.multiply(a,w0),c.multiply(b,w1)); bub=mixw(c.add(c.multiply(fa[1],.45),c.multiply(fc[1],.55)),c.add(c.multiply(fb[1],.45),c.multiply(fd[1],.55))); mx=c.inverse_sqrt(c.add(c.multiply(w0,w0),c.multiply(w1,w1))); h=lambda a:c.subtract(a,.5)
    def slope(i,j,s): u=c.multiply(mixw(h(ra[i]),h(rb[i])),.6 if j==0 else 1.); v=c.multiply(c.multiply(mixw(h(rc[i]),h(rd[i])),.8 if j==0 else 1.),s); return c.multiply(c.multiply(c.add(u,v),3.),mx)
    amp=c.multiply(c.lerp(.09,.62,c.sat(c.add(c.multiply(spd,.20),c.multiply(foam,.75)))),c.sat(c.add(c.multiply(dep,7.),.12))); kf=c.multiply(amp,c.subtract(1.,c.multiply(F,.45))); sl=[c.add(c.multiply(slope(2+j,j,.6),kf),c.multiply(c.multiply(slope(j,j,.8),F),.9)) for j in(0,1)]
    ln=c.inverse_sqrt(c.add(1.,c.add(c.multiply(sl[0],sl[0]),c.multiply(sl[1],sl[1])))); nm=t('NormalMap',{'Strength':1.,'Color':t('CombineColor',{0:c.subtract(.5,c.multiply(c.multiply(sl[0],ln),.5)),1:c.subtract(.5,c.multiply(c.multiply(sl[1],ln),.5)),2:c.add(.5,c.multiply(ln,.5))}).outputs[0]},uv_map='UVMap').outputs[0]
    air=c.sat(c.subtract(c.multiply(foam,1.3),.12)); S=[c.add(c.lerp(a,b,lake),c.multiply(air,d)) for a,b,d in zip((.014,.060,.052),(.010,.095,.100),(.55,.72,.72))]; A=[c.lerp(a,b,lake) for a,b in zip((.40,.120,.135),(.50,.190,.175))]; path=c.multiply(dep,2.25); ex=[c.exponent(c.multiply(c.multiply(c.add(a,s_),path),-1.)) for a,s_ in zip(A,S)]; body=[c.multiply(c.divide(s_,c.add(c.add(a,s_),1e-4)),c.multiply(c.subtract(1.,e),.62)) for a,s_,e in zip(A,S,ex)]
    comb=lambda q:t('CombineColor',{0:q[0],1:q[1],2:q[2]}).outputs[0]; wa=look_down(t,comb(ex),comb(body),nm,.05); wh=t.mix(c.sat(c.add(c.multiply(bub,.70),c.multiply(F,.42))),(.36,.46,.47),(.86,.90,.91)); fm=t('BsdfPrincipled',{'Base Color':wh,'Roughness':.62,'Specular IOR Level':.4,'Normal':nm}); t.surf(t('MixShader',{0:c.multiply(F,c.add(.80,c.multiply(bub,.20))),1:wa,2:fm})); return m
def fall():
    m,t=material('fall_game'); c=Calc(t); at=lambda n:t('Attribute',attribute_name=n).outputs['Fac']; U=t('SeparateXYZ',{0:t('UVMap',uv_map='UVMap').outputs[0]}); qx,qy=U.outputs[0],U.outputs[1]; edge,fade,dens,age,op=at('a'),at('sid'),at('tone'),at('edge'),at('wet')
    A=img(t,'water_fall.png',uv(t,c.divide(qx,1.6),c.divide(c.subtract(NOW,qy),1.2))); B=img(t,'water_fall.png',uv(t,c.add(c.divide(qx,.93),.37),c.subtract(c.divide(c.subtract(NOW*.98,qy),1.9),.21))); torn=c.sst(.05,.9,age); pulse=c.add(.45,c.multiply(c.add(A[3],B[3]),.55)); cov=c.sat(c.multiply(c.lerp(.80,c.multiply(c.add(.13,c.multiply(dens,.42)),pulse),torn),c.lerp(1.,edge,c.add(.35,c.multiply(torn,.65))))); r=c.add(c.multiply(A[0],.62),c.multiply(B[0],.38)); so=.09; o=c.sat(c.divide(c.add(c.subtract(r,c.subtract(1.,cov)),so),2*so)); o=c.multiply(c.multiply(o,fade),c.sat(c.multiply(edge,5.)))
    w=c.multiply(c.sat(c.add(.10,c.multiply(c.add(c.multiply(A[1],.55),c.multiply(B[1],.45)),c.add(.55,c.multiply(torn,.55))))),c.lerp(.45,1.,op)); col=t.mix(1,t.mix(w,(.16,.25,.27),(.86,.90,.92)),t.mix(op,(.55,.55,.55),(1,1,1)),'MULTIPLY'); d=t('MixShader',{0:.42,1:t('BsdfPrincipled',{'Base Color':col,'Roughness':t.math('ADD',.18,t.math('MULTIPLY',torn,.37)),'Specular IOR Level':.4}),2:t('BsdfTranslucent',{'Color':col})}); t.surf(t('MixShader',{0:o,1:t('BsdfTransparent'),2:d})); return m
def lake():
    import scene; m=scene.lake_material(); m.name='lake_game'; return m
def mist():
    m,t=material('mist_game'); c=Calc(t); q=t('Attribute',attribute_name='al').outputs['Fac']; a=img(t,'water_puff.png',t('UVMap',uv_map='UVMap').outputs[0]); k=t('Attribute',attribute_name='pick').outputs['Fac']; v=a[0]
    for i in(1,2,3): v=c.lerp(v,a[i],c.greater_than(k,i-.5))
    col=(.86,.90,.93,1); t.surf(t('MixShader',{0:c.multiply(v,q),1:t('BsdfTransparent'),2:t('MixShader',{0:.5,1:t('BsdfDiffuse',{'Color':col}),2:t('BsdfTranslucent',{'Color':col})})})); return m
def make(n): return dict(stream_game=stream,fall_game=fall,lake_game=lake,lake_still=lake,mist_game=mist)[n]()
