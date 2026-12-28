"""every stone of the quay and of the village streets: blocks of the edge, the old wall below them, stairs, slabs, setts, kerbs, the trough of the fountain. Runs outside of Blender:
venv/bin/python st_quay_stone.py [names]   -> geo/st_quay_stone.npz (all models: v f m and the layers a mead edge path wet)
Layers: a = tone of the stone, mead = moss, edge = dirt of the joints, path = rust, wet = the band above the water (.5) and the slime below it (1)"""
import sys,os,math; sys.dont_write_bytecode=True; HT=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,HT); from stone import *; import json
OUTZ=W0+'b3d/geo/st_quay_stone.npz'; LAY=('a','mead','edge','path','wet'); sst=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def rock(g,lo,hi,r=.02,rough=.004,cell=.03,chips=0,split=0.,out=(1,1,1),taper=0.,wob=.003,fine=.0012):
    """one hewn stone with worn edges. rough: how far the faces are from flat; split: broken faces as deep as this on the sides; chips: how many corners and edges have come off; out: scale of the wobble per axis; taper: narrower towards the foot"""
    lo,hi=np.asarray(lo,float),np.asarray(hi,float); d=hi-lo; r=min(r,d.min()*.45); n=[max(int(round((q-2*r)/cell)),1)+1 for q in d]; lin=lambda a,b,k:np.r_[a,a+r*.14,a+r*.42,np.linspace(a+r,b-r,k),b-r*.42,b-r*.14,b]; ax_=[lin(a,b,k) for a,b,k in zip(lo,hi,n)]; V,F,m=[],[],0
    for ax in range(3):
        k=[i for i in(0,1,2) if i!=ax]; u,w=np.meshgrid(ax_[k[0]],ax_[k[1]],indexing='ij'); a,b=u.shape; i=np.arange(a*b).reshape(a,b); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
        for sg in(0,1): p=np.empty(u.shape+(3,)); p[...,ax]=ax_[ax][-sg]; p[...,k[0]]=u; p[...,k[1]]=w; V.append(p.reshape(-1,3)); qq=q if (sg==1)!=(ax==1) else q[:,::-1]; F.append(np.concatenate([qq[:,[0,1,2]],qq[:,[0,2,3]]])+m); m+=a*b
    v=np.concatenate(V); f=np.concatenate(F); key=np.round((v-lo)/1e-5).astype(np.int64); key=(key[:,0]<<42)|(key[:,1]<<21)|key[:,2]; _,ix,inv=np.unique(key,return_index=True,return_inverse=True); v=v[ix]; f=inv.reshape(-1)[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
    c=(lo+hi)/2; h=d/2; e=v-c; inn=np.clip(e,-(h-r),h-r); o=e-inn; l=np.linalg.norm(o,axis=1,keepdims=True); nn=o/np.maximum(l,1e-9); v=c+inn+nn*np.minimum(l,r); t=(v[:,2]-lo[2])/d[2]; v[:,:2]=c[:2]+(v[:,:2]-c[:2])*(1-taper*(1-t))[:,None]
    x=v+g.uniform(0,900,3); N=lambda s,oc,sd:fbm(x[:,0],x[:,1],x[:,2],scale=s,oct=oc,seed=sd); w=N(.35,4,95)*rough+N(.055,4,96)*rough*.45+N(.016,2,97)*fine
    if split: w=w+(ridged(x[:,0],x[:,1],x[:,2],scale=.22,oct=5,seed=91)-.45)*split*np.clip(1.15-np.abs(nn[:,2])*1.6,0,1)
    v=v+nn*w[:,None]*np.asarray(out); k=g.normal(0,wob,3)*[1,1,.6]; v=v+k
    for j in range(chips):                                                             # a flake is gone: everything beyond a plane falls back to it
        a=int(g.integers(0,3)); s=np.where(g.random(3)<.5,-1.,1.); s[2]=1. if g.random()<.85 else -1.; p=c+h*s; p[a]=c[a]+h[a]*g.uniform(-.95,.95); no=s*g.uniform(.55,1.,3); no[a]*=g.uniform(0,.55); no/=np.linalg.norm(no); dp=g.uniform(.010,.034)*(1+(g.random()<.2)*.7); y=v-p+no*dp; far=np.linalg.norm(y-(y@no)[:,None]*no,axis=1); lim=dp*(3.2+2.*N(.05,3,98)); q=(y@no)+N(.03,3,99)*.004; v=v-no*(np.maximum(q,0)*sst(lim,lim*.5,far))[:,None]
    return v,f
class Pile:
    """the stones of one model"""
    def __init__(s,seed): s.g=np.random.default_rng(seed); s.V,s.F,s.M,s.A=[],[],[],[]; s.n=0
    def put(s,v,f,m=0,a=None,**lay):
        n=len(v); z=np.zeros((n,5),np.float32); z[:,0]=s.g.random() if a is None else a
        for k,q in lay.items(): z[:,LAY.index(k)]=np.clip(q,0,1)
        s.V.append(v); s.F.append(f+s.n); s.M.append(np.full(len(f),m)); s.A.append(z); s.n+=n
    def sheet(s,X,m=1,flip=False,**lay): X=np.asarray(X,float); a,b=X.shape[:2]; i=np.arange(a*b).reshape(a,b); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); q=q[:,::-1] if flip else q; s.put(X.reshape(-1,3),np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]),m,**{k:np.asarray(v).ravel() for k,v in lay.items()})
    def done(s,err=.0012,cut=None):
        v,f,m,A=np.concatenate(s.V).astype(float),np.concatenate(s.F).astype(np.int64),np.concatenate(s.M),np.concatenate(s.A)
        if cut is not None: k=~cut(v[f].mean(1)); f,m=f[k],m[k]
        p=v[f]; fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); no=np.zeros_like(v); [np.add.at(no,f[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; at_=np.concatenate([no,A[:,1:]*.5],1).astype(np.float32).copy(); V,F,M,L=[],[],[],[]; n=0
        for j in np.unique(m):
            q=f[m==j]; o=np.empty(q.size,np.uint32); r=np.zeros(1,np.float32); c=mo.simplify_with_attributes(o,q.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),at_,np.r_[np.full(3,.004),np.full(4,.004)].astype(np.float32),target_index_count=0,target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); q=o[:c].reshape(-1,3); u=np.unique(q); k=np.zeros(len(v),np.int64); k[u]=np.arange(len(u)); V.append(v[u]); F.append(k[q]+n); M.append(np.full(len(q),j)); L.append(A[u]); n+=len(u)
        return dict(v=np.concatenate(V).astype(np.float32),f=np.concatenate(F).astype(np.int32),m=np.concatenate(M).astype(np.int32),l=np.concatenate(L).astype(np.float32))
def nz(v,s,sd,o=0.): x=np.asarray(v,float)+np.asarray(o); return fbm(x[...,0].ravel(),x[...,1].ravel(),x[...,2].ravel(),scale=s,oct=4,seed=sd).reshape(x.shape[:-1])
MO={}                                                                                 # name -> model
def own(n):
    def w(fn): MO[n]=fn; return fn
    return w
# ---- the edge. x along it, y to the water, z = 0 at the level of the water for the wall, at the top for the blocks
BL=(1.0,1.12,1.22,1.34,1.42,1.50,1.58,1.66,1.76,1.86,1.98,2.18,1.46,1.62); BW,BH=.50,.30
def block(i):
    g=np.random.default_rng(100+i); s=Pile(100+i); L=BL[i]; h=BH+g.uniform(-.015,.02); w=[-BW/2-g.uniform(0,.012),BW/2+g.uniform(-.008,.012)]; parts=[(-L/2,L/2)] if i!=12 else [(-L/2,.17),(.177,L/2)]
    for k,(a,b) in enumerate(parts):
        v,f=rock(g,(a,w[0],-h),(b,w[1],0),r=(.030,.024,.036)[i%3],rough=.0065,cell=.026,chips=(2,4,3,6,2,5,3,7,4,2,5,4,6,8)[i],split=.010)
        if i==12 and k: v[:,2]-=.012+.01*(v[:,0]-.17)
        v[:,2]-=.006*np.exp(-((v[:,1]-.08)/.16)**2)*(v[:,2]>-.05)                       # trodden
        ex=np.minimum(v[:,0]-a,b-v[:,0]); ey=v[:,1]-w[0]; o=g.uniform(0,90,3); q=nz(v,.13,51,o); top=v[:,2]>-.035; moss=np.where(top,np.maximum(sst(.05,.0,ex),sst(.075,.0,ey))*sst(-.25,.35,q),sst(.06,.01,ex)*.9*sst(-.4,.3,q)); moss=np.maximum(moss,sst(.42,.66,nz(v,.30,52,o))*.8); dirt=np.maximum(sst(.05,0,ex),np.where(top,0,.35+.5*sst(-.1,-.28,v[:,2]))); s.put(v,f,0,mead=moss,edge=dirt,path=sst(.55,.75,nz(v*[1,1,.12],.06,53,o))*.35*(v[:,1]>.2))
    return s.done(.0009)
for i in range(len(BL)): MO['block_%02d'%i]=lambda i=i:block(i)
LEV=(1.02,.71,.36,-.02,-.42,-.84,-1.30); BAT=.10; FACE=.205                               # courses of the wall, its slope, its face below the blocks
def yface(z): return FACE+(1.02-np.asarray(z,float))*BAT
def slime(v): return np.clip(.55*sst(.42,.20,v[...,2]+.16*nz(v*[1,1,.35],.22,61))+.45*sst(.07,-.10,v[...,2]+.05*nz(v,.09,62)),0,1)
WL=(.52,.66,.78,.92,1.08,.60)
def wallstone(c,i):
    g=np.random.default_rng(1000+c*40+i); s=Pile(1000+c*40+i); L=WL[i]; z1,z0=LEV[c],LEV[c+1]; ga=.008; zc=[(z0+ga,z1-ga)] if not(i==5 and c<4) else [(z0+ga,z0+.5*(z1-z0)-.006),(z0+.5*(z1-z0)+.006,z1-ga)]
    for a,b in zc:
        v,f=rock(g,(-L/2+ga,-.12,a),(L/2-ga,.0,b),r=.030,rough=.016,cell=.030,chips=5,split=.040,out=(.5,1,.5),wob=.006); v[:,1]+=yface(v[:,2])+g.uniform(-.012,.012); e=np.minimum(np.minimum(v[:,0]+L/2,L/2-v[:,0]),np.minimum(v[:,2]-a,b-v[:,2])); o=g.uniform(0,90,3); wet=slime(v+[o[0],0,0]); s.put(v,f,0,mead=np.maximum(sst(.05,.0,e)*.85,sst(.2,.6,nz(v,.17,63,o)))*sst(-.35,.3,nz(v,.09,64,o))*(1-.5*wet)*sst(-.1,.25,v[:,2]),edge=.35+.6*sst(.05,.0,e),wet=wet,path=sst(.5,.7,nz(v*[1,1,.10],.07,65,o))*.5*sst(-.1,.2,v[:,2]))
    y=lambda q:yface(q[:,2])-.095
    return s.done(.0014,cut=lambda q:q[:,1]<y(q))
for c in range(6):
    for i in range(6): MO['wall_%d%d'%(c,i)]=lambda c=c,i=i:wallstone(c,i)
@own('back')
def back():
    """earth and mortar behind the joints, 2.2 m long"""
    s=Pile(480); x=np.linspace(-1.1,1.1,34); P=[(-.27,1.300),(-.10,1.302),(.08,1.300),(.155,1.296),(.158,1.02)]+[(yface(z)-.050,z) for z in np.linspace(1.0,-1.4,20)]; X=np.array([[(u,y,z) for u in x] for y,z in P]); w=nz(X,.09,64); X[...,1]+=w*.012*(X[...,2]<1.2); s.sheet(X,0,flip=True,mead=np.where(X[...,2]>1.2,.62+w*.7,np.clip(.45+w,0,1)*sst(-.1,.3,X[...,2])),edge=np.where(X[...,2]>1.2,.2,.7),wet=slime(X),a=.5); return s.done(.001)
# ---- small paving. zero = the ground, x along the row
def setts(s,x0,x1,y0,y1,l=.105,w=.10,top=.016,crown=None,seedy=0,gap=.010,moss=.6,dome=.010,miss=0.):
    """rows of small hewn stones between two lines, the joints of neighbours never in one line; crown(y) = height"""
    g=s.g; ny=max(int(round((y1-y0)/w)),1); hw=(y1-y0)/ny
    for j in range(ny):
        x=x0; k=0; ya=y0+j*hw; stop=x1; e=[x0]
        while True:
            q=l*g.uniform(.80,1.25)*(.62 if not k and j%2 else 1.)
            if stop-(e[-1]+q)<l*.55: break
            e.append(e[-1]+q); k+=1
        e.append(stop)
        for a,b in zip(e[:-1],e[1:]):
            if miss and g.random()<miss: continue
            yc=ya+hw/2; h=(crown(yc) if crown else top)+g.normal(0,.0022); v,f=rock(g,(a+gap/2,ya+gap/2,h-.075),(b-gap/2,ya+hw-gap/2,h),r=.014,rough=.0045,cell=.030,chips=0,split=.004,taper=.10,wob=.0015); c=np.array([(a+b)/2,yc]); d=np.linalg.norm((v[:,:2]-c)/[(b-a)/2,hw/2],axis=1); v[:,2]-=dome*np.clip(d-.25,0,2)**2*.55*(v[:,2]>h-.03); t=g.normal(0,.018,2); v[:,2]+=(v[:,:2]-c)@t; low=sst(h-.002,h-.022,v[:,2]); s.put(v,f,0,mead=low*moss*g.uniform(.2,1.1),edge=.15+.85*low)
def bed(s,x0,x1,y0,y1,z=.004,crown=None,moss=.4,n=.05,over=.0):
    """sand, earth and moss between the stones"""
    x=np.r_[x0-.028,x0-.004,np.linspace(x0,x1,max(int((x1-x0)/n),2)+1),x1+.004,x1+.028]; y=np.linspace(y0,y1,max(int((y1-y0)/n),2)+1); X,Y=np.meshgrid(x,y,indexing='ij'); P=np.stack([X,Y,0*X],-1); q=nz(P,.07,71,s.g.uniform(0,90,3)); P[...,2]=(crown(Y)-.011 if crown else z)+q*.0035-.0055*((X<x0-.01)|(X>x1+.01)); s.sheet(P,1,mead=np.clip(moss+.9*q,0,1),a=.5)
def strip(name,k,fn):
    for i in range(k): MO['%s_%d'%(name,i)]=lambda i=i,fn=fn:(lambda s:(fn(s,i),s.done(.0016,cut=lambda q:q[:,2]<-.055))[1])(Pile(hash_(name)+i))
def hash_(n): return 2000+sum(ord(c)*(j+3) for j,c in enumerate(n))*50
strip('rim',5,lambda s,i:(setts(s,-.5,.5,-.24,.24,top=.018,miss=.02),bed(s,-.5,.5,-.27,.27,z=.007,moss=.55)))                  # four rows behind the blocks of the edge
GUT=lambda y:.010+.010*(np.asarray(y)/.115)**2
strip('gutter',5,lambda s,i:(setts(s,-.5,.5,-.115,.115,l=.13,w=.115,crown=GUT,moss=.35,miss=.03),bed(s,-.5,.5,-.12,.12,crown=GUT,moss=.15)))
RUN=lambda y:.007+.013*np.clip(np.abs(np.asarray(y))/.13,0,1)**2
strip('runnel',5,lambda s,i:(setts(s,-.5,.5,-.18,.18,l=.17,w=.12,crown=RUN,moss=.5),bed(s,-.5,.5,-.19,.19,crown=RUN,moss=.4)))
strip('sett',4,lambda s,i:(setts(s,-.5,.5,-.25,.25,top=.020,moss=.5,miss=.015),bed(s,-.5,.5,-.26,.26,z=.008,moss=.35)))         # half a metre of pavement
def pebbles(s,i):
    """round stones of the lake set on edge: the strip along the walls of the houses where the rain drips"""
    g=s.g; P=[]; bed(s,-.5,.5,-.25,.25,z=.006,moss=.6)
    for _ in range(5000):
        a,b=g.uniform(.030,.062),g.uniform(.020,.036); p=np.array([g.uniform(-.5,.5),g.uniform(-.235,.235)]); r=(a+b)/2*.80
        if all(np.hypot(*(p-q))>r+w for q,w in P): P.append((p,r)); n=14; u,w=np.meshgrid(np.linspace(0,2*np.pi,n+1)[:-1],np.linspace(.0,np.pi*.62,7),indexing='ij'); d=np.stack([np.cos(u)*np.sin(w),np.sin(u)*np.sin(w),np.cos(w)],-1); an=g.uniform(0,3.14) if g.random()<.3 else g.normal(1.57,.35); h=g.uniform(.020,.036); q=d*[a,b,.045]*(1+.12*nz(d,.9,72,g.uniform(0,90,3)))[...,None]; q=np.stack([q[...,0]*math.cos(an)-q[...,1]*math.sin(an)+p[0],q[...,0]*math.sin(an)+q[...,1]*math.cos(an)+p[1],q[...,2]+h-.045],-1); q=np.concatenate([q,q[:1]]); low=sst(h-.012,h-.035,q[...,2]); s.sheet(q,0,flip=True,mead=low*g.uniform(.2,1.),edge=.1+.9*low,a=g.random())
strip('pebble',4,pebbles)
# ---- slabs of the bands and kerbs
SL=((1.02,.40),(.86,.40),(1.18,.40),(.70,.40),(.95,.40),(1.10,.40))
def slab(i):
    g=np.random.default_rng(300+i); s=Pile(300+i); L,w=SL[i]; v,f=rock(g,(-L/2,-w/2,-.075),(L/2,w/2,0),r=.012,rough=.004,cell=.030,chips=(1,3,2,5,2,4)[i],split=.003,wob=.0015); top=v[:,2]>-.02; v[:,2]-=.0035*np.exp(-(v[:,1]/.12)**2)*top; e=np.minimum(L/2-np.abs(v[:,0]),w/2-np.abs(v[:,1])); o=g.uniform(0,90,3); s.put(v,f,0,mead=sst(.022,0,e)*sst(-.2,.4,nz(v,.12,51,o))+.5*sst(.5,.8,nz(v,.2,52,o)),edge=sst(.028,.0,e)); x,y=np.linspace(-L/2-.012,L/2+.012,9),np.linspace(-w/2-.012,w/2+.012,5); X,Y=np.meshgrid(x,y,indexing='ij'); s.sheet(np.stack([X,Y,0*X-.0085],-1),1,mead=np.full(X.shape,.55),a=.5); return s.done(.0009,cut=lambda q:q[:,2]<-.05)
for i in range(6): MO['slab_%d'%i]=lambda i=i:slab(i)
KL=(1.,1.,1.,1.,1.,1.,.5,.5,.333)
def kerb(i):
    """x along the street, y away from it, top at 0"""
    g=np.random.default_rng(400+i); s=Pile(400+i); L=KL[i]-.008; w=(.13,.125,.14,.135,.128,.145,.13,.135,.13)[i]; cut=[(-L/2,L/2)] if i!=3 else [(-L/2,-.09),(-.078,L/2)]
    for k,(a,b) in enumerate(cut):
        v,f=rock(g,(a,-w/2,-.22),(b,w/2,0),r=(.016,.024,.018,.020,.028,.014,.02,.022,.02)[i],rough=(.003,.005,.004,.005,.008,.004,.004,.005,.005)[i],cell=.024,chips=(2,3,7,6,4,2,3,5,3)[i],split=(.004,.006,.006,.008,.018,.004,.006,.012,.006)[i],wob=.002)
        if k: v[:,2]-=.014-.03*(v[:,0]+.08); v[:,1]+=.012
        o=g.uniform(0,90,3); low=sst(-.03,-.085,v[:,2]); ex=np.minimum(v[:,0]-a,b-v[:,0]); s.put(v,f,0,mead=np.maximum(np.maximum(sst(.03,0,ex),low*.8)*sst(-.3,.3,nz(v,.10,51,o)),(.75 if i in(1,4) else .3)*sst(.25,.6,nz(v,.16,52,o))),edge=np.maximum(low,.25+.5*sst(.02,0,ex)),path=.4*sst(.4,.7,nz(v*[1,1,.2],.05,53,o))*(v[:,1]<0))
    return s.done(.0008,cut=lambda q:q[:,2]<-.19)
for i in range(len(KL)): MO['kerb_%d'%i]=lambda i=i:kerb(i)
# ---- the stairs into the water: they go down towards +x in front of the wall
SN,SR,ST_,SW=9,.176,.33,1.12
@own('stairs')
def stairs():
    s=Pile(500); g=s.g; y0,y1=.262,.262+SW
    for k in range(SN):
        z=1.325-(k+1)*SR; x0=k*ST_
        for a,b in(((y0,y0+.62),(y0+.626,y1)) if k%2 else ((y0,y1),)): v,f=rock(g,(x0-.03,a,z-SR+.004),(x0+ST_-.002+.03*(k==SN-1),b+.02*(b==y1),z),r=.022,rough=.005,cell=.032,chips=4,split=.010); v[:,2]-=.012*np.exp(-((v[:,1]-(y0+y1)/2)/.30)**2)*(v[:,2]>z-.03)*sst(0,.1,v[:,0]-x0); o=g.uniform(0,90,3); wet=slime(v); s.put(v,f,0,mead=np.maximum(sst(.05,0,v[:,0]-x0),sst(.06,.0,v[:,1]-y0))*sst(-.2,.35,nz(v,.1,51,o))*(1-.6*wet),edge=.2+.7*sst(.04,0,v[:,0]-x0),wet=wet)
    for k in range(SN):                                                             # nothing to see through below the steps
        z=1.325-(k+1)*SR-SR; v,f=rock(g,(k*ST_-.02,y1-.36,z-.40),((k+1)*ST_,y1-.030,z+.01),r=.022,rough=.010,cell=.040,chips=2,split=.02); wet=slime(v); s.put(v,f,0,mead=.4*(1-wet),edge=np.full(len(v),.75),wet=wet)
    for z1,z0 in((.97,.60),(.60,.24),(.24,-.16),(-.16,-.62),(-.62,-1.36)):              # the end below the first step
        x=y0
        while x<y1-.10: l=min(g.uniform(.35,.6),y1-.05-x); l=y1-.05-x if y1-.05-x-l<.2 else l; v,f=rock(g,(.03,x+.006,z0+.006),(.30,x+l-.006,z1-.006),r=.026,rough=.014,cell=.038,chips=3,split=.03,out=(1,.5,.5)); o=g.uniform(0,90,3); wet=slime(v); s.put(v,f,0,mead=sst(.0,.5,nz(v,.12,63,o))*(1-wet)*.8,edge=np.full(len(v),.6),wet=wet); x+=l
    top=lambda x:1.325-(np.clip(np.floor(x/ST_),-1,SN-1)+2)*SR; X1=SN*ST_
    for j,(z1,z0) in enumerate(zip((.97,.62,.28,-.08,-.46,-.88),(.62,.28,-.08,-.46,-.88,-1.36))):                              # masonry under them: side to the lake and the foot
        for wall_ in(0,1):
            q=0. if not wall_ else y0; end=X1 if not wall_ else y1; x=-g.uniform(0,.3)*(1-wall_)+q
            while x<end-.05:
                l=min(g.uniform(.45,.95),end-x); l=end-x if end-x-l<.25 else l; mid=x+l/2; xx=mid if not wall_ else X1-.05; zt=min(z1,top(min(x+l-.02,X1-.01) if not wall_ else xx)-.0)
                if zt-z0>.07:
                    a=max(x,q); d=.03*(1.-.5*(z0+z1))
                    v,f=rock(g,(a+.006,-.22,z0+.006),(x+l-.006,0,zt-.006),r=.028,rough=.014,cell=.036,chips=4,split=.032,out=(.5,1,.5)); v[:,1]+=.05*(1-v[:,2])*.5
                    v=np.stack([v[:,0],v[:,1]+y1-.02,v[:,2]],1) if not wall_ else np.stack([v[:,1]+X1-.02,v[:,0]*-1+y0+y1,v[:,2]],1); o=g.uniform(0,90,3); wet=slime(v); s.put(v,f,0,mead=sst(.0,.5,nz(v,.12,63,o))*(1-wet)*.8,edge=np.full(len(v),.6),wet=wet)
                x+=l
    return s.done(.002)
# ---- trough and pillar of the fountain, hewn from one stone each: x along the trough, zero = the ground
TL,TW,TH=2.30,.86,.56
@own('trough')
def trough():
    s=Pile(600); g=s.g; n=lambda a,b,c:np.linspace(a,b,max(int(abs(b-a)/c),1)+1)
    def loop(l,w,r,m=20):                                                              # an outline with round corners, the same number of points everywhere
        P=[]; 
        for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            t=np.linspace(0,np.pi/2,m)+k*np.pi/2; P.append(np.c_[sx*(l/2-r)+r*np.cos(t),sy*(w/2-r)+r*np.sin(t)])
        P=np.concatenate(P); q=[]; 
        for a,b in zip(P,np.roll(P,-1,0)): d=np.linalg.norm(b-a); k=max(int(d/.035),1) if d>.06 else 1; q+=[a+(b-a)*i/k for i in range(k)]
        return np.array(q)
    base=loop(1.,1.,.0001,2); prof=[(-.10,-.10,.06),(-.06,-.06,.08),(.0,-.02,.08)]
    def ring(dl,dw,r,z,N=260):
        P=loop(TL+dl,TW+dw,r); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.vstack([P,P[:1]]),axis=0),axis=1))]; a=np.arctan2(P[:,1]/(TW+dw),P[:,0]/(TL+dl)); u=np.linspace(0,d[-1],N+1); Q=np.vstack([P,P[:1]]); return np.c_[np.interp(u,d,Q[:,0]),np.interp(u,d,Q[:,1]),np.full(N+1,z)]
    R=[ring(-.05,-.05,.07,-.06)]+[ring(-.05+.05*(z/TH),-.05+.05*(z/TH),.07,z) for z in np.linspace(-.02,TH-.05,16)]+[ring(.004,.004,.07,TH-.03),ring(-.004,-.004,.066,TH-.012),ring(-.024,-.024,.055,TH-.002),ring(-.05,-.05,.05,TH)]+[ring(-.05-.18*t,-.05-.18*t,.05,TH) for t in(.33,.66,1.)]+[ring(-.25,-.25,.05,TH-.004),ring(-.265,-.265,.05,TH-.022)]+[ring(-.27-.07*t,-.27-.07*t,.055,TH-.03-(TH-.17)*t) for t in np.linspace(0,1,9)]+[ring(-.40,-.40,.05,.115),ring(-.6,-.6,.05,.11),ring(-.78,-.78,.03,.11)]
    X=np.array(R); o=np.array([3.,7.,1.]); d=nz(X,.40,95,o)*.010+nz(X,.07,96,o)*.005; e=np.gradient(X,axis=0); t=np.gradient(X,axis=1); no=np.cross(t,e); no/=np.linalg.norm(no,axis=-1,keepdims=True)+1e-9; X=X+no*d[...,None]; X[:,-1]=X[:,0]; z=X[...,2]; inn=np.arange(len(R))>=len(R)-13; wet=np.where(inn[:,None],sst(.47,.40,z),0)*1.; out=~inn[:,None]*1.
    s.sheet(X,0,flip=False,mead=np.clip(out*(sst(.16,.0,z)+.7*sst(.1,.5,nz(X,.16,63,o)))+.5*sst(.3,.6,nz(X,.1,64,o)),0,1),edge=np.clip(out*sst(.25,0,z)+.2,0,1),wet=wet,path=sst(.3,.6,nz(X*[1,1,.1],.05,65))*.3*out,a=.42); s.sheet(np.stack([X[-1],X[-1]*[0,0,1]],0),0,wet=np.ones((2,X.shape[1])),a=.42); return s.done(.0010)
