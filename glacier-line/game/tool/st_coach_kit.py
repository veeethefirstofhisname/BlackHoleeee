"""small things of which there are many in the train: lettering on a plane, plates, screws, grab bars, extruded profiles. Used by st_coach_body.py, st_coach_loco.py, st_coach_cab.py.
use(mi) tells the module how a material name becomes the number of a slot"""
import sys; sys.path[:0]=['/tmp/claude-0/s/952884577171/scratchpad/b3d/py']
from skin import *
import seats as ST
_box=Kit.box
def box(K,c,size,R=None,bev=0.,m=None,a=None):
    """the box of geo.py with every face looking outwards. There its bevels look inwards, and with axes of the wrong hand the whole box does: Blender does not mind, Unreal draws no back sides and would leave a slit along every edge"""
    n=K.n; _box(K,c,size,R,bev,m,a); v,q=K.V[-1],K.Q[-1]; p=v[q-n]; f=(np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1])*(p.mean(1)-v.mean(0))).sum(1)<0
    if f.any(): q=q.copy(); q[f]=q[f][:,[1,0,3,2]]; K.Q[-1]=q
    return K
Kit.box=box
_m=[None]
def use(f): _m[0]=f
mi=lambda n:_m[0](n)
Z,X_,Y_1=np.array([0,0,1.]),np.array([1.,0,0]),np.array([0,1.,0])
R2=lambda s:np.diag([s,s,1.])
THIN=.0006                                                                             # a print lies at least this far above its ground: the packed models store points in steps of .2 mm
def label(Q,txt,o,ex,cap,m,ez=Z,font=BOLD,sx=1.,space=1.,mid=True,res=3,off=.0006):
    """text on a plane: o its middle (or its left end), ex where one reads to; it looks to ex x ez. Black and red letters are printed: matt ink, never gloss"""
    v,f,w=text2d(txt,cap,font,sx,space,res); o,ex,ez=(np.asarray(q,float) for q in(o,ex,ez)); Q.add(o+(v[:,:1]-(w/2 if mid else 0))*ex+(v[:,1:2]-cap/2)*ez+np.cross(ex,ez)*max(off,THIN),f,mi(dict(black='ink',redplain='redink').get(m,m))); return w
def plate(Q,o,ex,w,h,t,m,r=.004,ez=Z,back=0.,edge=None,bev=None):
    """flat plate with round corners: o the middle of its foot, it grows by t to ex x ez"""
    ex,ez=np.asarray(ex,float),np.asarray(ez,float); ST.slab(Q,mi(m),mi(edge or m),ST.rounded(w/2,h/2,min(r,w/2-1e-4,h/2-1e-4),5 if r>.01 else 4),(np.asarray(o,float),ex,ez,np.cross(ex,ez)),-back,t,min(.0012,t*.4) if bev is None else bev,2)
def screw(Q,p,n,r=.0042,m='chrome'): Q.lathe(np.asarray(p,float)-np.asarray(n,float)*.0005,n,[(0,r),(.0010,r),(.0018,r*.72),(.0010,r*.45),(.0010,0)],14,mi(m))
def grab(Q,a,b,n,r=.0145,m='yellow',out=.062):
    """bar from a to b on the wall (a, b: points on the wall, n: away from it) with round feet"""
    a,b,n=(np.asarray(q,float) for q in(a,b,n)); Q.tube(bend([a,a+n*out,b+n*out,b],.045,8),r,18,mi(m)); [Q.lathe(p-n*.001,n,[(0,r*2.05),(.005,r*2.05),(.0085,r*1.8),(.0085,.0)],26,mi(m)) for p in(a,b)]
def prism(Q,P,o,ex,ez,ey,l,m,cap=True):
    """profile P (against the clock seen from where ey comes from) in the plane ex, ez, pulled along ey by l"""
    P=np.asarray(P,float); o,ex,ez,ey=(np.asarray(q,float) for q in(o,ex,ez,ey)); n=len(P); a=o+P[:,:1]*ex+P[:,1:2]*ez; i=np.arange(n); k=np.dot(np.cross(ex,ez),ey)<0; q=np.stack([i,(i+1)%n,n+(i+1)%n,n+i],1); Q.add(np.concatenate([a,a+ey*l]),q[:,::-1] if k else q,mi(m))
    if cap: v,f=poly2d(P); f=np.asarray(f); w=o+v[:,:1]*ex+v[:,1:2]*ez; Q.add(w,f if k else f[:,::-1],mi(m)); Q.add(w+ey*l,f[:,::-1] if k else f,mi(m))
