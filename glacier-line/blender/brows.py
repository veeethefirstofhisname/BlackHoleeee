"""eyebrows as people have them: a soft band of hairs that lie flat on the bone, upright and thin at the nose, sweeping outwards in the middle, running out in a point at the temple. replaces the hairs that stood upright like stitches in a thin line.
Only the eyebrows are touched. blender -b -t 1 -P py/brows.py -- p12 [from=lib/pp out=lib/brw/pp n=560 r=.046 seed=7]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from hair import curves
from mathutils.bvhtree import BVHTree
kv=dict(q.split('=') for q in args() if '=' in q); src,out=kv.get('from','lib/pp'),kv.get('out','lib/brw/pp'); F=lambda k,d:float(kv.get(k,d)); un=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
# half width in mm at the thickest place, length of the hairs in mm, how many of the hairs are extra long
WHO={'p12':(3.9,8.2,.02),'p01':(4.3,9.4,.08),'driver':(4.0,8.2,.02),'p09':(3.7,7.8,.01),'p13':(3.8,8.0,.01)}
def verts(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3).astype(np.float64)
def on(T,P,h=0.):
    """the nearest points of the skin, h metres above it, and the direction away from it"""
    q=[T.find_nearest(Vector(p)) for p in P]; X=np.array([k[0] for k in q]); N=np.array([k[1] for k in q]); return X+N*np.reshape(h,(-1,1)),N
def brow(R,T,side,up,W,L,longer,n,g):
    """R: roots of the old eyebrow, side: away from the nose"""
    c=R.mean(0); nn=un(on(T,R[::5])[1].mean(0)); a=un(side-nn*(side@nn)); t=(R-c)@a; q0,q1=np.quantile(t,[.01,.99]); b=np.linspace(q0,q1,13); M=[]; S=[]
    for i in range(12):
        k=(t>=b[i])&(t<=b[i+1])
        if k.sum()>=3: M.append(np.median(R[k],0)); S.append((b[i]+b[i+1])/2)
    S,M=np.array(S),np.array(M); s=np.linspace(q0-.0012,q1+.0025,80); C=np.stack([np.polyval(np.polyfit(S,M[:,i],3),s) for i in range(3)],1); C,N=on(T,C); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; ln=l[-1]; u=l/ln; at=lambda A,x:np.stack([np.interp(x,u,A[:,i]) for i in range(3)],1)
    for _ in range(6): N=un(np.concatenate([N[:1],(N[:-2]+2*N[1:-1]+N[2:])/4,N[-1:]]))
    Tn=un(np.gradient(C,axis=0)); Tn=un(Tn-N*(Tn*N).sum(1,keepdims=True)); Bn=np.cross(N,Tn); Bn*=np.sign((Bn@up).mean())
    x=[]
    while len(x)<n:          # thinner at the nose, full in the middle, running out at the temple
        v=g.random(); p=np.interp(v,[0,.05,.16,.6,.85,1],[.28,.50,1,1,.66,.22])
        if g.random()<p: x.append(v)
    x=np.array(x); w=np.interp(x,[0,.10,.28,.52,.74,.90,1],[.74,.94,1,.88,.60,.36,.16])*W*1e-3; v=np.clip(g.normal(0,.50,n),-1.12,1.2); P,_=on(T,at(C,x)+at(Bn,x)*(v*w)[:,None])
    # direction: up at the nose, from below and above towards the middle, then along
    k1,k2=np.interp(x,[0,.07,.26],[1,.8,0]),np.interp(x,[.55,.9],[0,1]); cell=np.floor(x*26).astype(int)*7+np.floor((v+1.2)*2.2).astype(int); lean=g.normal(0,9,cell.max()+1)[cell]; al=(1-k2)*(26-27*v)+k2*(4-15*v); al=al*(1-k1)+k1*(76-8*v); al=np.radians(al+lean+g.normal(0,6,n))
    Lh=np.interp(x,[0,.12,.3,.65,1],[.72,.9,1,.92,.62])*L*1e-3*np.clip(g.normal(1,.15,n),.6,1.4)*np.where(v>.4,.86,1.)*np.where(g.random(n)<longer,1.45,1.); m=9; X=np.zeros((n,m,3)); X[:,0]=P; hi=g.uniform(.5,1.25,n)*1e-3; bend=np.radians(g.normal(0,7,n)); q=P.copy(); y=x.copy()
    for i in range(1,m):
        f=i/(m-1); a_=al*(1-.40*f)+bend*f; tt,bb=at(Tn,y),at(Bn,y); d=np.cos(a_)[:,None]*tt+np.sin(a_)[:,None]*bb; q=q+d*(Lh/(m-1))[:,None]; y=np.clip(y+np.cos(a_)*Lh/(m-1)/ln,0,1); q,_=on(T,q); X[:,i]=on(T,q,(.00012+hi*np.sin(np.pi*min(f**.75,1.)*.86)))[0]
    X[:,0]=on(T,P,-.0002)[0]; print('   length of the brow mm',round(ln*1000,1),'height mm',round(2*W,1),'hairs',n); return X
for name in [q for q in args() if '=' not in q]:
    reset(); g=np.random.default_rng(int(kv.get('seed',7)))
    with bpy.data.libraries.load(ROOT+src+f'/{name}.blend',link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
    CC=d.collections; O={o for c in CC for o in c.objects}; old=next(o for o in O if o.name.startswith('brows_')); card=[o for o in O if o.type=='MESH' and 'eyebrow' in o.name]; skin=next(o for o in O if o.name.startswith(name+'_skin_f')); eyes=next(o for o in O if o.type=='MESH' and 'high-poly' in o.name)
    assert all(np.allclose(np.array(o.matrix_world),np.eye(4)) for o in(old,skin,eyes)); V=verts(skin); fc=[tuple(p.vertices) for p in skin.data.polygons]; T=BVHTree.FromPolygons([tuple(p) for p in V],fc)
    P=np.empty(len(old.data.points)*3,np.float32); old.data.position_data.foreach_get('vector',P); P=P.reshape(-1,3).astype(np.float64); f=np.empty(len(old.data.curves)+1,np.int32); old.data.curve_offset_data.foreach_get('value',f); R=P[f[:-1]]; E=verts(eyes); m=E.mean(0); ax=np.linalg.svd(E-m,full_matrices=False)[2][0]; k=(E-m)@ax>0; A,B_=E[k].mean(0),E[~k].mean(0); mid=(A+B_)/2; ax=un(A-B_); up=un(R.mean(0)-mid); up=un(up-ax*(up@ax)); W,L,lo=WHO[name]; X=[]
    for sg in(1,-1):
        r=R[((R-mid)@ax)*sg>0]; assert len(r)>40,(name,len(r)); X.append(brow(r,T,ax*sg,up,W,L,lo,int(F('n',560)),g))
    X=np.concatenate(X).astype(np.float32); mat=old.data.materials[0]; nm=old.name; where=[c for c in CC if old.name in c.objects]
    for o in [old]+card: bpy.data.objects.remove(o,do_unlink=True)
    r0=F('r',.046)*1e-3; H=curves(nm,X,np.full(len(X),X.shape[1]),mat,r0,r0*.30,where[0]); [c.objects.link(H) for c in where[1:]]
    mi=np.empty(len(skin.data.polygons),np.int32); skin.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and skin.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
    os.makedirs(ROOT+out,exist_ok=True); t=ROOT+out+f'/{name}.blend'; bpy.data.libraries.write(t+'.new',set(CC),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,t,os.path.getsize(t),'in',[c.name for c in where],flush=True)
sys.stdout.flush(); os._exit(0)
