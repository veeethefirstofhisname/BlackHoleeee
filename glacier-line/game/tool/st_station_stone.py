"""all stones of the station, one by one: walls of the platform and of the dock, foot of the house, corner stones, frames of doors and windows, edge stones, steps. The way of laying stones is that of the valley (stone.py)
Runs outside of Blender:   venv/bin/python st_station_stone.py [names]   -> geo/st_station_stone_<name>.npz"""
import sys,os; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H); from stone import *; from st_station_base import *
GEO=W0+'b3d/geo/st_station_stone_'
class St(Stones):
    def __init__(s,seed,cell=.05): super().__init__(seed,cell); s.k0=0; s.c0=0
    def mark(s): s.k0,s.c0=len(s.V),len(s.CV); return s
    def move(s,fun): s.V[s.k0:]=[fun(v) for v in s.V[s.k0:]]; s.CV[s.c0:]=[fun(v) for v in s.CV[s.c0:]]; return s
    def arrays(s,err=.0018):
        v=np.concatenate(s.V).astype(np.float64); f=np.concatenate(s.F).astype(np.int64); k=np.concatenate(s.K); sid=np.concatenate(s.S).astype(np.float32); tn=np.concatenate(s.T).astype(np.float32); A,B_,C=(v[f[:,i]] for i in(0,1,2)); fn=np.cross(B_-A,C-A); no=np.zeros_like(v); [np.add.at(no,f[:,i],fn) for i in(0,1,2)]; no/=np.linalg.norm(no,axis=1,keepdims=True)+1e-12; V,F,M,S,T_=[],[],[],[],[]; n=0
        for j in np.unique(k):
            q=f[k==j]; out=np.empty(q.size,np.uint32); r=np.zeros(1,np.float32); c=mo.simplify_with_attributes(out,q.astype(np.uint32).reshape(-1).copy(),v.astype(np.float32),no.astype(np.float32).copy(),np.full(3,.004,np.float32),target_index_count=0,target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); q=out[:c].reshape(-1,3); u=np.unique(q); m=np.zeros(len(v),np.int64); m[u]=np.arange(len(u)); V.append(v[u]); F.append(m[q]+n); M.append(np.full(len(q),j)); S.append(sid[u]); T_.append(tn[u]); n+=len(u)
        if s.CV: cv=np.concatenate(s.CV); cf=np.array(s.CF).reshape(-1,3); V.append(cv); F.append(cf+n); M.append(np.full(len(cf),2)); S.append(np.zeros(len(cv))); T_.append(np.zeros(len(cv)))
        sid=np.concatenate(S).astype(np.float32); return dict(v=np.concatenate(V).astype(np.float32),f=np.concatenate(F).astype(np.int32),m=np.concatenate(M).astype(np.int32),sid=sid,tone=np.concatenate(T_).astype(np.float32),a=((sid*.61803)%1.).astype(np.float32))
def along(P):
    """a wall over a plan: P from left to right as one sees it from outside"""
    P=np.asarray(P,float); d=np.diff(P,axis=0); l=np.linalg.norm(d,axis=1); L=np.r_[0,np.cumsum(l)]; d=d/l[:,None]; N=np.stack([d[:,1],-d[:,0]],1)
    def f(u,v):
        u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float)); k=np.clip(np.searchsorted(L,u,side='right')-1,0,len(d)-1); p=P[k]+d[k]*(u-L[k])[...,None]; n=N[k]
        for j in range(1,len(d)): n=np.where((np.abs(u-L[j])<1e-6)[...,None],N[j-1]+N[j],n)
        return np.concatenate([p,v[...,None]],-1),np.concatenate([n,0*v[...,None]],-1)
    f.L=L; return f