def dots(Q,x0,x1,y,z,sd,step=.030,a=.0062):
    """a row of small white squares on glass"""
    n=int((x1-x0)/step); x=(x0+x1)/2+(np.arange(n)-(n-1)/2)*step; b=np.array([(-a,-a),(a,-a),(a,a),(-a,a)])*[sd,1]; v=np.concatenate([np.c_[q+b[:,0],np.full(4,y),z+b[:,1]] for q in x]); Q.add(v,np.arange(4*n).reshape(-1,4),mi('lettering'))
def flat(Q,P,o,ex,ez,m,off=.0006):
    """filled outline P on a plane"""
    v,f=poly2d(np.asarray(P,float)); f=np.asarray(f); v=np.asarray(v,float); d,e=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; f=f[:,::-1] if (d[:,0]*e[:,1]-d[:,1]*e[:,0]).sum()<0 else f; o,ex,ez=(np.asarray(q,float) for q in(o,ex,ez)); Q.add(o+v[:,:1]*ex+v[:,1:2]*ez+np.cross(ex,ez)*max(off,THIN),f,mi(m))
def quad(Q,x0,z0,x1,z1,o,ex,ez,m,off=.0006):
    """rectangle on a plane without thickness"""
    (x0,x1),(z0,z1)=sorted((x0,x1)),sorted((z0,z1)); o,ex,ez=(np.asarray(q,float) for q in(o,ex,ez)); Q.add([o+ex*a+ez*b+np.cross(ex,ez)*max(off,THIN) for a,b in((x0,z0),(x1,z0),(x1,z1),(x0,z1))],[[0,1,2,3]],mi(m))
