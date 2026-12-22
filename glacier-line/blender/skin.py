"""surfaces cut and trimmed in their own two dimensions, so panes, seals and lettering sit exactly on the body"""
from mats import *
from geo import Kit,LIGHT
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
FD='/usr/share/fonts/truetype/liberation/LiberationSans-'; BOLD,REG=FD+'Bold.ttf',FD+'Regular.ttf'
def rrect(u0,v0,u1,v1,r=0.,n=7):
    r=(r,)*4 if np.isscalar(r) else r; P=[]
    for cx,cy,a,b,q in((u0+r[0],v0+r[0],180,270,r[0]),(u1-r[1],v0+r[1],270,360,r[1]),(u1-r[2],v1-r[2],0,90,r[2]),(u0+r[3],v1-r[3],90,180,r[3])):
        if q<=0: P.append(np.array([[cx,cy]])); continue
        t=np.radians(np.linspace(a,b,n)); P.append(np.stack([cx+q*np.cos(t),cy+q*np.sin(t)],1))
    return np.concatenate(P)
def dense(P,h):
    P=np.asarray(P,float); Q=[]; n=len(P)
    for i in range(n): a,b=P[i],P[(i+1)%n]; k=max(int(np.ceil(np.linalg.norm(b-a)/h)),1); Q.append(a+(b-a)*np.arange(k)[:,None]/k)
    return np.concatenate(Q)
def inside(P,X):
    x,y=X[:,0],X[:,1]; r=np.zeros(len(X),bool); a=P; b=np.roll(P,1,0)
    for (xi,yi),(xj,yj) in zip(a,b):
        if yi==yj: continue
        r^=((yi>y)!=(yj>y))&(x<(xj-xi)*(y-yi)/(yj-yi)+xi)
    return r
def cdt(outer,holes=(),regions=(),h=.05):
    L=[dense(q,h) for q in [outer,*holes,*regions]]; E=[]; n=0
    for q in L: k=len(q); E+=[(n+i,n+(i+1)%k) for i in range(k)]; n+=k
    P=np.concatenate(L); lo,hi=P.min(0),P.max(0); gx=np.arange(lo[0]+h*.5,hi[0],h); gy=np.arange(lo[1]+h*.5,hi[1],h*.87); g=np.zeros((0,2))
    if len(gx) and len(gy):
        X,Y=np.meshgrid(gx,gy); X=X+(np.arange(len(gy))%2)[:,None]*h*.5; g=np.stack([X.ravel(),Y.ravel()],1); d,_=cKDTree(P).query(g); g=g[(d>h*.45)&inside(L[0],g)]
        for q in L[1:1+len(holes)]: g=g[~inside(q,g)]
    V=np.concatenate([P,g]); r=delaunay_2d_cdt([Vector(p) for p in V],E,[],0,1e-5); v=np.array([tuple(p) for p in r[0]]); f=np.array(r[2]); e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; s=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; f[s<0]=f[s<0][:,::-1]; f=f[np.abs(s)>1e-10]
    c=v[f].mean(1); k=inside(L[0],c)
    for q in L[1:1+len(holes)]: k&=~inside(q,c)
    f,c=f[k],c[k]; m=np.zeros(len(f),int)
    for i,q in enumerate(L[1+len(holes):]): m[inside(q,c)]=i+1
    return v,f,m
class Skin:
    def __init__(s,f): s.f=f
    def P(s,U): return s.f(np.asarray(U,float).reshape(-1,2))
    def N(s,U,e=3e-4): U=np.asarray(U,float).reshape(-1,2); n=np.cross(s.P(U+[e,0])-s.P(U-[e,0]),s.P(U+[0,e])-s.P(U-[0,e])); return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
    def surface(s,name,outer,mats,coll,holes=(),regions=(),h=.05,off=0.,attrs=None):
        v,f,m=cdt(outer,holes,regions,h); p,n=s.P(v),s.N(v); o=mesh(name,p+n*off,f,mats=mats,mi=m,coll=coll,attrs=attrs(v) if attrs else None); o.data.normals_split_custom_set_from_vertices(n); return o
    def rim(s,K,loop,d0,d1,m=0,h=.04): q=dense(loop,h); p,n=s.P(q),s.N(q); k=len(q); i=np.arange(k); K.add(np.concatenate([p+n*d0,p+n*d1]),np.stack([i,(i+1)%k,k+(i+1)%k,k+i],1),m)
    def gasket(s,K,loop,prof,m=0,h=.03):
        """prof: (outwards in the surface, along the normal), closed"""
        q=dense(loop,h); p,n=s.P(q),s.N(q); t=np.roll(p,-1,0)-np.roll(p,1,0); t/=np.linalg.norm(t,axis=1,keepdims=True); b=np.cross(t,n); prof=np.asarray(prof,float); k,w=len(q),len(prof); V=p[:,None]+b[:,None]*prof[None,:,:1]+n[:,None]*prof[None,:,1:]
        i=np.arange(k*w); r,c=divmod(i,w); r2=(r+1)%k; c2=(c+1)%w; K.add(V.reshape(-1,3),np.stack([r*w+c,r*w+c2,r2*w+c2,r2*w+c],1),m)
    def decal(s,K,v,f,o,off=.0015,m=0): U=np.asarray(v,float)+np.asarray(o); K.add(s.P(U)+s.N(U)*off,f,m)
    def frame(s,u,v): U=[[u,v]]; p,n=s.P(U)[0],s.N(U)[0]; a=s.P([[u+1e-3,v]])[0]-s.P([[u-1e-3,v]])[0]; a-=n*(a@n); a/=np.linalg.norm(a); return p,np.stack([a,n,np.cross(a,n)],1)   # columns: along u, outwards, up
    def box(s,K,u,v,size,off=0.,bev=0.,m=0): p,R=s.frame(u,v); K.box(p+R[:,1]*off,size,R,bev=bev,m=m)
    def at(s,u,v,off=0.): p,R=s.frame(u,v); return p+R[:,1]*off