def courses(s,f,a,b,rows,corners=(),gaps=(),lo=.42,hi=.95,boss=.04,keep=None,wob=.010):
    """rows of stones from a to b, corner stones around the corners, nothing in the gaps"""
    for i,(z0,z1) in enumerate(zip(rows[:-1],rows[1:])):
        q=sorted([(g0,g1,None) for g0,g1 in gaps]+[((c-.30,c+.54,c) if (i+k)%2 else (c-.54,c+.30,c)) for k,c in enumerate(corners)]); x=a
        for p,e,c in q+[(b,b,None)]:
            if p-x>.05:
                t=s.cuts(x,p,lo,hi,off=.45*(i%2)) if p-x>lo*1.3 else np.array([x,p]); n=len(t); sh=[(0,0)]+[tuple(s.g.normal(0,wob,2)) for _ in range(n-2)]+[(0,0)]
                for j in range(n-1):
                    if keep is None or keep((t[j]+t[j+1])/2,z1): s.emit(f,((t[j]+sh[j][0],z0),(t[j+1]+sh[j+1][0],z0),(t[j+1]+sh[j+1][1],z1),(t[j]+sh[j][1],z1)),boss=boss)
            if c is not None and (keep is None or keep(c,z1)): s.emit(f,((p,z0),(e,z0),(e,z1),(p,z1)),corner=c,boss=boss)
            x=max(x,e)
def slabs(s,a,b,lo,hi,y0,y1,z0,z1,r=.014,boss=.004,cell=.08,gap=.004,jit=.002,kind=1):
    x=s.cuts(a,b,lo,hi,off=.45); g=s.g
    for p,q in zip(x[:-1],x[1:]): box(s,p+gap,q-gap,y0+g.normal(0,jit),y1+g.normal(0,jit),z0,z1+g.normal(0,jit*.6),r=r,kind=kind,boss=boss,cell=cell)
def frame_(R,t): R=np.asarray(R,float); t=np.asarray(t,float); return lambda v:v@R.T+t
def wallframe(side,q,z=0.):
    """box coordinates (right, into the wall, up) -> station"""
    O,un=SIDES[side]; un=np.array(un,float); right=np.array([-un[1],un[0],0.]); p=np.array(O,float); p[0 if side in 'SN' else 1]=q; p[2]=z; return frame_(np.stack([right,-un,[0,0,1.]],1),p)
def west(s):
    """the wall that holds the bank back, beside the narrow part of the platform"""
    x=np.linspace(-43.7,-20.85,24); f=along(np.stack([x,back(x)],1)); L=f.L[-1]; lean=lambda v:v+np.stack([0*v[:,0],np.clip(v[:,2]+.06,0,1)*.09,0*v[:,0]],1); s.mark(); courses(s,f,0,L,(-.40,-.05,.30,.62),keep=lambda u,z:z>-.05 or u<3.2,boss=.055); s.move(lean); c=s.cuts(0,L,.6,1.15,off=.3)
    for a,b in zip(c[:-1],c[1:]):
        s.mark(); w=b-a; box(s,-w/2+.005,w/2-.005,-.07+s.g.normal(0,.008),.42+s.g.normal(0,.02),.62,.75+s.g.normal(0,.007),r=.02,boss=.014,cell=.05,kind=1); p,n=f((a+b)/2,0.); r=np.array([-n[1],n[0],0.]); s.move(frame_(np.stack([r,-n,[0,0,1.]],1),p+np.array([0,.06,0])))
def face(s):
    """the front of the platform below the edge stones"""
    f=along([(XW-RW+.02,EDGE+.05),(XE+RE-.02,EDGE+.05)]); s.mark(); courses(s,f,0,f.L[-1],(-1.18,-.72,-.165),lo=.75,hi=1.5,boss=.035); s.move(lambda v:v+np.stack([0*v[:,0],0*v[:,0],ramp(v[:,0])*np.clip((v[:,2]+1.18)/1.0,0,1)],1))
def deck(s):
    """under the east end of the platform the ground falls away: a wall to the north, and the end"""
    g_=lambda x:np.interp(x,[30,31,32,34,36,38,56],[0,-.2,-.5,-1.46,-2.5,-2.45,-2.45])-.45; f=along([(XE+.12,2.62),(XE+.12,4.48),(30.4,4.48)]); L=f.L; rows=np.r_[-3.02,-2.66,-2.31,-1.95,-1.60,-1.25,-.91,-.57,-.165]
    def keep(u,z): x=XE+.12-max(u-L[1],0) if u>L[1] else XE+.12; return z>(g_(x) if u>L[1] else np.interp(2.62+u,[2.6,4.5],[-1.25,-2.25])-.35)
    s.mark(); courses(s,f,0,L[2],rows,corners=[L[1]],boss=.055,keep=keep); s.move(lambda v:v+np.stack([0*v[:,0],-np.clip(-v[:,2]-.16,0,9)*-.06*(v[:,1]>4.3),0*v[:,0]],1)); f=along([(XE+RE+.02,2.62),(XE+.10,2.62)]); s.mark(); courses(s,f,0,f.L[-1],(-1.62,-1.20,-.80,-.165),boss=.045); s.move(lambda v:v+np.stack([0*v[:,0],0*v[:,0],ramp(v[:,0])*np.clip((v[:,2]+1.4)/1.2,0,1)],1)); s.mark(); slabs(s,30.95,XE+.13,.9,1.6,4.16,4.56,-.17,.012,r=.016,boss=.007)