def cord(P,R=.0065,r=.0017,turns=40,n=10):
    """points of a coiled cable that follows the line P"""
    P=np.asarray(P,float); k=turns*n; q=spl(P,k); T=np.gradient(q,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); u=np.cross(T[0],[0,0,1.] if abs(T[0][2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); V=[]
    for i,(p,d) in enumerate(zip(q,T)): u=u-d*(u@d); u/=np.linalg.norm(u); w=np.cross(d,u); a=i/n*2*np.pi; e=min(1.,i/n,(k-1-i)/n); V.append(p+(np.cos(a)*u+np.sin(a)*w)*R*e)
    return np.array(V),r
def lightning(Q,o,ex,ez,s,off=.0006):
    """warning triangle: electricity. s its height"""
    T=np.array([(0,.60),(-.58,-.40),(.58,-.40)])*s; flat(Q,T,o,ex,ez,'black',off); flat(Q,T*.86,o,ex,ez,'yellow',off+.0005); B_=np.array([(.10,.36),(-.17,-.02),(.00,.00),(-.10,-.29),(.18,.10),(.02,.08)])[::-1]*s; flat(Q,B_,o,ex,ez,'black',off+.0010)
def at4(x,y,z,yaw=0.,pitch=0.,roll=0.):
    """place of a model as the game writes it: 3 x 4, columns right, forwards, up, place (the same as at() in st_lib.py)"""
    a,p,r=map(math.radians,(yaw,pitch,roll)); f=np.array([math.sin(a)*math.cos(p),math.cos(a)*math.cos(p),math.sin(p)]); q=np.array([math.cos(a),-math.sin(a),0]); u=np.cross(q,f); return np.c_[np.stack([q*math.cos(r)-u*math.sin(r),f,u*math.cos(r)+q*math.sin(r)],1),[x,y,z]]
def put(Q,k,M): Q.xform(k,M[:,:3],M[:,3])
def extinguisher(Q,M):
    """fire extinguisher on its bracket. In its own frame the wall is the plane y 0, one looks along +y at it, the bottle stands at z 0"""
    q=Kit(); cy=-.088; bl,ch=mi('black'),mi('chrome'); q.lathe((0,cy,0),(0,0,1),[(0,0),(.0,.050),(.004,.0585),(.012,.0615),(.315,.0615),(.345,.055),(.366,.040),(.378,.022),(.392,.0205),(.392,0)],48,mi('redplain')); q.cyl((0,cy,.39),(0,cy,.432),.017,20,m=ch); q.box((0,cy-.012,.440),(.034,.052,.030),bev=.006,m=bl); q.box((0,cy-.062,.462),(.022,.100,.007),np.array([[1,0,0],[0,.985,-.17],[0,.17,.985]]),bev=.003,m=bl); q.box((0,cy-.058,.434),(.020,.090,.007),np.array([[1,0,0],[0,.97,.24],[0,-.24,.97]]),bev=.003,m=bl)
    q.tube(spl([(.014,cy,.425),(.050,cy-.004,.430),(.078,cy-.010,.380),(.077,cy-.012,.250),(.071,cy-.020,.105)],36),.0072,12,bl); q.cyl((.071,cy-.020,.112),(.070,cy-.022,.020),.0095,16,r1=.0150,m=bl); q.lathe((-.019,cy-.006,.420),(-1,0,0),[(0,.0125),(.007,.0125),(.0085,.011),(.0085,0)],24,ch); q.lathe((-.0278,cy-.006,.420),(-1,0,0),[(0,.0100),(.0006,0)],20,mi('lettering'))
    for z in(.055,.275): q.tube([(.0625*np.cos(a),cy+.0625*np.sin(a),z) for a in np.linspace(0,2*np.pi,41)[:-1]],.0032,6,ch,close=True); q.box((0,(cy+.06)/2,z),(.036,-cy-.055,.020),bev=.003,m=ch)
    v=np.linspace(-.8,.8,13); q.grid(np.stack([np.stack([.0619*np.sin(v),cy-.0619*np.cos(v),np.full(13,z)],1) for z in(.105,.225)]),m=mi('lettering'))
    for txt,z,cap,m in(('FIRE',.182,.024,'redplain'),('Pull pin, aim low,',.160,.0068,'black'),('press lever',.147,.0068,'black'),('6 l  foam',.120,.0078,'black')): a_,f,w=text2d(txt,cap,BOLD,1.,1.,3); t=(a_[:,0]-w/2)/.0622; q.add(np.c_[.0622*np.sin(t),cy-.0622*np.cos(t),z+a_[:,1]],f,mi(m))
    put(Q,q,M)
def firesign(Q,o,ex,s=.150):
    """red sign with the picture of an extinguisher"""
    ex=np.asarray(ex,float); o=np.asarray(o,float); n=np.cross(ex,Z); plate(Q,o,ex,s,s,.0022,'redplain',.006); k=s/.15; p=o+n*.0022; plate(Q,p-ex*.014*k-Z*.005*k,ex,.036*k,.085*k,.0007,'lettering',.012*k); plate(Q,p-ex*.014*k+Z*.050*k,ex,.018*k,.020*k,.0007,'lettering',.003*k); Q.tube([p+n*.0004+ex*a*k+Z*b*k for a,b in((.004,.052),(.028,.046),(.034,.010),(.032,-.032))],.0026*k,6,mi('lettering'))
def rightway(K):
    """boxes set with axes of the wrong hand stand inside out, and Unreal draws no back sides: turns every closed body of the kit whose volume is negative. Open skins stay as they are. Returns how many it turned"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; off=0; turned=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        g=np.unique(np.round(v,6),axis=0,return_inverse=True)[1].ravel()[q-off]; N=int(g.max())+1; e0,e1=g.ravel(),np.roll(g,-1,1).ravel(); l=connected_components(coo_matrix((np.ones(len(e0)),(e0,e1)),shape=(N,N)),directed=False)[1]; body=l[g[:,0]]; k=e0!=e1; a=e0[k].astype(np.int64)*N+e1[k]; b=e1[k].astype(np.int64)*N+e0[k]; u,c=np.unique(a,return_counts=True); p=np.minimum(np.searchsorted(u,a),len(u)-1); r=np.minimum(np.searchsorted(u,b),len(u)-1); odd=(u[r]!=b)|(c[r]!=c[p])
        open_=np.bincount(l[e0[k]],odd,l.max()+1)>0; n_=np.bincount(l,minlength=l.max()+1); P=np.zeros((N,3)); P[np.unique(np.round(v,6),axis=0,return_inverse=True)[1].ravel()]=v; o=np.stack([np.bincount(l,P[:,j],l.max()+1) for j in range(3)],1)/n_[:,None]; w=P[g]-o[body][:,None]; vol=np.bincount(body,(w[:,0]*(np.cross(w[:,1],w[:,2])+np.cross(w[:,2],w[:,3]))).sum(1)/6,l.max()+1); bad=~open_&(vol<-1e-12); f=bad[body]
        if f.any(): K.Q[i]=q.copy(); K.Q[i][f]=q[f][:,[1,0,3,2]]; turned+=int(bad.sum())
        off+=len(v)
    return turned