HALF=[(np.cos(a)*.5,np.sin(a)) for a in np.linspace(0,np.pi,7)]
def seal(w,h,o=0.): return [(o+x*w,-.012+y*(h+.012)) for x,y in HALF]
def text2d(txt,cap,font=BOLD,sx=1.,space=1.,res=5):
    """filled outline text: vertices, triangles, width; cap = height of a capital in metres"""
    def mk(b,sp):
        cu=bpy.data.curves.new('t','FONT'); cu.body=b; cu.font=bpy.data.fonts.load(font,check_existing=True); cu.resolution_u=res; cu.space_character=sp; o=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(o); dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=e.to_mesh()
        me.calc_loop_triangles(); v=np.array([w.co[:2] for w in me.vertices]); f=np.array([t.vertices[:] for t in me.loop_triangles]); e.to_mesh_clear(); bpy.data.objects.remove(o); return v,f
    r,_=mk('H',1.); k=cap/(r[:,1].max()-r[:,1].min()); v,f=mk(txt,space); v=v*k; v[:,0]=(v[:,0]-v[:,0].min())*sx; return v,f,v[:,0].max()
def stroke2d(P,w,n=24):
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,d[-1],n); q=CubicSpline(d,P)(t) if len(P)>2 else np.stack([np.interp(t,d,P[:,i]) for i in(0,1)],1); T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.stack([-T[:,1],T[:,0]],1); w=np.interp(t,d,np.broadcast_to(w,len(P)))[:,None]/2; V=np.concatenate([q-N*w,q+N*w]); i=np.arange(n-1); return V,np.stack([i,i+1,n+i+1,n+i],1)
def poly2d(P): v,f,m=cdt(P,h=9.); return v,f
def spl(P,n=40): P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def bend(P,r=.05,n=6):
    """polyline with rounded corners"""
    P=[np.asarray(p,float) for p in P]; Q=[P[0]]
    for a,b,c in zip(P[:-2],P[1:-1],P[2:]):
        u,w=a-b,c-b; lu,lw=np.linalg.norm(u),np.linalg.norm(w); k=min(r,lu*.45,lw*.45); p0,p1=b+u/lu*k,b+w/lw*k; Q+=[p0*(1-t)**2+2*b*t*(1-t)+p1*t*t for t in np.linspace(0,1,n)]
    return np.array(Q+[P[-1]])
def coil(c,ax_z0,z1,R,r,turns,n=22):
    t=np.linspace(0,1,int(turns*n)); a=t*turns*2*np.pi; e=np.clip(np.minimum(t,1-t)*turns/.75,0,1); z=ax_z0+(z1-ax_z0)*t; return np.stack([c[0]+R*np.cos(a),c[1]+R*np.sin(a),z],1),r