def edge(s):
    """edge stones along the whole platform, steps at both ends"""
    s.mark(); slabs(s,XW-RW,XE+RE,1.25,1.95,EDGE,EDGE+.33,-.17,.002,r=.013,boss=.0045,cell=.075); s.move(lambda v:v+np.stack([0*v[:,0],0*v[:,0],ramp(v[:,0])],1))
    for sg,x in((-1,XW-RW),(1,XE+RE)):
        for k in range(1,NS): a,b=x+sg*(k-1)*TREAD-sg*.02,x+sg*k*TREAD; z=LOW-k*RISE; box(s,min(a,b),max(a,b),EDGE+.02,2.60,z-RISE-.03,z+s.g.normal(0,.002),r=.014,kind=1,boss=.005,cell=.08)
def dock(s):
    f=along([(DX0,DY0+.02),(DX1,DY0+.02),(DX1,DY1),(DX0,DY1),(DX0,DY0+.02)]); L=f.L; courses(s,f,0,L[-1],(-.30,.27,.56),corners=list(L[1:4]),boss=.03,lo=.6,hi=1.2); d=.42; z0,z1=.56,DZ
    slabs(s,DX0-.05,DX1+.05,.9,1.7,DY0-.05,DY0+d,z0,z1,r=.02,boss=.006); slabs(s,DX0-.05,DX1+.05,.9,1.7,DY1-d,DY1+.05,z0,z1,r=.02,boss=.006)
    for x0,x1 in((DX0-.05,DX0+d),(DX1-d,DX1+.05)):
        s.mark(); slabs(s,DY0+d+.004,DY1-d-.004,.9,1.6,-x1,-x0,z0,z1,r=.02,boss=.006); s.move(lambda v:np.stack([-v[:,1],v[:,0],v[:,2]],1))
    for k in range(1,4): z=DZ-k*DZ/4; box(s,DX1+.05+(k-1)*.29-.02,DX1+.05+k*.29,3.78,5.02,-.12 if k==3 else z-.20,z,r=.014,kind=1,boss=.005,cell=.07)