@own('pillar')
def pillar():
    s=Pile(610); g=s.g
    for lo,hi,r in(((-.21,-.21,-.1),(.21,.21,.22),.03),((-.155,-.155,.22),(.155,.155,1.52),.035),((-.20,-.20,1.52),(.20,.20,1.64),.03),((-.13,-.13,1.64),(.13,.13,1.78),.05)): v,f=rock(g,lo,hi,r=r,rough=.005,cell=.032,chips=3,split=.004,wob=.001); o=g.uniform(0,90,3); s.put(v,f,0,a=.42,mead=np.maximum(sst(.25,.0,v[:,2]),.8*sst(.1,.55,nz(v,.15,63,o))),edge=.2+.5*sst(.3,0,v[:,2]),wet=.5*sst(.05,.0,np.abs(v[:,0]))*(v[:,1]>.1)*(v[:,2]<1.1))
    return s.done(.0010)
@own('doorstep')
def doorstep():
    s=Pile(620); v,f=rock(s.g,(-.62,-.17,0),(.62,.17,.17),r=.022,rough=.005,cell=.03,chips=4,split=.008); v[:,2]-=.012*np.exp(-(v[:,0]/.25)**2)*(v[:,2]>.12); s.put(v,f,0,mead=sst(.05,0,v[:,2])*.8,edge=sst(.08,0,v[:,2])); return s.done(.0009)
