"""every tree, bush and boulder of the valley on the finished ground: dense spruce woods, broadleaved trees low down and by the water, clearings, open views from railway and roads.
forest.py          place/forest.npz: names, kind, x, y, z, scale, turn, lean, lean (sorted by squares of 256 m)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from ground import *; import time,os; sys.path.insert(0,__file__.rsplit('/',1)[0]); from roads import height
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PL=W0+'game/place/'; GE=W0+'geo/'
NAMES_=['trees_sp%d'%k for k in range(8)]+['broad_bl0_lime','broad_bl1_maple','broad_bl2_apple','broad_bl3_pear','broad_bl4_young']+['plants_bu%d'%k for k in range(6)]+['plants_br%d'%k for k in range(5)]+['plants_namaqualand_boulder_0%d_LOD1'%k for k in range(2,7)]+['plants_rock_moss_set_01_rock0%d'%k for k in range(1,7)]+['plants_rock_moss_set_02_rock%02d'%k for k in range(7,14)]
HS=np.array([27,24,21.5,19,16,12.5,8.5,5.]); HB=np.array([10.6,8.5,4.7,6.7,4.2]); BL,BU,BR,ST=8,13,19,24
g=np.random.default_rng(2024)
def grid(x0,x1,y0,y1,st):
    X,Y=np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st*.87)); X=X+(np.arange(X.shape[0])[:,None]%2)*st/2; X=X+g.uniform(-.36,.36,X.shape)*st; Y=Y+g.uniform(-.36,.36,X.shape)*st; return X.ravel(),Y.ravel()
class Lines:
    """everything that must stay free: distance to the rim of roads, paths and track, the height there, and whether the place lies downhill of it"""
    def __init__(s,G):
        P=[];W=[];K=[];S=[]
        for k,(nm,l) in enumerate([*G.net.ways.items(),('rail',G.net.rail)]):
            x=l.s; on=np.ones(len(x),bool)
            if nm=='rail':
                for a,b in TUNNEL: on&=~((l.x>a+3)&(l.x<b-3))
            j=np.flatnonzero(on)[::max(int(1.5/l.h),1)]; P.append(l.P[j]); W.append(l.hw[j]); K.append(np.full(len(j),dict(path=0,track=1,road=2,rail=3)[getattr(l,'kind','rail')])); S.append(x[j]+k*5000.)
        for k,p in enumerate(G.net.plots): q=p.points(1.5); n=len(q); P.append(np.c_[q,np.full(n,p.z)]); W.append(np.full(n,2.2)); K.append(np.zeros(n)); S.append(np.full(n,k*5000.+2500))
        s.P,s.W,s.K,s.S=map(np.concatenate,(P,W,K,S)); s.t=cKDTree(s.P[:,:2])
    def __call__(s,x,y):
        d,i=s.t.query(np.stack([x,y],-1),distance_upper_bound=60.,workers=-1); ok=np.isfinite(d); i=np.where(ok,i,0); return np.where(ok,d,99.),np.where(ok,d-s.W[i],99.),np.where(ok,s.K[i],-1),np.where(ok,s.P[i,2],-1e4),s.S[i]
def main():
    t0=time.time(); say=lambda *a:print(*a,round(time.time()-t0,1),'s',flush=True); G=Ground(); LN=Lines(G); Hh=height(); B=np.load(V+'stream.npy'); KB=cKDTree(B[:,:2]); reach_=cKDTree(reach()); lk=np.load(V+'lakes2.npz'); OUT=[]; tarn=Grid((lk['tarn']>0).astype(np.float32),-3600.,-2600.,2.); K_=G.creek
    vil=lambda x,y:vin(x,y); inlake=lambda x,y:tarn(x,y)>.02
    def masks(x,y):
        d,A,k,zl,s=LN(x,y); return dict(d=d,A=A,k=k,zl=zl,s=s,ds=KB.query(np.stack([x,y],-1),distance_upper_bound=60.,workers=-1)[0],rc=G.rc(x,y),bed=K_['K'](x,y)*(1-K_['T'](x,y)))
    def free(m,h,x,y): need=np.where(m['k']==0,.8+.05*h,np.where(m['k']==1,1.2+.08*h,np.where(m['k']==2,1.6+.11*h,3.4+.06*h))); return (m['A']>need+g.random(len(h))*1.1)&(m['ds']>7.2+g.random(len(h))*2.5)&(m['bed']<.3)
    def views(m,z,h):
        """height that is allowed: open windows downhill of railway and roads, nothing that grows through a bridge"""
        lim=np.full(len(h),1e9); down=(z<m['zl']-1.)&(m['d']<46); w=fbm(m['s'],m['s']*0,scale=75.,oct=2,seed=833); win=np.where(m['k']==3,ss(-.22,-.08,w),np.where(m['k']==2,ss(-.06,.06,w),ss(.05,.18,w)*(m['k']==1))); q=down&(g.random(len(h))<win*.93)&(m['A']<44); lim=np.where(q,m['zl']+.6-z+.02*m['d'],lim); u=(m['A']<4.5)&(z<m['zl']-3.); return np.where(u,np.minimum(lim,m['zl']-z-2.2),lim)
    def put(kind,x,y,z,s,turn=None,a=None,b=None): n=len(x); OUT.append(np.stack([np.broadcast_to(kind,n).astype(float),x,y,z,s,g.uniform(0,6.2832,n) if turn is None else turn,np.zeros(n) if a is None else a,np.zeros(n) if b is None else b],-1))
    dense=lambda x,y:G.wood(x,y)*np.clip(1.06+fbm(x,y,scale=130,oct=3,seed=72)*.9,.2,1.15)*(1-ss(.10,.38,G.rc(x,y))*.97)
    # ---- woods
    x,y=grid(-3578,3578,-2554,5626,4.7); wx,wy=x+fbm(x,y,scale=19,oct=3,seed=651)*14,y+fbm(x,y,scale=19,oct=3,seed=652)*14; w=G.wood(wx,wy); n45=fbm(x,y,scale=45,oct=3,seed=71); p=w*np.clip(.92+n45*1.25,.12,1); dr=reach_.query(np.stack([x,y],-1),distance_upper_bound=1400.,workers=-1)[0]; full=dense(x,y); th=np.where(dr<440,1.,np.where(full>.42,1-ss(440,475,dr),.8)); th=th*np.interp(np.minimum(dr,1400),[140,420],[1.,.80]); k=(g.random(len(x))<p*th)&(np.maximum(inpoly(CORE,x,y),inpoly(FARM,x,y))<-3)&(vil(x,y)<-2)&(~inlake(x,y)); x,y,dr=x[k],y[k],dr[k]; say('places',len(x))
    m=masks(x,y); k=(g.random(len(x))<1-ss(.10,.38,m['rc'])*.97)&(m['A']>1.6)&(m['ds']>7.)&(m['bed']<.3); x,y,dr=x[k],y[k],dr[k]; m={a:b[k] for a,b in m.items()}; z=Hh(x,y); k=np.isfinite(z)&(z>1.1); x,y,z,dr=x[k],y[k],z[k],dr[k]; m={a:b[k] for a,b in m.items()}; say('ground',len(x))
    age=fbm(x,y,scale=70,oct=3,seed=72)+g.normal(0,.22,len(x)); i=7-np.clip(np.digitize(age,[-.42,-.28,-.14,0,.12,.26,.42]),0,7); s=g.uniform(.82,1.18,len(x))*(1-.45*ss(850,1400,z))*np.interp(np.minimum(dr,1400),[300,1400],[1.,1.16]); bp=ss(-.12,.30,fbm(x,y,scale=85,oct=3,seed=644)+.30*(1-ss(60,480,z))-.12+.25*(1-ss(12,45,m['ds'])))*(.10+.72*(1-ss(140,620,z))); bro=g.random(len(x))<bp
    ib=g.choice(2,len(x),p=[.52,.48]); sb=np.where(ib==0,g.uniform(1.15,1.85,len(x)),g.uniform(1.25,2.05,len(x)))*np.clip(1.05-.5*(age<-.2),.6,1); yg=bro&(g.random(len(x))<.17); ib=np.where(yg,4,ib); sb=np.where(yg,g.uniform(.8,1.5,len(x)),sb); h=np.where(bro,HB[ib]*sb,HS[i]*s); h*=.6+.4*ss(8,24,m['ds']); lim=views(m,z,h); cut_=h>lim; h=np.minimum(h,lim); ok=free(m,h,x,y)&(h>np.where(cut_,2.4,1.9))
    j=np.argmin(np.abs(HS[None]*1.-h[:,None]),1); near_=np.abs(HS[i]*s-h)>.12*h; i=np.where(near_,j,i); s=h/HS[i]; jb=np.where(h<4.6,4,np.where(ib==4,4,ib)); sb=h/HB[jb]; kind=np.where(bro,BL+jb,i); s=np.where(bro,sb,s); put(kind[ok],x[ok],y[ok],z[ok]-.12*s[ok]-.10,s[ok]); say('woods',int(ok.sum()),'broad',int((bro&ok).sum()),'kept low for the view',int((cut_&ok).sum()))
    # ---- small spruces on ledges of the crags near the lines
    x,y=grid(-3500,3500,-2500,5600,9.); m=masks(x,y); q=(m['rc']>.35)&(reach_.query(np.stack([x,y],-1),distance_upper_bound=700.)[0]<700)&(g.random(len(x))<.16*ss(-.1,.3,fbm(x,y,scale=30,oct=3,seed=655))+.02)&(m['A']>7); x,y=x[q],y[q]; z=Hh(x,y); q=np.isfinite(z)&(z>4); i=g.integers(5,8,len(x)); put(i[q],x[q],y[q],z[q]-.35,g.uniform(.55,1.,int(q.sum()))); say('ledges',int(q.sum()))
    # ---- around the great bridge as in the film
    q=np.load(GE+'trees.npz')['near']; x,y=q[:,0].astype(float),q[:,1].astype(float); k=(np.maximum(inpoly(CORE,x,y),inpoly(FARM,x,y))>=-3); q=q[k]; x,y=x[k],y[k]; m=masks(x,y); z=Hh(x,y); h=HS[q[:,3].astype(int)]*q[:,4]; k=free(m,h,x,y)&np.isfinite(z)&(np.abs(z-q[:,2])<4.); put(q[k,3],x[k],y[k],z[k]-.12*q[k,4]-.10,q[k,4],q[k,5]); say('film trees',int(k.sum()),'of',len(q))
    # ---- the lake village: spruces behind it, limes on the quay, fruit trees, garden bushes and hedges
    r=np.load(GE+'view_village.npz'); BX=np.array(list(__import__('village').pads(__import__('village').VILH+__import__('village').BOATH)))
    def off(x,y,c): return np.min([__import__('village').box_dist(x-DX,y-DY,*b) for b in BX],0)>c
    for nm,base,c in(('near_trees',0,2.6),('broad',BL,1.6),('bush',BU,.25)):
        q=r[nm]; x,y=q[:,0]+DX,q[:,1]+DY; z=Hh(x,y); m=masks(x,y); h=(HS[np.minimum(q[:,3].astype(int),7)] if base==0 else HB[q[:,3].astype(int)] if base==BL else np.full(len(q),1.7))*q[:,4]; k=np.isfinite(z)&(z>1.)&(vil(x,y)>-4)&off(x,y,c)&(m['A']>(.6 if base==BU else 1.+.05*h))&~((m['k']==3)&(m['A']<4+.06*h)); a=q.shape[1]>7; put(base+q[k,3],x[k],y[k],z[k]-.10-.05*q[k,4],q[k,4],q[k,5],q[k,6] if a else None,q[k,7] if a else None); say('village',nm,int(k.sum()),'of',len(q))
    q=np.array([(-205,470,1,.95),(-176,480,3,.9),(-189,509,0,1.),(-157,478,4,1.1),(-176,522,1,.8),(-204,512,2,1.),(-163,531,3,1.),(-150,502,0,.9),(-222,497,1,1.05),(-183,457,2,.8)],float); m=masks(q[:,0],q[:,1]); k=m['A']>1.2; put(BL+q[k,2],q[k,0],q[k,1],Hh(q[k,0],q[k,1])-.1,q[k,3])
    # ---- bushes: rims of the woods, wet places, steep banks
    x,y=grid(-3500,3500,-2500,5600,3.1); k=reach_.query(np.stack([x,y],-1),distance_upper_bound=210.,workers=-1)[0]<210; x,y=x[k],y[k]; k=(vil(x,y)<-2)&(inpoly(FARM,x,y)<0)&~inlake(x,y); x,y=x[k],y[k]; m=masks(x,y); sl=G.slope(x,y); w=G.wood(x,y); rim=ss(.05,.35,w)*(1-ss(.55,.95,w)); wet=1-ss(9,30,m['ds']); p=(.05+.22*ss(.0,.45,fbm(x,y,scale=16,oct=3,seed=407))+.30*wet+.12*ss(.5,1.1,sl)+.28*rim)*(1-ss(.1,.4,m['rc']))*(1-.8*ss(.5,.9,G.mead(x,y)))*.72; k=(g.random(len(x))<p)&(m['A']>np.where(m['k']==3,2.6,1.1))&(m['ds']>6.4)&(m['bed']<.3); x,y=x[k],y[k]; m={a:b[k] for a,b in m.items()}; z=Hh(x,y); s=g.uniform(.55,1.25,len(x)); tall=g.random(len(x))<.11*(1-ss(300,700,z)); lim=views(m,z,np.where(tall,8.,1.9)*s); k=np.isfinite(z)&(z>.9)&(np.where(tall,8.,1.8)*s<np.maximum(lim,2.2)); tall&=lim>9; k&=~tall|(m['A']>2.6); kind=np.where(tall,BR+g.integers(0,5,len(x)),BU+g.integers(0,6,len(x))); put(kind[k],x[k],y[k],z[k]-.06,np.where(tall,g.uniform(.6,1.1,len(x)),s)[k],None,g.normal(0,.05,int(k.sum())),g.normal(0,.05,int(k.sum()))); say('bushes',int(k.sum()),'small trees',int((k&tall).sum()))
    # ---- boulders: at the foot of the rocks, in the woods, a few in the meadows
    x,y=grid(-3500,3500,-2500,5600,2.6); k=reach_.query(np.stack([x,y],-1),distance_upper_bound=130.,workers=-1)[0]<130; x,y=x[k],y[k]; k=(vil(x,y)<-2)&(inpoly(FARM,x,y)<0)&~inlake(x,y); x,y=x[k],y[k]; m=masks(x,y); foot=np.max([G.rc(x+a*7,y+b*7) for a,b in((1,0),(-1,0),(0,1),(0,-1),(0,0))],0)*(1-ss(.2,.6,m['rc'])); p=.018+.05*ss(.1,.5,fbm(x,y,scale=12,oct=3,seed=409))+.16*foot; p*=1-.75*ss(.5,.9,G.mead(x,y)); k=(g.random(len(x))<p)&(m['A']>np.where(m['k']==3,2.4,.9))&(m['ds']>7.5)&(m['bed']<.3); x,y,foot=x[k],y[k],foot[k]; m={a:b[k] for a,b in m.items()}; r_=np.where(g.random(len(x))<.10+.18*foot,g.uniform(.5,1.7,len(x)),g.uniform(.10,.42,len(x))**1.1); r_=np.minimum(r_,np.maximum(m['A']-.5,.15)*.8); z=Hh(x,y); k=np.isfinite(z)&(z>.3); put((ST+g.integers(0,18,len(x)))[k],x[k],y[k],z[k]-(r_*.30)[k],r_[k],None,g.normal(0,.22,int(k.sum())),g.normal(0,.22,int(k.sum()))); say('boulders',int(k.sum()))
    # ---- beyond the ways: whole pieces of forest
    import woods as WO; rw=np.random.default_rng(88); PW=[]
    for size,lo,hi in(('s',455.,2300.),('l',2300.,1e9)):
        def ok(x,y): d=reach_.query(np.stack([x,y],-1),workers=-1)[0]; w=dense(x,y); return np.where((d>=lo)&(d<hi)&(w>.42)&(np.maximum(inpoly(CORE,x,y),inpoly(FARM,x,y))<-20)&~inlake(x,y),np.clip(w*1.45,0,1),0.)
        PW.append(np.stack(WO.carpet(size,(-3570,-2546,3570,5618),ok,Hh,lambda x,y,z:rw.uniform(.88,1.12,len(x))*(1-.42*ss(850,1450,z)),rw,lambda x,y,z:.62*ss(-.15,.35,fbm(x,y,scale=260,oct=3,seed=922)+.10)*(1-ss(140,640,z))),-1)); say('pieces of forest',size,len(PW[-1]))
    PW=np.concatenate(PW); np.savez_compressed(PL+'woods.npz',names=np.array(WO.NAMES),kind=PW[:,0].astype(np.uint8),x=PW[:,1].astype(np.float32),y=PW[:,2].astype(np.float32),z=PW[:,3].astype(np.float32),s=PW[:,4].astype(np.float32),turn=PW[:,5].astype(np.float32))
    A=np.concatenate(OUT); c=(np.floor((A[:,1]+4096)/256)*64+np.floor((A[:,2]+4096)/256)).astype(int); o=np.lexsort((A[:,0],c)); A=A[o]; np.savez_compressed(PL+'forest.npz',names=np.array(NAMES_),kind=A[:,0].astype(np.uint8),x=A[:,1].astype(np.float32),y=A[:,2].astype(np.float32),z=A[:,3].astype(np.float32),s=A[:,4].astype(np.float32),turn=A[:,5].astype(np.float32),a=A[:,6].astype(np.float32),b=A[:,7].astype(np.float32)); say('all together',len(A),{n.split('_')[0]+'_'+n.split('_')[1][:2]:0 for n in()} or np.bincount(A[:,0].astype(int)).tolist(),'%.1f MB'%(os.path.getsize(PL+'forest.npz')/1e6))
if __name__=='__main__': main()
