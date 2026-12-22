import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
reset()
P=A+'models/fir_tree_01/fir_tree_01.blend'
T1=['main_a','main_c','main_b','tip_d','tip_b','tip_a']
with bpy.data.libraries.load(P) as (a,b): b.objects=[f'fir_tree_01_twig_{t}_LOD1' for t in T1]; b.materials=[m for m in a.materials if m in('fir_tree_01_bark','fir_tree_01_twig')]
TW=[]
for o in b.objects:
    me=o.data; me.calc_loop_triangles(); n=len(me.loop_triangles); lt=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('loops',lt)
    vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co)
    uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].uv.foreach_get('vector',uv)
    TW.append((co.reshape(-1,3),vi[lt].reshape(-1,3),uv.reshape(-1,2)[lt])); print(o.name,n,TW[-1][0].min(0).round(2),TW[-1][0].max(0).round(2))
def leafmat(name,tex=True):
    m,t=material(name); oi=t('ObjectInfo'); at=t('Attribute',attribute_name='tip'); r=oi.outputs['Random']
    if tex:
        I={k:t('TexImage') for k in('diff','alpha','nor_gl','rough')}
        for k,n in I.items(): n.image=bpy.data.images.load(f'{A}models/fir_tree_01/textures/fir_tree_01_twig_{k}_1k.png',check_existing=True); n.image.colorspace_settings.name='sRGB' if k=='diff' else 'Non-Color'
        base=I['diff'].outputs[0]
    else: base=t('RGB').outputs[0]; base.default_value=(.043,.066,.020,1)
    # every tree its own green, new growth at the branch ends lighter and yellower
    g=t.ramp(r,[(0,(.95,1.12,.78)),(.25,(1.25,1.30,.80)),(.5,(1.60,1.52,.76)),(.75,(2.05,1.78,.68)),(.90,(2.60,2.05,.62)),(1,(1.15,1.28,.90))])
    c=t.mix(1,base,g,'MULTIPLY'); tip=t.math('POWER',at.outputs['Fac'],1.6); c=t.mix(t.math('MULTIPLY',tip,.85),c,t.mix(1,c,(1.60,1.50,1.00),'MULTIPLY')); c=t('HueSaturation',{'Saturation':.84,'Value':1.04,'Color':c}).outputs[0]; c=t.mix(1,c,(1.06,1.05,1.20),'MULTIPLY')
    kw={'Base Color':c,'Roughness':.55,'Specular IOR Level':.32}
    if tex: nm=t('NormalMap',{'Color':I['nor_gl'],'Strength':.8}); kw['Normal']=nm
    b=t('BsdfPrincipled',kw); tr=t('BsdfTranslucent',{'Color':t.mix(1,c,(1.05,1.2,.60),'MULTIPLY')}); s=t('MixShader',{0:.36,1:b,2:tr})
    if tex: s=t('MixShader',{0:t.math('GREATER_THAN',I['alpha'],.38),1:t('BsdfTransparent'),2:s})
    t.surf(s); return m
def barkmat():
    m,t=material('bark'); I={k:t('TexImage') for k in('diff','nor_gl')}
    for k,n in I.items(): n.image=bpy.data.images.load(f'{A}models/fir_tree_01/textures/fir_tree_01_bark_{k}_1k.png',check_existing=True); n.image.colorspace_settings.name='sRGB' if k=='diff' else 'Non-Color'
    t.surf(t('BsdfPrincipled',{'Base Color':I['diff'],'Roughness':.9,'Normal':t('NormalMap',{'Color':I['nor_gl']})})); return m
def rot(az,pitch,roll):
    ca,sa,cp,sp,cr,sr=np.cos(az),np.sin(az),np.cos(pitch),np.sin(pitch),np.cos(roll),np.sin(roll)
    Rr=np.array([[cr,0,sr],[0,1,0],[-sr,0,cr]]); Rp=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]]); Ra=np.array([[ca,-sa,0],[sa,ca,0],[0,0,1]]); return Ra@Rp@Rr
