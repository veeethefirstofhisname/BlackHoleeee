"""washing on the lines: shirts, towels, jeans and sheets, cut flat, pegged to the rope and draped by the cloth simulation -> replaces pr_washing_0 and pr_washing_1 in lib/props.blend. run after b_props.py. args: [test]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
from geo import Kit
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
import time
g=np.random.default_rng(7); L=5.4; sag=lambda x:1.93-.10*(1-(2*x/L)**2); S_=lambda *p:[*p,*[(-x,z) for x,z in p[::-1] if abs(x)>1e-6]]
CUT=dict(                                                                             # outlines in metres, 0 is the rope; where the pegs sit; how much closer they sit than the cloth is wide; stiffness
 sheet=([(-.74,0),(-.74,-1.34),(.74,-1.34),(.74,0)],(-.73,-.37,0,.37,.73),.945,'cotton'), sheet2=([(-.68,0),(-.68,-1.22),(.68,-1.22),(.68,0)],(-.67,-.24,.22,.67),.93,'cotton'),
 towel=([(-.25,0),(-.25,-.92),(.25,-.92),(.25,0)],(-.235,.235),.93,'terry'), tea=([(-.24,0),(-.24,-.64),(.24,-.64),(.24,0)],(-.23,.23),.94,'cotton'), pillow=([(-.32,0),(-.32,-.60),(.32,-.60),(.32,0)],(-.30,0,.30),.95,'cotton'),
 shirt=(S_((-.255,0),(-.262,-.22),(-.265,-.43),(-.40,-.50),(-.47,-.545),(-.455,-.665),(-.30,-.685),(-.10,-.725),(-.075,-.690),(-.045,-.668),(0,-.660)),(-.22,.22),.90,'jersey'),
 small=(S_((-.185,0),(-.19,-.30),(-.29,-.355),(-.33,-.38),(-.32,-.47),(-.20,-.485),(-.075,-.51),(-.05,-.480),(0,-.470)),(-.155,.155),.90,'jersey'),
 jeans=(S_((-.200,0),(-.222,-.10),(-.236,-.24),(-.226,-.55),(-.212,-1.00),(-.052,-1.00),(-.030,-.60),(-.012,-.32),(0,-.285)),(-.17,.17),.94,'denim'),
 sock=([(-.045,0),(-.048,-.20),(-.050,-.27),(.09,-.33),(.125,-.300),(.115,-.255),(.047,-.205),(.045,0)],(0,),1.,'jersey'))
STIFF=dict(cotton=(.28,14,.35),terry=(.42,18,1.4),jersey=(.20,8,.22),denim=(.48,38,7.))
COL=dict(linen=[(.56,.53,.46)],sky=[(.20,.36,.52)],rust=[(.35,.135,.068)],sage=[(.23,.29,.19)],navy=[(.028,.050,.12)],melange=[(.27,.28,.30)],mustard=[(.48,.31,.065)],rose=[(.46,.20,.20)],denim=[(.050,.095,.18)],denim2=[(.022,.036,.072)],stripe=[(.60,.59,.56),(.085,.20,.42)],check=[(.60,.57,.53),(.42,.045,.038)],green=[(.075,.19,.12)],white=[(.62,.62,.60)])
LINES=[                                                                               # one list for each rope, the first one is nearest to the street: piece, colour, gap before it
 [[('shirt','navy',.06),('shirt','rust',.08),('small','mustard',.10),('small','sky',.06),('tea','check',.12),('sock','melange',.10),('sock','melange',.03),('sock','rust',.05),('sock','rust',.03),('towel','sage',.10)],
  [('sheet','stripe',.22),('jeans','denim',.16),('jeans','denim2',.10),('sheet2','linen',.14),('towel','rust',.12)],
  [('towel','sky',.20),('towel','rose',.06),('sheet','sky',.18),('pillow','linen',.12),('pillow','linen',.08),('jeans','denim',.16)]],
 [[('towel','rose',.12),('towel','sky',.06),('shirt','white',.12),('shirt','green',.10),('small','rust',.12),('small','navy',.08),('jeans','denim',.16),('sock','navy',.12),('sock','navy',.04)],
  [('sheet2','sky',.25),('sheet','check',.14),('pillow','stripe',.14),('pillow','stripe',.06),('towel','mustard',.12)],
  [('jeans','denim2',.22),('sheet','linen',.16),('sheet2','stripe',.12),('shirt','melange',.14)]]]
def fabric(n):
    m,t=material('p_fab_'+n); u=t('UVMap').outputs[0]; x=t('SeparateXYZ',{0:u}).outputs; c=COL[n]; b=(*c[0],1); P=OBJ(t)
    if n=='stripe': b=t.mix(t.ramp(t.math('FRACT',t.math('MULTIPLY',x[0],8.),0),[(0,0),(.62,0),(.64,1),(.98,1),(1,0)]),c[0],c[1])
    if n=='check': f=lambda q:t.ramp(t.math('FRACT',t.math('MULTIPLY',q,11.),0),[(0,0),(.48,0),(.52,1),(1,1)]); b=t.mix(t.math('MULTIPLY',f(x[0]),.55),t.mix(t.math('MULTIPLY',f(x[1]),.55),c[0],c[1]),c[1])
    if 'denim' in n: w=noise(t,u,7.,4.); b=t.mix(t.ramp(w,[(.35,0),(.7,1)]),tuple(v*.72 for v in c[0]),tuple(v*1.45 for v in c[0]))
    if n=='melange': b=t.mix(t.ramp(noise(t,u,160.,2.),[(.35,0),(.65,1)]),tuple(v*.75 for v in c[0]),tuple(v*1.25 for v in c[0]))
    h=t.math('ADD',noise(t,u,9.,3.,.6),t.math('MULTIPLY',noise(t,u,34.,3.),.35)); N=t('Bump',{'Height':h,'Strength':.55,'Distance':.012}).outputs[0]
    d=t('BsdfPrincipled',{'Base Color':b,'Roughness':.88,'Specular IOR Level':.22,'Sheen Weight':.25,'Sheen Roughness':.5,'Normal':N}); t.surf(t('MixShader',{0:.06 if 'denim' in n else .26,1:d,2:t('BsdfTranslucent',{'Color':b,'Normal':N})})); return m
def flat(kind):
    """the piece cut out flat, as triangles"""
    P,pegs,_,_=CUT[kind]; P=np.array(P,float); st=.030 if 'sheet' in kind else .024 if kind!='sock' else .016; E=[]
    for a,b in zip(P,np.roll(P,-1,0)): n=max(1,int(np.hypot(*(b-a))/st+.5)); E+=[a+(b-a)*k/n for k in range(n)]
    E=np.array(E); lo,hi=P.min(0),P.max(0); X,Z=np.meshgrid(np.arange(lo[0]+st*.5,hi[0],st),np.arange(lo[1]+st*.5,hi[1],st)); X=X+(np.arange(X.shape[0])%2)[:,None]*st*.5; Q=np.c_[X.ravel(),Z.ravel()]
    a,b=E,np.roll(E,-1,0); cr=((a[None,:,1]>Q[:,None,1])!=(b[None,:,1]>Q[:,None,1]))&(Q[:,None,0]<(b[None,:,0]-a[None,:,0])*(Q[:,None,1]-a[None,:,1])/np.where(np.abs(b[None,:,1]-a[None,:,1])<1e-9,1e-9,b[None,:,1]-a[None,:,1])+a[None,:,0]); d=np.hypot(Q[:,None,0]-E[None,:,0],Q[:,None,1]-E[None,:,1]).min(1); Q=Q[(cr.sum(1)%2==1)&(d>st*.55)]
    pg=np.array([[x,0.] for x in pegs]); far=lambda A:A[np.hypot(A[:,None,0]-pg[None,:,0],A[:,None,1]-pg[None,:,1]).min(1)>st*.45]; n=len(E); V=np.r_[E,far(Q)]
    v,_,f,_,_,_=delaunay_2d_cdt([Vector(p) for p in V],[(i,(i+1)%n) for i in range(n)],[list(range(n))],1,1e-6); return np.array([(p.x,p.y) for p in v]),[tuple(q) for q in f]
def main(test):
    sc=bpy.context.scene; T=time.time(); jobs=[]
    for n,lines in enumerate(LINES):
        for r,line in enumerate(lines):
            y=(-.5,0.,.5)[r]; a=-L/2+.06
            for i,(kind,col,gap) in enumerate(line):
                P,pegs,cl,st=CUT[kind]; V,F=flat(kind); T_=V[:,1]>-.05; w0,w1=V[T_,0].min(),V[T_,0].max(); a+=gap+(.10 if kind in('shirt','small') else 0);          # sleeves hang down and need a little room
                x0=a-w0*cl; a=x0+w1*cl+(.10 if kind in('shirt','small') else 0)
                assert a<L/2-.02,(n,r,kind,a)
                me=bpy.data.meshes.new('cloth'); me.from_pydata([(x,0,z) for x,z in V],[],F); uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',np.array([V[l.vertex_index] for l in me.loops],np.float32).ravel()); o=bpy.data.objects.new(f'w{n}_{r}_{i}',me); sc.collection.objects.link(o)
                o.shape_key_add(name='flat'); k=o.shape_key_add(name='start'); nf=max(1,len(pegs)-1)*(2 if 'sheet' in kind else 1); wl=(w1-w0)*cl/nf; A=2*np.sqrt(1/cl-1)/(2*np.pi/wl) if cl<1 else 0; X=x0+V[:,0]*cl; ph=g.uniform(0,6.28)
                Y=y+A*np.sin((X-x0-w0*cl)/wl*2*np.pi+(0 if nf>1 else 0))*np.clip(-V[:,1]/.10,0,1)+g.normal(0,.0015,len(X)); Z=sag(X)-.012+V[:,1]; k.data.foreach_set('co',np.c_[X,Y,Z].astype(np.float32).ravel()); k.value=1.; o.active_shape_key_index=1
                q=o.vertex_groups.new(name='pin'); pin=[int(j) for p in pegs for j in np.flatnonzero((np.abs(V[:,0]-p)<.016)&(V[:,1]>-.030))]; pin=pin or [int(np.argmin(np.hypot(V[:,0],V[:,1])))]; q.add(pin,1.,'REPLACE')
                m=o.modifiers.new('cloth','CLOTH'); s=m.settings; ms_,ten,ben=STIFF[st]; s.quality=7; s.mass=ms_; s.air_damping=1.6; s.tension_stiffness=s.compression_stiffness=ten; s.shear_stiffness=ten*.6; s.bending_stiffness=ben; s.tension_damping=s.compression_damping=5; s.shear_damping=5; s.bending_damping=.5; s.vertex_group_mass='pin'; s.rest_shape_key=o.data.shape_keys.key_blocks['flat']; m.collision_settings.use_collision=False; m.collision_settings.use_self_collision=False; m.point_cache.frame_start=1; m.point_cache.frame_end=120
                jobs.append((o,n,r,i,kind,col,[(x0+p*cl,y) for p in pegs]))
    ph=g.uniform(0,6.28,4)
    for f in range(1,97):
        w=np.clip((74-f)/40,0,1); sc.gravity=(.7*np.sin(f*.13+ph[0])*w+.15,1.1+1.5*np.sin(f*.17+ph[1])*w,-9.81); sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); print('cloth',len(jobs),'pieces',round(time.time()-T,1),'s')
    steel=bpy.data.materials.get('p_steel') or plain('p_steel',(.42,.43,.44),.35,1.); rope=plain('p_rope',(.50,.49,.45),.6); wood=plain('p_pegwood',(.42,.29,.16),.7,var=.2); pr,pb=plain('p_pegred',(.42,.03,.025),.4),plain('p_pegblue',(.03,.12,.36),.4); FB={}
    for n in range(2):
        old=bpy.data.collections.get(f'pr_washing_{n}')
        if old: [bpy.data.objects.remove(o,do_unlink=True) for o in list(old.objects)]
        c=old or bpy.data.collections.new(f'pr_washing_{n}')
        if not old: sc.collection.children.link(c)
        K=Kit(); x=np.linspace(-L/2,L/2,61)
        for s in(-1,1): K.cyl((s*L/2,0,-.3),(s*L/2,0,1.95),.028,14,m=0); K.cyl((s*L/2,-.55,1.92),(s*L/2,.55,1.92),.018,10,m=0)
        for y in(-.5,0.,.5): K.tube(np.stack([x,np.full(61,y),sag(x)],-1),.0035,6,m=1)
        for o,n_,r,i,kind,col,pg in jobs:
            if n_!=n: continue
            h=int(g.choice([2,2,2,3,4]))
            for x_,y in pg:
                z=sag(x_); t=g.normal(0,.10)
                for s in(-1,1): K.box((x_+.004*t,y+s*.0075,z+.004),(.011,.0075,.078),None,.0015,h,g.random())
        kitmesh(f'washing_{n}',K.arrays(),[steel,rope,wood,pr,pb],c)
    for o,n,r,i,kind,col,pg in jobs:
        e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,depsgraph=dg); v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); y=(-.5,0.,.5)[r]; dz=np.clip(sag(v[:,0])-v[:,2],0,2); v[:,1]+=g.uniform(-.03,.05)*dz**1.3; me.vertices.foreach_set('co',v.ravel()); me.shade_smooth()
        if col not in FB: FB[col]=fabric(col)
        me.materials.clear(); me.materials.append(FB[col]); k=len([1 for q in bpy.data.collections[f'pr_washing_{n}'].objects if q.name.startswith('washing')])-1; q=bpy.data.objects.new(f'washing_{n}_{k}',me); q['cloth']=k; bpy.data.collections[f'pr_washing_{n}'].objects.link(q); print(n,r,kind,col,'x',np.round(v[:,0].min(),2),np.round(v[:,0].max(),2),'swing',np.round(np.abs(v[:,1]-y).max(),3),'drop',np.round(sag(0)-v[:,2].min(),2),len(v))
    for o,*_ in jobs: bpy.data.objects.remove(o,do_unlink=True)
    sc.gravity=(0,0,-9.81); sc.frame_set(1)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; bpy.ops.wm.open_mainfile(filepath=ROOT+'lib/props.blend'); main('test' in a); bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=ROOT+('out/z_wash.blend' if 'test' in a else 'lib/props.blend')); print('SAVED'); sys.stdout.flush()