def house(s):
    """foot of rough stones, corner stones, frames of the openings"""
    e=.055; P=[(X0-e,Y0-e),(BX0-e,Y0-e),(BX0-e,BY-e),(BX1+e,BY-e),(BX1+e,Y0-e),(X1+e,Y0-e),(X1+e,Y1+e),(X0-e,Y1+e),(X0-e,Y0-e)]; f=along(P); L=f.L; gaps=[]; side=dict(S=lambda q:q-(X0-e),E=lambda q:L[5]+q-(Y0-e),N=lambda q:L[6]+(X1+e)-q,W=lambda q:L[7]+(Y1+e)-q)
    for sd,l in OPEN.items():
        for q,k in l:
            if k!='win': u=side[sd](q); w=KIND[k]['w']/2+.17; gaps.append((u-w,u+w))
    courses(s,f,0,L[-1],(-.12,.26,.55,.82),corners=list(L[1:-1]),gaps=gaps,boss=.05); s.g=np.random.default_rng(77)
    for a,b in[(0,1),(1,2),(2,3),(3,4),(4,5),(5,6),(6,7),(7,8)]:                   # the flat course that ends the foot
        p,q=np.array(P[a]),np.array(P[b]); d=q-p; l=np.linalg.norm(d); d/=l; n=np.array([d[1],-d[0]]); cut=sorted([(max(g0-L[a],0),min(g1-L[a],l)) for g0,g1 in gaps if g1>L[a] and g0<L[b]]); x=0.
        for g0,g1 in cut+[(l,l)]:
            if g0-x>.1: s.mark(); slabs(s,x-(.02 if x==0 else 0),g0+(.02 if g0==l else 0),.8,1.5,-.022,.20,.82,.945,r=.022,boss=.004,cell=.07); s.move(frame_(np.stack([[*d,0],[*-n,0],[0,0,1.]],1),[*p,0]))
            x=g1
    for (x,sx) in((X0,-1),(X1,1)):                                                  # corner stones
        for (y,sy) in((Y0,-1),(Y1,1)):
            z=.945; i=0
            while z<6.30: h=.355+s.g.normal(0,.006); lx,ly=((.58,.34) if i%2 else (.34,.58)); lx+=s.g.normal(0,.012); ly+=s.g.normal(0,.012); a,b=x+sx*.028,y+sy*.028; box(s,min(a,a-sx*lx),max(a,a-sx*lx),min(b,b-sy*ly),max(b,b-sy*ly),z+.003,z+h-.003,r=.011,kind=3,boss=.0035,cell=.07); z+=h; i+=1
    for sd,l in OPEN.items():                                                       # frames of doors and windows: upright stones by turns long and short, arch with a key stone, sill
        for q,k in l:
            o=KIND[k]; w,z,h,rise=o['w'],o['z'],o['h'],o['rise']; M=wallframe(sd,q); s.mark(); z0=.0 if k!='win' else z; n=max(int(round((z+h-z0)/.36)),3); zz=np.linspace(z0,z+h,n+1); R=(w*w/4+rise*rise)/(2*rise); an=math.asin(w/2/R); zc=z+h+rise-R
            for sg in(-1,1):
                for i in range(n):
                    lw=(.245 if i%2 else .165)+s.g.normal(0,.006); a,b=sg*(w/2),sg*(w/2+lw); box(s,min(a,b),max(a,b),-.034+s.g.normal(0,.0015),.26,zz[i]+.003,zz[i+1]-.003,r=.010,kind=3,boss=.0035,cell=.06)
            m=7; aa=np.linspace(-an-.20/R,an+.20/R,m+1)
            for i in range(m):
                key=i==m//2; k0=len(s.V); r0,r1=R-(.012 if key else 0),R+(.30 if key else .235); a0,a1=aa[i]*R+.003,aa[i+1]*R-.003; box(s,a0,a1,-(.055 if key else .034),.26,r0,r1,r=.010,kind=3,boss=.0035,cell=.06); s.V[k0:]=[np.stack([v[:,2]*np.sin(v[:,0]/R),v[:,1],zc+v[:,2]*np.cos(v[:,0]/R)],1) for v in s.V[k0:]]
            if k=='win': box(s,-w/2-.22,w/2+.22,-.105,.27,z-.125,z,r=.016,kind=3,boss=.003,cell=.06)
            else: box(s,-w/2-.17,w/2+.17,-.40 if k=='door' else -.34,.10,-.12,FLOOR-.002,r=.016,kind=1,boss=.004,cell=.07)
            s.move(M)
def posts(s):
    """granite posts of the railing at the edge of the square"""
    for i,y in enumerate(np.linspace(5.25,20.6,8)): k=len(s.V); box(s,-.11,.11,-.11,.11,-.35,1.02+s.g.normal(0,.01),r=.03,kind=1,boss=.012,cell=.035); s.V[k:]=[v+[30.35+s.g.normal(0,.01),y,0] for v in s.V[k:]]
JOBS=dict(west=(west,3),face=(face,5),deck=(deck,7),edge=(edge,9),dock=(dock,11),house=(house,13),posts=(posts,17))
if __name__=='__main__':
    for n,(fn,sd) in JOBS.items():
        if len(sys.argv)>1 and n not in sys.argv[1:]: continue
        s=St(sd); fn(s); d=s.arrays(.0010 if n in('house','edge','posts') else .0020); np.savez(GEO+n+'.npz',**d); print('%-6s stones %4d triangles %7d of %7d'%(n,len(s.V),len(d['f']),sum(len(q) for q in s.F)),d['v'].min(0).round(2),d['v'].max(0).round(2),flush=True)