def spruce(name,H,W,seed,base=.06,mats=None,solid=False,dens=1.):
    """H height, W crown radius at the bottom"""
    g=np.random.default_rng(seed); V=[];F=[];U=[];Tp=[]; nv=0
    lean=g.normal(0,.012,2); bend=g.uniform(0,6.28)
    def axis(z): s=z/H; return np.array([lean[0]*z+.10*np.sin(bend+s*3)*s,lean[1]*z+.10*np.cos(bend+s*2.6)*s,z])
    def put(k,org,az,pitch,roll,scl,tip):
        nonlocal nv
        c,f,u=TW[k]; sx=scl*np.array([1.0 if g.random()<.5 else -1.0,1,1])
        if solid:
            L=c[:,1].max()*scl; w=(c[:,0].max()-c[:,0].min())*.5*scl
            c=np.array([[0,0,.02],[w*.30,L*.30,.03*L],[-w*.30,L*.30,.03*L],[w*.62,L*.58,-.08*L],[-w*.62,L*.58,-.08*L],[w*.2,L*.72,-.03*L],[-w*.2,L*.72,-.03*L],[0,L,-.10*L]]); f=np.array([[0,1,2],[1,3,5],[2,6,4],[1,5,2],[2,5,6],[5,7,6]]); u=np.zeros((18,2)); sx=np.ones(3)
        p=(c*sx)@rot(az,pitch,roll).T+org; V.append(p); F.append(f+nv); U.append(u.reshape(-1,2)); r=np.clip(c[:,1]*abs(scl)/max(c[:,1].max()*abs(scl),.01),0,1); Tp.append(np.clip(tip*(.25+.75*r),0,1)); nv+=len(p)
    ph=g.uniform(0,6.28,3); z=H*base; k=0
    while z<H*.985:
        s=(z-H*base)/(H*(1-base)); prof=(1-s)**.80*(1-.35*np.exp(-s*11)); L=max(W*prof,.28)*g.uniform(.88,1.1); n=int(round((6 if s<.8 else 5)*dens)); a0=g.uniform(0,6.28)
        pit=np.radians(-26+52*s**1.35)                            # low branches hang, high ones reach up
        for i in range(n):
            az=a0+6.283*i/n+g.normal(0,.13); l=L*g.uniform(.66,1.12)*(1+.20*np.sin(az*2+z*.7+ph[0])*np.sin(z*.55+ph[1])+.12*np.sin(az*3-z*1.3+ph[2])); l=l*(.35 if g.random()<.035 else 1); p=pit+g.normal(0,.10); o=axis(z+g.normal(0,.10)); d=rot(az,p,0)@np.array([0,1,0])
            if l>2.4:
                m=2.15; put(int(g.choice([0,1])),o+d*(l-m*1.0),az,p+.10,g.normal(0,.2),1.0,.95)
                put(int(g.choice([0,1,3])),o+d*max(l-m*1.75,.12),az+g.choice([-1,1])*.32,p-.03,g.normal(0,.2),.95,.45)
                if l>3.0: put(int(g.choice([1,2,3])),o+d*max(l-m*2.1,.1),az-g.choice([-1,1])*.42,p-.05,g.normal(0,.25),.9,.35)
                if g.random()<.75: put(3,o+d*(l*.45),az+g.choice([-1,1])*.62,p-.04,g.normal(0,.3),.85,.6)
            elif l>1.1: put(int(g.choice([0,1,2])),o,az,p+.04,g.normal(0,.2),l/2.1,.85); 
            else: put(int(g.choice([2,4,5])),o,az,p+.05,g.normal(0,.3),l/(1.5 if l>.6 else .8),.9)
            if s<.9 and g.random()<.55*dens: put(int(g.choice([2,3])),axis(z+.18),az+.5,p-.06,g.normal(0,.3),min(l*.55/1.5,1.),.35)
        z+=max(.42*(H/22)**.35*(1-.5*s),.20)*g.uniform(.9,1.1); k+=1
    for i in range(4): put(5,axis(H*(.955+.012*i)),i*1.6,np.radians(62+8*i),0,.75,1.)
    # trunk
    n=10; zz=np.linspace(-.6,H*.99,26); ro=.0125*H*(1-zz/H*.97).clip(.01)+.05*np.exp(-zz.clip(0)*2.2)*(H/20); ang=np.linspace(0,2*np.pi,n+1)
    tv=np.array([[axis(max(q,0))[0]+r*np.cos(a),axis(max(q,0))[1]+r*np.sin(a),q] for q,r in zip(zz,ro) for a in ang]); tu=np.array([[a/6.283*2*(.0125*H*6.28/1.6 if 0 else 1),q/1.8] for q in zz for a in ang])
    i=np.arange(25*n); r,c=divmod(i,n); a=r*(n+1)+c; tq=np.concatenate([np.stack([a,a+1,a+n+2],1),np.stack([a,a+n+2,a+n+1],1)])
    nl=sum(len(f) for f in F); V.append(tv);F.append(tq+nv);U.append(tu[tq.ravel()]);Tp.append(np.zeros(len(tv)))
    v=np.concatenate(V);f=np.concatenate(F);u=np.concatenate(U); mi=np.r_[np.zeros(nl,int),np.ones(len(tq),int)]
    o=mesh(name,v,f,uv=u,mats=mats,mi=mi,attrs={'tip':np.concatenate(Tp)},coll=C[name[:2]]); print(name,len(f),'tris',v[:,2].max().round(1)); return o
C={}
for k in('sp','so'): C[k]=bpy.data.collections.new({'sp':'spruce_near','so':'spruce_far'}[k]); bpy.context.scene.collection.children.link(C[k])
M=[leafmat('spruce_leaf'),barkmat()]; MF=[leafmat('spruce_leaf_far',False),M[1]]
S=[(27,3.9,1),(24,4.2,2),(21.5,3.2,3),(19,3.6,4),(16,2.7,5),(12.5,2.6,6),(8.5,2.0,7),(5,1.45,8)]
for i,(h,w,s) in enumerate(S): spruce(f'sp{i}',h,w,s,base=[.10,.05,.13,.04,.05,.03,.02,.02][i],mats=M)
for i,(h,w,s) in enumerate(S[:6]): spruce(f'so{i}',h,w,s+40,base=.06,mats=MF,solid=True,dens=.7)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/trees.blend',compress=False)
if 'test' in args():
    for i,o in enumerate(list(C['sp'].objects)+list(C['so'].objects)): o.location=(i*7.5 if i<8 else (i-8)*8+4,0 if i<8 else 26,0)
    cycles(1500,620,32,threads=4); world(az=150); m,t=material('g'); t.surf(t('BsdfPrincipled',{'Base Color':(.05,.07,.02,1),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=400); bpy.context.object.data.materials.append(m)
    camera((26,-62,9),(27,0,11),fov=52); render(OUT+'spruces.jpg')