def paint(name,col,rough=.30,coat=.55,dirt=.30,z0=1.1,z1=2.1,dust=(.20,.16,.12),streak=.22,chips=0.,fade=0.,chip=(.34,.32,.29),wave=0.,bugs=0.):
    """vehicle paint: lacquer, road dust that thickens downwards, faint rain streaks"""
    m,t=material(name); P=OBJ(t); z=t('SeparateXYZ',{0:P}).outputs[2]; st=noise(t,t('Mapping',{0:P,3:(3.2,3.2,.22)}),1.,7.,.62); n=noise(t,P,2.4,7.,.62); g=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',z,z0),z1-z0),[(0,1),(.45,.35),(1,.10)])
    d=t.math('ADD',t.math('MULTIPLY',t.math('MULTIPLY',g,t.ramp(n,[(.30,.25),(.75,1)])),dirt),t.math('MULTIPLY',t.ramp(st,[(.52,0),(.80,1)]),streak*dirt*2),clamp=True)
    c=t.mix(t.ramp(noise(t,P,.7,4.),[(.3,0),(.7,1)]),tuple(x*.93 for x in col),tuple(min(x*1.06,1) for x in col)); 
    if fade:                                                                         # sun-bleached and rubbed by brushes: soft upright bands and clouds
        q=t.math('ADD',t.math('MULTIPLY',noise(t,t('Mapping',{0:P,3:(4.5,2.6,.30)}),1.,5.,.6),.6),t.math('MULTIPLY',noise(t,P,1.3,6.,.62),.4)); c=t.mix(t.ramp(q,[(.38,fade),(.50,0)]),c,tuple(x*.55 for x in col)); c=t.mix(t.ramp(q,[(.50,0),(.64,fade*.55)]),c,tuple(min(x*1.08+.035,1) for x in col))
    c=t.mix(d,c,dust)
    if chips:                                                                        # specks of dust and stone chips, more of them low down
        for sc,r,k in((38.,.115,.55),(95.,.13,.40)):
            vo=t('TexVoronoi',{'Vector':P,'Scale':sc}); on=t.math('LESS_THAN',vo.outputs['Distance'],t.math('MULTIPLY',t('SeparateColor',{0:vo.outputs['Color']}).outputs[1],r)); pk=t.math('LESS_THAN',t('SeparateColor',{0:vo.outputs['Color']}).outputs[0],t.math('MULTIPLY',t.math('ADD',.25,g),k*chips)); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',on,pk),.85),c,chip)
    if bugs:                                                                         # flies and mud flicks on the face of the vehicle
        yy=t('SeparateXYZ',{0:P}).outputs[1]; fr=t.ramp(t.math('DIVIDE',t.math('ABSOLUTE',yy),10.),[(.585,0),(.600,1)]); vo=t('TexVoronoi',{'Vector':t('Mapping',{0:P,3:(1.,1.,.72)}),'Scale':21.}); on=t.math('LESS_THAN',vo.outputs['Distance'],t.math('MULTIPLY',t('SeparateColor',{0:vo.outputs['Color']}).outputs[1],.16)); pk=t.math('LESS_THAN',t('SeparateColor',{0:vo.outputs['Color']}).outputs[0],.30*bugs); c=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',on,pk),t.math('MULTIPLY',fr,.80)),c,(.075,.060,.038))
    peel=t('Bump',{'Height':noise(t,P,130.,2.),'Strength':.018,'Distance':.01})
    if wave: peel=t('Bump',{'Height':t.math('ADD',noise(t,t('Mapping',{0:P,3:(1.1,1.15,.85)}),1.,1.5,.4),t.math('MULTIPLY',noise(t,t('Mapping',{0:P,3:(2.4,2.9,2.0)}),1.,1.,.4),.30)),'Strength':1.,'Distance':wave,'Normal':peel})             # sheet metal is never quite flat
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',rough,t.math('MULTIPLY',d,.5)),'Coat Weight':t.math('MULTIPLY',t.math('SUBTRACT',1.,d),coat),'Coat Roughness':.07,'Coat Normal':peel,'Normal':peel})); return m
def pane(name,tint=(.80,.90,.86),refl=1.,film=.03):
    """thin sheet of glass: reflects by angle, straight view through"""
    m,t=material(name); bf=t('NewGeometry').outputs['Backfacing']; ior=t.math('ADD',1.52,t.math('MULTIPLY',bf,1/1.52-1.52)); fr=t('Fresnel',{'IOR':ior}).outputs[0]; k=t.math('MULTIPLY',fr,1.85*refl,clamp=True); P=OBJ(t); wob=t('Bump',{'Height':noise(t,P,1.3,2.),'Strength':.05,'Distance':.02})
    s=t('MixShader',{0:k,1:t('BsdfTransparent',{'Color':(*tint,1)}),2:t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.004,'Normal':wob})})
    n=noise(t,t('Mapping',{0:P,3:(2.,2.,.7)}),1.6,7.,.65); s=t('MixShader',{0:t.math('MULTIPLY',t.ramp(n,[(.40,.25),(.78,1)]),film),1:s,2:t('BsdfDiffuse',{'Color':(.62,.58,.52,1)})}); t.surf(s); return m
def glow(name,col,e): m,t=material(name); t.surf(t('Emission',{'Color':(*col,1),'Strength':e})); return m
def steel(name,col=(.62,.62,.61),rough=.28,var=.12): return plain(name,col,rough,1.,var=var,scale=30.)
def grime(name,col=(.055,.052,.05),dust=(.22,.17,.125),amt=.45,rough=.6,metal=.1):
    """underframe: dark paint under brake dust, thicker on faces that look up"""
    m,t=material(name); P=OBJ(t); nz=t('SeparateXYZ',{0:t('NewGeometry').outputs['Normal']}).outputs[2]; n=noise(t,P,5.,7.,.65); d=t.math('MULTIPLY',t.math('ADD',t.ramp(n,[(.3,.12),(.75,.65)]),t.math('MULTIPLY',t.math('MAXIMUM',nz,0.),.6)),amt,clamp=True); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(d,col,dust),'Roughness':t.math('ADD',rough,t.math('MULTIPLY',d,.35)),'Metallic':metal,'Normal':t('Bump',{'Height':n,'Strength':.25,'Distance':.006})})); return m