for i in range(3):                                                                       # low dry wall of a garden, 1.2 m a piece
    def low(i=i):
        s=Pile(700+i); g=s.g
        for j,(a,b) in enumerate(((-.12,.15),(.15,.33),(.33,.50))):
            for sd in(-1,1):
                x=-.6-g.uniform(0,.12)*(j%2); e=[max(x,-.6)]
                while .6-e[-1]>.42: e.append(e[-1]+g.uniform(.20,.40))
                e.append(.6)
                for p,q in zip(e[:-1],e[1:]): v,f=rock(g,(p+.004,-.02,a+.004),(q-.004,.165,b-.004+g.normal(0,.004)),r=.028,rough=.016,cell=.034,chips=3,split=.030,out=(.5,1,.6)); v[:,1]*=sd; f=f if sd>0 else f[:,::-1]; o=g.uniform(0,90,3); s.put(v,f,0,mead=np.clip(.75*sst(-.05,.5,nz(v,.13,63,o))+.5*sst(.15,0,v[:,2]),0,1),edge=np.full(len(v),.5))
        x=-.6
        for l in((.46,.38,.36),(.36,.50,.34),(.42,.34,.44))[i]: v,f=rock(g,(x+.004,-.205,.50),(x+l-.004,.205,.575+g.normal(0,.006)),r=.02,rough=.010,cell=.034,chips=4,split=.012); o=g.uniform(0,90,3); s.put(v,f,0,mead=sst(-.05,.45,nz(v,.16,63,o)),edge=np.full(len(v),.25)); x+=l
        return s.done(.0022)
    MO['lowwall_%d'%i]=low
