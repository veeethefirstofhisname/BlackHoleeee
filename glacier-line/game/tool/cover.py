"""what grows on the ground around the player: grass, ferns, herbs, flowers, small bushes, stones. Nothing of this is stored plant by plant: the rules below
and the masks of the ground are enough. Every square of the ground draws its plant from a number made of its own place, so the preview here and
the game (C++, same sums) grow the same meadow, for every player.
cover.py rules             data/cover.txt     the rules for the game (core/gl_cover.h)
cover.py masks             place/cover/       masks of every ground tile near the ways, 1 m steps, two pictures with four channels each
cover.py eye X Y [reach]   place/cover.npz    the plants around one standpoint (for shot.py)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import json,os,time,glm; sys.path.insert(0,__file__.rsplit('/',1)[0]); from roads import mesh_of
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/'; PL=W0+'game/place/'; CV=PL+'cover/'
GR=['plants_gr%d'%k for k in range(5)]; GF=['plants_gf%d'%k for k in range(4)]; FE=['plants_fern_02_%s'%k for k in 'abcd']; HE=['plants_celandine_01_%s_LOD0'%k for k in 'abcde']+['plants_dandelion_01_%s_LOD0'%k for k in 'cde']+['plants_weed_plant_02_%s_LOD0'%k for k in 'abcde']; FL=['plants_periwinkle_plant_0%d_LOD0'%k for k in range(1,7)]; TA=['plants_shrub_0%d_%s_LOD0'%(i,k) for i in(1,3,4) for k in 'abcd']; BU=['plants_bu%d'%k for k in range(6)]; ST=['plants_rock_moss_set_01_rock0%d'%k for k in range(1,7)]+['plants_rock_moss_set_02_rock%02d'%k for k in range(7,14)]+['plants_namaqualand_boulder_0%d_LOD1'%k for k in range(2,7)]
LA=['plants_lawn_%d'%k for k in range(5)]; LF=['plants_lawn_far_%d'%k for k in range(3)]; LC=['plants_lawn_clover_0','plants_lawn_clover_1']; LD=['plants_lawn_daisy_0','plants_lawn_daisy_1']; LW=['plants_lawn_worn_0','plants_lawn_worn_1']; SW=['plants_sward_%d'%k for k in range(3)]; LI=['plants_litter_%d'%k for k in range(6)]       # made by st_lawn.py
NO=[['bare',.02,.22,'-',1.],['path',.12,.50,'-',1.]]; OPEN=NO+[['gravel',.12,.60,'-',1.],['rock',.25,.75,'-',1.]]
# factor: [mask, from, to, '-' (less where the mask is high) or '+' (only where it is high), how strongly];  noise is a mask too: 'n<size in m>:<number>'
def L(n,kinds,cell,ring,p,f,s,sink=.03,lean=1.,tilt=.06,size=()): return dict(name=n,kinds=kinds,cell=cell,ring=ring,p=p,f=f,scale=s,sink=sink,lean=lean,tilt=tilt,size=[list(a) for a in size])
SZ=[('n7:402',-.3,.4,'+',.45),('mown',.2,.8,'-',.62),('shade',.2,.9,'-',.22)]
LAWN=[['bare',.34,.60,'-',1.],['path',.16,.50,'-',1.],['gravel',.25,.65,'-',1.],['rock',.25,.75,'-',1.],['mown',.25,.60,'+',1.]]; TROD=[('path',.02,.30,'-',.45),('n9:455',-.35,.35,'+',.22)]
RULES=[
 L('grass_1',GR,.40,[0,26],1.,OPEN+[['mown',.2,.6,'-',.88],['shade',.1,1.,'-',.80],['n5:401',-.30,.30,'+',.40]],[.75,1.35],size=SZ),
 L('grass_2',GR,.74,[26,70],1.,OPEN+[['mown',.2,.6,'-',.75],['shade',.1,1.,'-',.80],['n5:401',-.30,.30,'+',.40]],[.95,1.75],size=SZ),
 L('grass_3',GF,1.45,[70,170],1.,OPEN+[['shade',.1,1.,'-',.80],['n5:401',-.30,.30,'+',.40]],[1.05,1.95],size=SZ),
 L('grass_4',GF,2.9,[170,420],1.,OPEN+[['shade',.1,1.,'-',.80],['n5:401',-.30,.30,'+',.40]],[1.7,2.9],size=SZ),
 L('verge',GR,.33,[0,34],.75,[['bare',.02,.10,'-',1.],['path',.12,.42,'+',1.],['path',.55,.78,'-',1.],['gravel',.5,.95,'-',1.],['n3:433',-.25,.25,'+',.8]],[.35,.75]),                    # short grass creeping into paths and road edges
 L('ledge',GR,.62,[0,90],.80,NO+[['gravel',.1,.6,'-',1.],['rock',.35,.75,'+',1.],['n3:434',.02,.26,'+',1.],['slope',1.4,2.4,'-',1.]],[.55,1.1],lean=.5),                           # tufts on the ledges of the rock
 L('fern_wood',FE,.80,[0,60],.62,OPEN+[['shade',.15,.75,'+',1.],['n9:403',-.25,.30,'+',.8],['mown',.1,.5,'-',1.]],[.9,2.0],sink=.02,lean=.7,tilt=.12),
 L('fern_open',FE,1.6,[0,50],.16,OPEN+[['n9:404',.05,.35,'+',.9],['mown',.1,.5,'-',1.]],[.8,1.6],sink=.02,lean=.7,tilt=.12),
 L('berry',BU,.95,[0,55],.30,OPEN+[['shade',.2,.8,'+',1.],['n5:441',-.05,.30,'+',1.],['mown',.1,.5,'-',1.]],[.16,.38],sink=.04,lean=.6,tilt=.10),                                    # knee high shrubs of the forest floor
 L('herbs',HE,.50,[0,24],.36,OPEN+[['n4.5:405',-.10,.32,'+',.9],['shade',.2,1.,'-',.6],['mown',.2,.6,'-',.7]],[.8,1.7],sink=.0,lean=1.,tilt=.12),
 L('flowers',FL,.52,[0,34],.34,OPEN+[['n4.5:406',.0,.36,'+',.95],['shade',.2,1.,'-',.5],['mown',.2,.8,'-',.9]],[.8,1.4],sink=.0,lean=.6,tilt=.12),
 L('tall',TA,.58,[0,46],.32,OPEN+[['n4.5:407',-.02,.36,'+',.95],['shade',.3,1.,'-',.55],['mown',.1,.6,'-',1.]],[1.1,2.3],sink=.0,lean=.4,tilt=.12),
 L('stones',ST,1.3,[0,110],.10,[['bare',.02,.22,'-',1.],['path',.3,.8,'-',.85],['n12:409',.0,.40,'+',.6],['mown',.1,.5,'-',.9]],[.05,.24],sink=.25,lean=.5,tilt=.30),
 L('pebbles',ST,.55,[0,32],.42,[['bare',.02,.12,'-',1.],['gravel',.2,.7,'+',1.],['n3:410',-.2,.3,'+',.6]],[.02,.085],sink=.22,lean=.6,tilt=.40),
 # --- new layers only here at the end: the number of a layer is a part of the number that every square draws, so all plants above stay where they are
 L('lawn',LA,.28,[0,9.8],1.,LAWN+[['shade',.35,1.,'-',.45],['n2:451',-.44,-.24,'+',.5]],[.85,1.18],sink=.002,tilt=.015,size=TROD),                                                      # mown grass before the feet: so close that the ground hardly shows
 L('lawn_far',LF,.68,[9.8,46],1.,LAWN+[['shade',.35,1.,'-',.45]],[.88,1.20],sink=.002,tilt=.01,size=TROD),
 L('lawn_clover',LC,.46,[0,16],.62,LAWN+[['n4:452',.06,.26,'+',1.],['shade',.2,.9,'-',.5]],[.85,1.2],sink=.002,tilt=.015,size=TROD),
 L('lawn_daisy',LD,.52,[0,20],.60,LAWN+[['n5:453',.05,.28,'+',.97],['shade',.2,.8,'-',.85]],[.85,1.2],sink=.002,tilt=.015,size=TROD),
 L('lawn_worn',LW,.30,[0,14],.85,[['bare',.34,.60,'-',1.],['path',.10,.30,'+',1.],['path',.45,.80,'-',1.],['gravel',.15,.60,'-',1.],['rock',.25,.75,'-',1.],['mead',-.2,.4,'+',1.],['n1.5:454',-.25,.10,'+',.85]],[.75,1.15],sink=.002,tilt=.015),       # where people walk beside paths: short and thin, with bare spots
 L('sward',SW,.34,[0,14],1.,OPEN+[['mead',-.15,.35,'+',1.],['mown',.2,.6,'-',1.],['shade',.3,1.,'-',.55]],[.80,1.45],sink=.002,tilt=.03,size=[('n7:402',-.3,.4,'+',.30)]),              # young shoots and lying leaves below the tall grass of the meadow
 L('litter',LI,.31,[0,12],1.,[['bare',.02,.22,'-',1.],['path',.25,.75,'-',1.],['gravel',.12,.60,'-',1.],['rock',.30,.80,'-',1.],['shade',.12,.50,'+',1.],['mead',-.10,.40,'-',1.]],[.80,1.25],sink=.0,tilt=.008),   # needles, twigs, cones, leaves, moss, wood sorrel
 L('needles',['plants_litter_needles_0','plants_litter_needles_1'],.17,[0,7],1.,[['bare',.02,.22,'-',1.],['path',.25,.75,'-',.88],['gravel',.12,.60,'-',1.],['rock',.30,.80,'-',1.],['shade',.12,.50,'+',1.],['mead',-.10,.40,'-',1.]],[.85,1.2],sink=.0,tilt=.008)]
MASKS=[('rock','gravel','path','bare'),('wet','shade','mown','mead')]
U32=np.uint32
def h32(i,j,k):
    """number of a square: the same in C++ with uint32_t"""
    with np.errstate(over='ignore'):
        h=np.asarray(i,np.int64).astype(U32)*U32(0x8da6b343)^np.asarray(j,np.int64).astype(U32)*U32(0xd8163841)^np.asarray(k,np.int64).astype(U32)*U32(0xcb1ab31f); h=h^(h>>U32(15)); h=h*U32(0x2c1b3c6d); h=h^(h>>U32(12)); h=h*U32(0x297a2d39); return h^(h>>U32(15))
def rnd(h,k):
    """k-th random number 0..1 of a square"""
    with np.errstate(over='ignore'): q=h+U32((k*0x9e3779b9)&0xffffffff); q=q^(q>>U32(16)); q=q*U32(0x85ebca6b); q=q^(q>>U32(13)); q=q*U32(0xc2b2ae35); q=q^(q>>U32(16))
    return (q>>U32(8)).astype(np.float64)/16777216.
def cloud(x,y,size,seed):
    """soft random hills, about -.5 to .5"""
    o=0.; a=.5
    for k in range(3):
        u,v=x/size*2**k+k*17.3,y/size*2**k+k*9.1; i,j=np.floor(u),np.floor(v); u,v=u-i,v-j; u,v=u*u*(3-2*u),v*v*(3-2*v); q=lambda a_,b_:rnd(h32(i+a_,j+b_,seed+k*101),0); o=o+a*((q(0,0)*(1-u)+q(1,0)*u)*(1-v)+(q(0,1)*(1-u)+q(1,1)*u)*v-.5); a*=.5
    return o*1.35
class Tiles:
    """triangles of the finished ground with their layers"""
    def __init__(s): s.I=json.load(open(PK+'land/index.json')); s.C={}
    def get(s,nm):
        if nm not in s.C:
            H,v,n,c,f=glm.read(PK+'land/'+nm+'.glm'); v=v.astype(np.float64)+np.array(H['at']); t=v[f]; lo,hi=t[:,:,:2].min(1),t[:,:,:2].max(1); g=2. if hi[:,0].max()-lo[:,0].min()<300 else 8.; x0,y0=lo.min(0); nx=int((hi[:,0].max()-x0)/g)+1; ny=int((hi[:,1].max()-y0)/g)+1; a=((lo-[x0,y0])/g).astype(int); b=((hi-[x0,y0])/g).astype(int); K,T=[],[]
            for dx in range(int((b-a)[:,0].max())+1):
                for dy in range(int((b-a)[:,1].max())+1): m=(a[:,0]+dx<=b[:,0])&(a[:,1]+dy<=b[:,1]); K.append((a[m,0]+dx)*ny+a[m,1]+dy); T.append(np.flatnonzero(m))
            K,T=np.concatenate(K),np.concatenate(T); o=np.argsort(K,kind='stable'); s.C[nm]=(t,f,c,K[o],T[o],g,x0,y0,ny)
        return s.C[nm]
    def __call__(s,x,y):
        """height, slope direction (dz/dx, dz/dy) and the eight layers"""
        z=np.full(len(x),np.nan); gx=np.zeros(len(x)); gy=np.zeros(len(x)); M=np.zeros((len(x),8)); todo=np.ones(len(x),bool)
        for nm,(a,b,q,*_) in s.I.items():
            m=todo&(x>=a)&(x<=a+q)&(y>=b)&(y<=b+q)
            if not m.any(): continue
            w=np.flatnonzero(m); todo[m]=False
            for part in np.array_split(w,len(w)//200000+1): s.down(nm,x,y,part,z,gx,gy,M)
        return z,gx,gy,M
    def down(s,nm,x,y,w,z,gx,gy,M):
        t,f,c,K,T,g,x0,y0,ny=s.get(nm); X,Y=x[w],y[w]; k=((X-x0)/g).astype(int)*ny+((Y-y0)/g).astype(int); a,e=np.searchsorted(K,k),np.searchsorted(K,k,'right'); n=e-a; p=np.repeat(np.arange(len(w)),n); q=T[np.repeat(a-np.r_[0,np.cumsum(n)[:-1]],n)+np.arange(n.sum())]; A,B,C=t[q,0],t[q,1],t[q,2]; px,py=X[p],Y[p]; d=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]); flat=np.abs(d)<1e-7; d=np.where(flat,1.,d); u=((B[:,1]-C[:,1])*(px-C[:,0])+(C[:,0]-B[:,0])*(py-C[:,1]))/d; v=((C[:,1]-A[:,1])*(px-C[:,0])+(A[:,0]-C[:,0])*(py-C[:,1]))/d; m=(u>-1e-6)&(v>-1e-6)&(u+v<1+1e-6)&~flat; p,q,u,v=p[m],q[m],u[m],v[m]; r=1-u-v; zz=u*t[q,0,2]+v*t[q,1,2]+r*t[q,2,2]; o=np.lexsort((-zz,p)); p,q,u,v,r,zz=(a_[o] for a_ in(p,q,u,v,r,zz)); first=np.r_[True,p[1:]!=p[:-1]] if len(p) else np.zeros(0,bool); p,q,u,v,r,zz=(a_[first] for a_ in(p,q,u,v,r,zz)); i=w[p]; z[i]=zz; A,B,C=t[q,0],t[q,1],t[q,2]; nn=np.cross(B-A,C-A); nz=np.where(np.abs(nn[:,2])<1e-9,1e-9,nn[:,2]); gx[i]=-nn[:,0]/nz; gy[i]=-nn[:,1]/nz; M[i]=u[:,None]*c[f[q,0]][:,:8]+v[:,None]*c[f[q,1]][:,:8]+r[:,None]*c[f[q,2]][:,:8]
class Shade:
    """how much the crowns of the trees cover, 2 m steps; and where the grass is mown (village, farm)"""
    def __init__(s,box):
        x0,y0,x1,y1=box; q=np.load(PL+'forest.npz'); x,y=q['x'],q['y']; m=(x>x0-12)&(x<x1+12)&(y>y0-12)&(y<y1+12)&(q['kind']<13); k,x,y,sc=q['kind'][m],x[m],y[m],q['s'][m]; h=np.r_[27,24,21.5,19,16,12.5,8.5,5.,10.6,8.5,4.7,6.7,4.2][k]*sc; r=np.where(k<8,h*.135,h*.42); w,hh=int((x1-x0)/2)+1,int((y1-y0)/2)+1; a=np.zeros((hh,w),np.float32); s.x0,s.y0=x0,y0
        for lv in(1.,2.,3.,4.5,6.):
            z=np.abs(np.log(np.maximum(r,.6)/lv))==np.min([np.abs(np.log(np.maximum(r,.6)/l_)) for l_ in(1.,2.,3.,4.5,6.)],0)
            if not z.any(): continue
            b=np.zeros_like(a); i,j=((y[z]-y0)/2).round().astype(int),((x[z]-x0)/2).round().astype(int); ok=(i>=0)&(j>=0)&(i<hh)&(j<w); np.add.at(b,(i[ok],j[ok]),1.); a+=cv2.GaussianBlur(b,(0,0),max(lv*.62/2*1.35,.5))*np.pi*lv*lv/4*1.25
        s.a=1-np.exp(-1.25*a); s.g=Grid(s.a,x0-1.,y0-1.,2.)
    def __call__(s,x,y): return np.clip(s.g(x,y),0,1)
def mown(x,y): return np.maximum(ss(-6,3,vin(x,y)),ss(-2,3,inpoly(FARM,x,y)))
def layers_of(M,x,y,shade): lane,quay,rock,gravel,mead,path,edge,wet=(M[:,k] for k in range(8)); return dict(rock=rock,gravel=gravel,path=np.maximum(path,edge*.8),bare=np.maximum(lane,quay),wet=wet,shade=shade(x,y),mown=mown(x,y)*ss(.1,.6,mead),mead=mead)
def ss1(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def factor(F,m,x,y,N):
    p=1.
    for k,a,b,sg,w in F:
        if k[0]=='n' and ':' in k:
            if k not in N: z,q=k[1:].split(':'); N[k]=cloud(x,y,float(z),int(q))
            v=N[k]
        else: v=m[k]
        t=ss1(a,b,v); p=p*((1-w*t) if sg=='-' else (1-w)+w*t)
    return p
def grow(ex,ey,look,reach=420.):
    """all plants around a place. look(x,y) -> height, slope, masks"""
    out={}
    for j,R in enumerate(RULES):
        c=R['cell']; r0,r1=R['ring'][0],min(R['ring'][1],reach)
        if r1<=r0: continue
        I=np.arange(int(np.floor((ex-r1)/c)),int(np.floor((ex+r1)/c))+1); J=np.arange(int(np.floor((ey-r1)/c)),int(np.floor((ey+r1)/c))+1); I,J=(a.ravel() for a in np.meshgrid(I,J)); h=h32(I,J,1000+j); x,y=(I+rnd(h,1))*c,(J+rnd(h,2))*c; d=np.hypot(x-ex,y-ey); k=(d>=r0)&(d<r1)&(rnd(h,3)<R['p']); I,J,h,x,y=I[k],J[k],h[k],x[k],y[k]
        z,gx,gy,m=look(x,y); m['slope']=np.hypot(gx,gy); N={}; p=R['p']*factor(R['f'],m,x,y,N)*(np.isfinite(z)&(z>.12)); k=rnd(h,3)<p; I,J,h,x,y,z,gx,gy=(a[k] for a in(I,J,h,x,y,z,gx,gy)); m={a:b[k] for a,b in m.items()}
        s=(R['scale'][0]+(R['scale'][1]-R['scale'][0])*rnd(h,4))*factor(R['size'],m,x,y,{}); kd=np.minimum((rnd(h,5)*len(R['kinds'])).astype(int),len(R['kinds'])-1); t=2*np.pi*rnd(h,6)
        # stands across the slope (lean) with a little tilt of its own
        nx,ny=-gx*R['lean'],-gy*R['lean']; ln=np.sqrt(nx*nx+ny*ny+1); up=np.stack([nx/ln+(rnd(h,7)-.5)*2*R['tilt'],ny/ln+(rnd(h,8)-.5)*2*R['tilt'],1/ln],-1); up/=np.linalg.norm(up,axis=-1,keepdims=True); a=np.stack([np.cos(t),np.sin(t),np.zeros(len(t))],-1); a-=up*(a*up).sum(-1,keepdims=True); a/=np.linalg.norm(a,axis=-1,keepdims=True); b=np.cross(up,a); P=np.stack([x,y,z],-1)-up*(R['sink']*s)[:,None]; Q=np.concatenate([np.stack([a,b,up],-1)*s[:,None,None],P[:,:,None]],-1)
        for q in range(len(R['kinds'])):
            i=kd==q
            if i.any(): out.setdefault(R['kinds'][q],[]).append(Q[i])
        print('  %-10s'%R['name'],len(x),flush=True)
    return {k:np.concatenate(v).astype(np.float32) for k,v in out.items()}
def rules():
    """the rules as plain text for the game (core/gl_cover.h)"""
    n=lambda a:('%.6g'%a); o=['# what grows on the ground, written by tool/cover.py; read by core/gl_cover.h','# layer name cell from to chance smallest biggest sink lean tilt | factor or size: mask from to +/- how much; n7:402 = random hills of 7 m, number 402']
    for R in RULES: o+=['layer '+' '.join([R['name']]+[n(a) for a in(R['cell'],*R['ring'],R['p'],*R['scale'],R['sink'],R['lean'],R['tilt'])]),'kinds '+' '.join(R['kinds'])]+['factor '+' '.join([f[0],n(f[1]),n(f[2]),f[3],n(f[4])]) for f in R['f']]+['size '+' '.join([f[0],n(f[1]),n(f[2]),f[3],n(f[4])]) for f in R['size']]
    f=__file__.rsplit('/',2)[0]+'/data/cover.txt'; open(f,'w').write('\n'.join(o)+'\n'); print('rules',len(RULES),os.path.getsize(f),'bytes')
def sample(f):
    """a made up hill with paths and rocks: the test in C++ grows the same place and compares"""
    def look(x,y): z=30+4*np.sin(x*.05)+3*np.cos(y*.07); gx,gy=.2*np.cos(x*.05),-.21*np.sin(y*.07); w=lambda a,b,c:np.clip(np.sin(x*a+b)*np.cos(y*c)*1.4,0,1); return z,gx,gy,dict(rock=w(.31,1,.27),gravel=w(.23,2,.19),path=w(.17,3,.29),bare=w(.11,4,.13)*.2,wet=w(.2,5,.2),shade=w(.09,0,.08),mown=w(.05,2,.06),mead=w(.04,1,.03))
    o=[]
    for j,R in enumerate(RULES):
        c=R['cell']; I=np.arange(int(np.ceil(-30/c)),int(np.ceil(50/c))); J=np.arange(int(np.ceil(100/c)),int(np.ceil(170/c))); I,J=(a.ravel() for a in np.meshgrid(I,J)); h=h32(I,J,1000+j); x,y=(I+rnd(h,1))*c,(J+rnd(h,2))*c; z,gx,gy,m=look(x,y); m['slope']=np.hypot(gx,gy); p=R['p']*factor(R['f'],m,x,y,{}); k=rnd(h,3)<p; s=(R['scale'][0]+(R['scale'][1]-R['scale'][0])*rnd(h,4))*factor(R['size'],m,x,y,{}); kd=np.minimum((rnd(h,5)*len(R['kinds'])).astype(int),len(R['kinds'])-1); o+=['%d %d %.6f %.6f %.6f'%(j,a,b,c_,d) for a,b,c_,d in zip(kd[k],x[k],y[k],s[k])]
    open(f,'w').write('\n'.join(o)+'\n'); print('sample',len(o))
if __name__=='__main__':
    w=sys.argv[1]; t0=time.time()
    if w=='rules': rules()
    if w=='sample': sample(sys.argv[2])
    if w=='eye':
        ex,ey=float(sys.argv[2]),float(sys.argv[3]); re_=float(sys.argv[4]) if len(sys.argv)>4 else 420.; T_=Tiles(); sh=Shade((ex-460,ey-460,ex+460,ey+460))
        def look(x,y): z,gx,gy,M=T_(x,y); return z,gx,gy,layers_of(M,x,y,sh)
        o=grow(ex,ey,look,re_); f=sys.argv[5] if len(sys.argv)>5 else PL+'cover.npz'; np.savez(f,**o); print('plants',sum(len(v) for v in o.values()),'kinds',len(o),round(time.time()-t0,1),'s')