for i,q in enumerate(((.95,.70,.62),(.70,.62,.45),(1.25,.85,.70),(.48,.40,.33))):       # big stones of the shore at both ends of the wall
    def big(q=q,i=i):
        s=Pile(800+i); h=np.array(q)/2; v,f=rock(s.g,-h,h,r=min(q)*.46,rough=.085,cell=.035,chips=7,split=.10,wob=0,fine=.002); v[:,2]+=h[2]*.45; o=s.g.uniform(0,90,3); s.put(v,f,0,mead=sst(-.1,.5,nz(v,.22,63,o))*sst(-.1,.35,v[:,2]),edge=.15+.5*sst(.1,-.1,v[:,2])); return s.done(.0022)
    MO['boulder_%d'%i]=big
if __name__=='__main__':
    import time; t=time.time(); Z=dict(np.load(OUTZ)) if len(sys.argv)>1 and os.path.exists(OUTZ) else {}; n=0
    for k,fn in MO.items():
        if len(sys.argv)>1 and not k.startswith(tuple(sys.argv[1:])): continue
        d=fn(); Z.update({k+'__'+q:v for q,v in d.items()}); n+=len(d['f']); (k[-1] in '0k' or k in('stairs','trough')) and print(k,len(d['f']),d['v'].min(0).round(2),d['v'].max(0).round(2),flush=True)
    np.savez(OUTZ,**Z); print('models',len(MO),'triangles now',n,round(time.time()-t),'s')
