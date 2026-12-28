"""the railway from end to end: rails, sleepers, ballast, masts and wires, bridge edges, tunnels with everything in them; and the holes in the ground at the tunnel mouths
track.py parts | place | holes | all"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from roads import *; from ground import TUNNEL,BRIDGE,OLD; from stone import Stones,box,mo; import stone
from geo import Kit; SL=.62; PAN=3*SL; ZC,ZT=5.95,4.95; VIA=['sleeper','rail','rust','galvanised','coping','ballast_bed','porcelain','copper_wire']; STRIP=['sleeper','rail_game','rust_game','steel_game','coping_game','bed_game','porcelain','wire_game']; GAME=['steel_game','lamp_glow','cable','enamel_white','enamel_blue','paint_black','concrete']
def kit(name,K,mats,lib,folder='mod/',sharp=38.,at=None,step=.0002):
    """collected boxes and pipes -> file, with sharp edges where the surface turns by more than `sharp` degrees"""
    a=K.arrays(); v,q,m,val=a['v'].astype(float),a['q'],a['m'],a['a']; tri=q[:,2]==q[:,3]; f=np.concatenate([q[:,:3],q[~tri][:,[0,2,3]]]); m=np.concatenate([m,m[~tri]]); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); ln=np.linalg.norm(fn,axis=1); k=ln>1e-14; f,m,fn,ln=f[k],m[k],fn[k],ln[k]; u=fn/ln[:,None]
    c=f.reshape(-1); fi=np.repeat(np.arange(len(f)),3); o=np.argsort(c,kind='stable'); cs=c[o]; st=np.searchsorted(cs,np.arange(len(v)),'left'); en=np.searchsorted(cs,np.arange(len(v)),'right'); n=(en-st)[c]; p=np.repeat(np.arange(len(c)),n); j=o[np.repeat(st[c]-np.r_[0,np.cumsum(n)[:-1]],n)+np.arange(n.sum())]; ok=(u[fi[p]]*u[fi[j]]).sum(1)>np.cos(np.radians(sharp)); N=np.zeros((len(c),3)); np.add.at(N,p[ok],fn[fi[j[ok]]]); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-20
    at=np.zeros(3) if at is None else np.round(at); w=np.c_[np.round((v[c]-at)/1e-5),np.round(N*400),np.round(val[c]*255)].astype(np.int64); _,i0,inv=np.unique(w,axis=0,return_index=True,return_inverse=True); F=inv.reshape(-1,3); L=np.zeros((len(i0),8)); L[:,2]=val[c][i0]; o=np.argsort(m,kind='stable'); F=F[o]; m=m[o]; parts=[[mats[i],int(np.searchsorted(m,i)),int((m==i).sum())] for i in np.unique(m)]
    os.makedirs(PK+folder,exist_ok=True); b=glm.write(PK+folder+name+'.glm',(v[c]-at)[i0],N[i0],L.astype(np.float32),F,parts,step=step,cstep=[1/255.]*8,name=name,lib=lib,kind='solid',at=at.tolist()); return len(F),b
RP=np.array([(-62.5,0),(62.5,0),(62.5,8),(20,22),(7,38),(7,98),(14,106),(32.5,112),(32.5,136),(29,142.5),(14,145.5),(-14,145.5),(-29,142.5),(-32.5,136),(-32.5,112),(-14,106),(-7,98),(-7,38),(-20,22),(-62.5,8)])/1000.; RT=np.array([0]*9+[.8,1,1,.8]+[0]*7,float); Z=np.array([0,0,1.])
def parts():
    """things that are placed many times"""
    say=lambda n,r:print('%-14s %6d triangles %4d kB'%(n,r[0],r[1]/1000)); g=np.random.default_rng(8)
    for i in range(12):                                                             # three sleepers with plates, clips and screws; x to the right, y along
        W=Kit(); via=i>=6
        for j in range(3):
            c=np.array([g.normal(0,.012),j*SL,-.232+g.normal(0,.003)]); y=g.normal(0,.010); x2=np.array([np.cos(y),np.sin(y),0]); t2=np.array([-np.sin(y),np.cos(y),0]); R=np.stack([x2,t2,Z],1); W.box(c,(2.02+g.normal(0,.025),.235+g.normal(0,.008),.15),R,bev=.012,m=0,a=g.random())
            for sg in(-1,1):
                q=np.array([sg*.532,j*SL,-.232]); W.box(q+[0,0,.0815],(.33,.165,.013),R,m=2,a=0)
                for o in(-1,1): W.box(q+x2*o*.088+[0,0,.100],(.060,.10,.030),R,bev=.006,m=2,a=0); W.cyl(q+x2*o*.108+[0,0,.09],q+x2*o*.108+[0,0,.152],.012,8,m=2,a=0); W.cyl(q+x2*o*.108+[0,0,.115],q+x2*o*.108+[0,0,.134],.021,6,m=2,a=0); W.cyl(q+x2*o*.145+t2*.05*o+[0,0,.088],q+x2*o*.145+t2*.05*o+[0,0,.108],.016,6,m=2,a=0)
                if via: q=np.array([sg*.345,j*SL,-.232]); W.box(q+[0,0,.080],(.2,.12,.012),R,m=2,a=0); W.cyl(q+x2*(-.09*sg)+[0,0,.08],q+x2*(-.09*sg)+[0,0,.12],.016,6,m=2,a=0)
        r=kit('panel_%s_%d'%('via' if via else 'open',i%6),W,VIA,'via')
    say('panel',r)
    def ins(k,p,q,n=5,r=.055,m=6):
        p,q=np.asarray(p,float),np.asarray(q,float); d=q-p; L=np.linalg.norm(d); pr=[(0,.018)]
        for i in range(n): x=L*(i+.5)/n; pr+=[(x-L*.32/n,.022),(x-L*.10/n,r),(x+L*.10/n,r),(x+L*.30/n,.022)]
        k.lathe(p,d,pr+[(L,.018)],16,m=m)
    X=np.eye(3)
    for nm,n,z0 in(('mast_open',-2.75,-1.9),('mast_via',-2.52,-2.3)):               # x: from the mast to the track. Rolled steel with flanges
        W=Kit(); z1=7.95; f,tw=.150,.009
        for q in(-1,1): W.box((n,q*(f/2-tw/2),(z0+z1)/2),(f,tw,z1-z0),bev=.002,m=3)
        W.box((n,0,(z0+z1)/2),(tw,f-2*tw,z1-z0),m=3); W.box((n,0,z1+.006),(.17,.17,.012),bev=.003,m=3)
        if nm=='mast_via':
            for zz in(-2.05,-1.35): W.box((-2.40,0,zz),(.30,.34,.09),bev=.008,m=3); [W.cyl((-2.40+a,b,zz-.06),(-2.40+a,b,zz+.07),.013,6,m=3) for a in(-.06,.06) for b in(-.13,.13)]
        else:
            W.box((n,0,-1.02),(.86,.80,.62),bev=.03,m=4,a=.4); W.box((n,0,-.70),(.40,.40,.022),bev=.004,m=3)
            for a in(-.15,.15):
                for b in(-.15,.15): W.cyl((n+a,b,-.70),(n+a,b,-.60),.014,8,m=3); W.cyl((n+a,b,-.685),(n+a,b,-.655),.026,6,m=3)
        W.box((n,.078,1.95),(.20,.004,.26),m=6,a=1.); say(nm,kit(nm,W,VIA,'via'))
    for nm,n in(('open',-2.75),('via',-2.52)):                                      # bracket; z 0 = contact wire
        for kd,w in(('a',-.30),('b',.20)):
            W=Kit(); y=np.array([0,1.,0]); A0=np.array([n+.08,0,1.42]); A1=np.array([w+.05,0,1.0]); B0=np.array([n+.08,0,.15]); e=(A1-A0)/np.linalg.norm(A1-A0); ins(W,A0+e*.10,A0+e*.55); W.cyl(A0,A0+e*.1,.02,8,m=3); W.cyl(A0+e*.55,A1+e*.25,.021,10,m=3); e2=(A1-B0)/np.linalg.norm(A1-B0); ins(W,B0+e2*.10,B0+e2*.55); W.cyl(B0,B0+e2*.1,.02,8,m=3); W.cyl(B0+e2*.55,A1-e2*.05,.024,10,m=3)
            for q in(A0,B0): W.box(q-[.01,0,0],(.045,.20,.09),bev=.006,m=3); W.cyl(q+[0,-.05,0],q+[0,.05,0],.014,8,m=3)
            q=B0+e2*(1.35 if kd=='a' else 1.9); c=np.array([w,0,0]); tip=c+[(.16 if kd=='a' else -.16),0,.17]; W.cyl(q,q+(tip-q)*.5+[0,0,.10],.015,8,m=3); W.cyl(q+(tip-q)*.5+[0,0,.10],tip,.013,8,m=3); W.cyl(tip,c+[0,0,.02],.009,6,m=3); W.box(c+[0,0,.018],(.03,.06,.03),bev=.004,m=7); W.box(A1+[0,0,-.02],(.05,.09,.06),bev=.006,m=3); say('arm_'+kd+'_'+nm,kit('arm_'+kd+'_'+nm,W,VIA,'via'))
    W=Kit()                                                                         # in the tunnel: two tubes from the ceiling, a bar, an insulator, the clamp of the stiff conductor
    for sg in(-1,1): W.cyl((0,sg*.42,.36),(0,sg*.42,1.34),.021,10,m=3); W.box((0,sg*.42,.735),(.14,.14,.010),bev=.002,m=3); W.box((0,sg*.42,.36),(.07,.09,.05),bev=.006,m=3)
    W.box((0,0,.36),(.055,.96,.055),bev=.006,m=3); ins(W,(0,0,.34),(0,0,.17),3,.062); W.box((0,0,.145),(.09,.15,.05),bev=.008,m=3); say('ceil',kit('ceil',W,VIA,'via'))
    W=Kit(); W.box((0,0,0),(.05,.05,.10),m=3); ins(W,(.03,0,0),(.42,0,-.02)); W.box((-.02,0,0),(.02,.24,.24),bev=.004,m=3); say('anchor',kit('anchor',W,VIA,'via'))                # at the portal: the carrying wire ends here
    W=Kit(); W.box((0,2.625,1.62),(.05,.09,.44),bev=.004,m=0)                       # three cables on hooks
    for z in(1.46,1.60,1.74): W.box((0,2.565,z-.034),(.03,.10,.006),m=0); W.box((0,2.518,z-.012),(.03,.006,.05),m=0)
    say('hooks',kit('hooks',W,GAME,'game')); W=Kit(); W.box((0,2.60,2.42),(.44,.10,.13),bev=.012,m=0); W.box((0,2.535,2.40),(.38,.05,.085),bev=.018,m=1); W.cyl((0,2.60,2.36),(0,2.60,1.75),.010,6,m=2); say('lamp_tunnel',kit('lamp_tunnel',W,GAME,'game'))
    for i in(0,1): s=Stones(640+i); x=s.cuts(0.,2.,.8,1.2,off=.45*i); [box(s,a+.006,b-.006,1.715+s.g.normal(0,.006),2.315+s.g.normal(0,.008),-.98,-.69+s.g.normal(0,.005),r=.026,boss=.014) for a,b in zip(x[:-1],x[1:])]; s.save('coping_rail_%d'%i)
    W=Kit(); W.box((0,2.17,-.684),(.15,.15,.014),m=0); W.cyl((0,2.17,-.69),(0,2.17,.39),.024,10,m=0)
    for u in(-1,1): [W.cyl((u*.055,2.17+w*.055,-.68),(u*.055,2.17+w*.055,-.66),.010,6,m=0) for w in(-1,1)]
    for h,r in((1.08,.024),(.72,.017),(.37,.017)): W.cyl((-.01,2.17,-.69+h),(2.01,2.17,-.69+h),r,10,m=0,cap=False)
    say('rail_guard',kit('rail_guard',W,GAME,'game'))
class Rail:
    """the line: x = metres downhill from the tunnel mouth at the bridge; height = top of the rails"""
    def __init__(s,G): l=G.net.rail; s.x=l.x; s.P=l.P+np.array([0,0,.80]); R=l.right(); s.R=np.c_[R,np.zeros(len(R))]; h=np.unwrap(np.arctan2(*np.gradient(s.P[:,:2],axis=0).T[::-1])); s.k=uniform_filter1d(np.gradient(h,s.x),41); s.a,s.b=s.x[0],s.x[-1]
    def p(s,x): return np.stack([np.interp(x,s.x,s.P[:,i]) for i in(0,1,2)],-1)
    def r(s,x): q=np.stack([np.interp(x,s.x,s.R[:,i]) for i in(0,1,2)],-1); return q/np.linalg.norm(q,axis=-1,keepdims=True)
    def frame(s,x0,x1,L=None):
        """axes along the piece that starts at x0 and ends at x1 (X along, Y left, Z up)"""
        a,b=s.p(x0),s.p(x1); d=b-a; n=np.linalg.norm(d); X=d/n; Y=np.cross(Z,X); Y/=np.linalg.norm(Y); return a,X,Y,np.cross(X,Y),n/(L or n)
    def tunnel(s,x): return np.any([(x>=a)&(x<=b) for a,b in TUNNEL],0)
    def bridge(s,x): return np.any([(x>=a-1)&(x<=b+1) for a,b in BRIDGE],0)
    def wire(s,x):
        """height of the contact wire above the rails: low in the tunnels, rising slowly outside"""
        x=np.asarray(x,float); d=np.min([np.maximum(np.maximum(a-x,x-b),0) for a,b in TUNNEL],0); return np.minimum(ZC,ZT+d*.016)
def M4(x,y,z,p): return np.stack([x,y,z,p],1)
def supports(R):
    """masts: as far apart as the bends allow; on bridges only above the piers"""
    piers=[]
    for a,b in BRIDGE:
        if (a,b)==(-136,0): piers+=[-3.]+[-136./6*k for k in range(1,7)]; continue
        n=max(int(round((b-a+2)/12.)),1); piers+=np.linspace(a-1,b+1,n+1).tolist()
    M=[]; T=sorted(TUNNEL); side=1
    for (_,a),(b,_) in zip(T[:-1],T[1:]):
        c=np.array(sorted([p for p in piers if a+2.5<p<b-2.5]+[x for x in np.arange(np.ceil(a+4),b-4,1.) if not R.bridge(x)])); x=a; run=[]
        while True:
            far=lambda y:min(46.,np.sqrt(8*.71/max(np.abs(R.k[(R.x>=x)&(R.x<=y)]).max(initial=1e-6),1e-6))); w=c[c>x+1]; ok=[y for y in w if y-x<=far(y)]
            if b-x<=far(b)*(.8 if run or b-a<30 else .5): break
            if not ok: ok=[w[0]] if len(w) else []
            if not ok: break
            y=ok[-1]
            if b-y<9 and len(ok)>1 and b-x>far(b): y=min(ok,key=lambda q:abs(q-(x+b)/2)) if (b-x)/2<=far(b) else ok[-1]
            run.append(y); x=y
        M.append((a,b,run))
    return M
def place():
    G=Ground(); R=Rail(G); g=np.random.default_rng(5); W={}; TU={}; t0=time.time(); add=lambda n,m,D=W:D.setdefault(n,[]).append(m); os.makedirs(PK+'track',exist_ok=True); IDX={}
    # sleepers and ballast
    n=int((R.b-R.a-1)/PAN)
    for i in range(n):
        a=R.a+.5+i*PAN; c=a+PAN/2; via=bool(R.tunnel(c) or R.bridge(c)); o,X,Y,Zz,_=R.frame(a,a+PAN); flip=g.random()<.5; x,y=(-Y,X); q=o
        add('mod/panel_%s_%d'%('via' if bool(R.bridge(c)) else 'open',g.integers(6)),M4(x,y,Zz,q)); add('ballast_%d'%((0 if via else 3)+g.integers(3)),M4(-x,-y,Zz,q+X*PAN) if flip else M4(x,y,Zz,q))
    # rails, bed, wires as long strips
    S=supports(R); tot=0
    def wires(K,a,b,ma,mb,ca,cb):
        """carrying wire and contact wire between two supports"""
        L=np.linalg.norm(cb-ca); u=np.linspace(0,1,max(int(L/1.4),6))[:,None]; mm=ma*(1-u)+mb*u; mm[:,2]-=(4*u*(1-u))[:,0]*min(.75,.52*(L/22.)**2); cc=ca*(1-u)+cb*u; K.tube(mm,.0068,6,m=7); K.tube(cc,.0068,6,m=7); k=max(int(L/4.6),1)
        for j in range(k): w=(j+.5)/k; i=np.array([[w]]); p=(mm[0]*0+np.array([np.interp(w,u[:,0],mm[:,q]) for q in(0,1,2)])); c=np.array([np.interp(w,u[:,0],cc[:,q]) for q in(0,1,2)]); K.cyl(c,p,.0030,5,m=7,cap=False)
    side=1.; KW={}
    for a,b,run in S:
        last=None; pts=[]; out=.55
        for x in [a]+run+[b]:
            z=float(R.wire(x)); p=R.p(x); r=R.r(x)
            if x in(a,b) and x not in run: s=1. if x==a else -1.; e=R.p(x+s*(out+.42)); pts.append((x,e+[0,0,6.93],R.p(x-s*3.2)+[0,0,ZT],'end')); o,X,Y,Zz,_=R.frame(x,x+s*1.); add('mod/anchor',M4(X,Y,Zz,R.p(x+s*out)+[0,0,6.95])); continue
            k=float(np.mean(R.k[(R.x>x-12)&(R.x<x+12)])); via=bool(R.bridge(x)); side=(1. if k>0 else -1.) if abs(k)>1/500. else side; X=-r*side; kd='a' if abs(k)>1/500. or len(pts)%2 else 'b'; Y=np.cross(Z,X); w=-.30 if kd=='a' else .20; nm='via' if via else 'open'       # k>0: the line turns left, the mast stands on the right
            old=OLD[0]<x<OLD[1]; add('mod/mast_'+nm,M4(X,Y,Z,p)); add('mod/arm_%s_%s'%(kd,nm),M4(X,Y,Z,p+[0,0,z])); pts.append((x,p+X*(w+.05)+[0,0,z+.97],p+X*w+[0,0,z],'mast'))
        for (x0,m0,c0,_),(x1,m1,c1,_) in zip(pts[:-1],pts[1:]): wires(KW.setdefault(int(np.floor((x0+x1)/2/60)),Kit()),x0,x1,m0,m1,c0,c1)
    NO=np.r_[np.linspace(-3.1,-1.4,7),np.linspace(-1.2,1.2,7),np.linspace(1.4,3.1,7)]; ZO=-.245-np.clip(np.abs(NO)-1.42,0,1)*.62-np.clip(np.abs(NO)-2.42,0,9)*.1; NB=np.linspace(-1.86,1.86,17); ZB=-.245-np.clip(np.abs(NB)-1.28,0,1)*.90
    for c in range(int(np.floor(R.a/60)),int(np.floor(R.b/60))+1):
        a,b=max(c*60.,R.a),min(c*60.+60,R.b)
        if b-a<1: continue
        K=Kit(); xs=np.linspace(a,b,int(round(b-a))+1); P,r=R.p(xs),R.r(xs); fr=lambda n,z:[(p+q*n+[0,0,z],q,Z) for p,q in zip(P,r)]
        for sg in(-1,1): K.sweep(RP,fr(sg*.532,-.1455),m=1,a=RT)
        if a<SIDING[2]<b: open_rails(K,xs)
        gb=R.bridge(xs)
        for i,j in runs(gb):
            if j-i>2: q=slice(i,j); [K.sweep(RP*.92,[(p+t*sg*.345+[0,0,-.150],t,Z) for p,t in zip(P[q],r[q])],m=2,a=np.zeros(20)) for sg in(-1,1)]
        nar=gb|R.tunnel(xs); e=np.flatnonzero(np.diff(nar.astype(int)))+1; e=np.r_[0,e,len(xs)-1]
        for i,j in zip(e[:-1],e[1:]):
            if j>i: no,zo=(NB,ZB) if nar[i] else (NO,ZO); q=slice(i,j+1); K.grid(P[q][:,None]+r[q][:,None]*no[None,:,None]+np.stack([zo*0,zo*0,zo],-1)[None],m=5)
        tn=R.tunnel(xs)
        for i,j in runs(tn):                                                        # stiff conductor under the ceiling
            q=slice(i,j); x=xs[q]
            if len(x)>1: pr=np.array([(-.045,.112),(-.045,.100),(-.010,.090),(-.010,.035),(-.024,.020),(-.014,.004),(.014,.004),(.024,.020),(.010,.035),(.010,.090),(.045,.100),(.045,.112)]); K.sweep(pr,[(p+[0,0,ZT],t,Z) for p,t in zip(P[q],r[q])],m=3); K.tube(P[q]+[0,0,ZT],.0068,6,m=7)
        if c in KW: k=KW[c]; [K.add(v,q_,m,v_) for v,q_,m,v_ in zip(k.V,[q_-o_ for q_,o_ in zip(k.Q,np.r_[0,np.cumsum([len(v) for v in k.V])[:-1]])],k.QM,k.A)]
        nm='rail_%d'%c; nt,by=kit(nm,K,STRIP,'game','track/',at=P[len(P)//2],step=.0005); IDX[nm]=[*(P.min(0)[:2]-4).tolist(),*(P.max(0)[:2]+4).tolist(),nt,by]; tot+=nt
    json.dump(IDX,open(PK+'track/index.json','w')); print('strips',len(IDX),'triangles',tot,'%.1f MB'%(sum(v[5] for v in IDX.values())/1e6),round(time.time()-t0),'s')
    # edges of the new bridges
    for a,b in BRIDGE:
        if (a,b)==(-136,0) or b<R.a: continue
        for nm,L in(('coping_rail_%d',2.),('rail_guard',2.)):
            n=int(round((b-a+2.6)/L)); q=np.linspace(a-1.3,b+1.3,n+1)
            for x0,x1 in zip(q[:-1],q[1:]):
                o,X,Y,Zz,sc=R.frame(x0,x1,L); k=float(np.interp((x0+x1)/2,R.x,R.k)); nn=nm%g.integers(2) if '%' in nm else nm
                add('mod/'+nn,M4(X*sc*(1-k*2.1),Y,Zz,o+X*(sc*L*(k*2.1)/2))); add('mod/'+nn,M4(-X*sc*(1+k*2.1),-Y,Zz,o+X*sc*L+X*(sc*L*(k*2.1)/2)))
    # tunnels
    BT={'rock':[.10,.30,.55,.05,.20,.42],'lining':[.10,.45,.0,.28]}; info=[]
    for a,b in TUNNEL:
        a0,b0=max(a,R.a+.3),min(b,R.b-.3); ea,eb=a>R.a,b<R.b; a1,b1=a0-(.20 if ea and a!=0 else -.45 if ea else 0),b0+(.20 if eb else 0); n=max(int(round((b1-a1)/4.)),1); X_=np.linspace(a1,b1,n+1); kd=np.zeros(n,int)            # 1 = masonry
        if b0-a0<75: kd[:]=1
        else:
            i=0; f=True
            while i<n: l=int(g.integers(4,7) if f or g.random()<.6 else g.integers(6,12)) if (f or (len(np.unique(kd[:i]))>0 and kd[i-1]==0)) else int(g.integers(9,24)); kd[i:i+l]=1 if (f or kd[i-1]==0) else 0; i+=l; f=False
            if eb: kd[-int(g.integers(4,7)):]=1
        nic=np.zeros(n,bool); last=-20
        for i in range(1,n-1):
            if kd[i-1:i+2].all() and i-last>=11: nic[i]=True; last=i
        wet=.28+.42*fbm(X_,X_*0,scale=70.,oct=3,seed=31)
        for i in range(n):
            o,X,Y,Zz,sc=R.frame(X_[i],X_[i+1],4.); f='lining' if kd[i] else 'rock'; d=np.abs(np.array(BT[f])-np.clip(wet[i],0,.55))+g.uniform(0,.34,len(BT[f])); nm='niche_%d'%int(wet[i]>.25) if nic[i] else f+'_%d'%int(np.argmin(d)); add('mod/tube_'+nm,M4(X*sc,Y,Zz,o),TU)
            if (i and kd[i]!=kd[i-1]) or (i==0 and ea and not kd[i]): add('mod/tube_rib_%d'%g.integers(2),M4(X,Y,Zz,o),TU)
        for x in np.arange(a0+5,b0-4,8.): o,X,Y,Zz,_=R.frame(x,x+1); add('mod/ceil',M4(X,Y,Zz,o+[0,0,ZT]),TU)
        for x in np.arange(a0+1.,b0-.6,2.): o,X,Y,Zz,_=R.frame(x,x+1); add('mod/hooks',M4(X,Y,Zz,o),TU)
        for x in np.arange(a0+9,b0-5,24.): o,X,Y,Zz,_=R.frame(x,x+1); add('mod/lamp_tunnel',M4(X,Y,Zz,o),TU)
        K=Kit(); x=np.arange(a0+.3,b0-.3,.5); P,r=R.p(x),R.r(x); sag=-.022*np.sin(np.pi*((x-a0-1.)%2.)/2.)
        for z in(1.46,1.60,1.74): K.tube(P-r*2.545+np.c_[x*0,x*0,z-.006+sag],.021 if z!=1.60 else .027,8,m=2)
        if a0==0: open_cables(K,x)
        nm='cables_%d'%round(a0); nt,by=kit(nm,K,GAME,'game','track/',at=P[len(P)//2],step=.0005); IDX[nm]=[*P.min(0)[:2].tolist(),*P.max(0)[:2].tolist(),nt,by]
        for x,s,e in((a,-1.,ea),(b,1.,eb)):
            if e and x!=0: o,X,Y,Zz,_=R.frame(x,x+s); X=np.r_[X[:2],0]/np.hypot(*X[:2]); add('mod/portal_%d'%g.integers(2),M4(X,np.cross(Z,X),Z,R.p(x+s*.55)),TU)
        info.append(((round(a0),round(b0)),'masonry %d of %d'%(kd.sum(),n),'niches',int(nic.sum())))
    json.dump(IDX,open(PK+'track/index.json','w')); [print(*i) for i in info]; print('masts between tunnels',[(round(a),round(b),[round(x) for x in r]) for a,b,r in S])
    siding(R,W,TU)
    for nm,D in(('track',W),('tunnel',TU)): np.savez(PL+nm+'.npz',**{k.replace('/','__'):np.array(v,np.float32) for k,v in D.items()}); print(nm,{k.replace('mod/',''):len(v) for k,v in D.items()})
    print(round(time.time()-t0),'s')
SIDING=(252.37,300.36,253.,273.)                                                    # the cave of the hidden siding (st_siding.py): its rock stands from the first to the second metre; its own rails lie between the third and the fourth
def open_rails(K,xs):
    """where the points of the siding are, the strip has no rails"""
    for j in(-2,-1): x=xs[np.arange(len(K.Q[j]))//len(RP)]; k=(x<SIDING[2]-1e-6)|(x>SIDING[3]-1e-6); K.Q[j]=K.Q[j][k]; K.QM[j]=K.QM[j][k]
def open_cables(K,x):
    """in the cave the three cables run along the wall of the siding"""
    m=(len(x)-1)*8; y=np.r_[x[np.arange(m)//8],np.full(8,-1.),np.full(8,1e9)]; k=(y<252.79)|(y>300.29)
    for j in(-3,-2,-1): K.Q[j]=K.Q[j][k]; K.QM[j]=K.QM[j][k]
def siding(R,W,TU):
    """makes room for the cave: takes out the pieces of the tube, moves the ring of the masonry to its beginning, hangs hooks and lamps on the new wall, takes sleepers and stones away under the points. Nothing outside of metre 252 to 304 changes"""
    from lines import aside; u=np.arange(200.,350.,.05); P=R.p(u)
    def at(D,n):
        """metre of every piece, -1 for those that lie elsewhere"""
        q=np.array([m[:,3] for m in D[n]]); d=np.linalg.norm(q[:,None,:2]-P[None,:,:2],axis=2); i=d.argmin(1); return np.where((d.min(1)<.6),u[i],-1.)
    for n in [n for n in TU if n.startswith('mod/tube_')]:
        m=at(TU,n); lo=SIDING[0]-(.5 if 'rib' not in n else .5); keep=[i for i,x in enumerate(m) if not lo<x<SIDING[1]-.5]
        if 'rib' not in n: first=[TU[n][i] for i,x in enumerate(m) if abs(x-SIDING[0])<.2]
        else: first=[]
        if first: rib=first[0].copy(); rib[:,0]/=np.linalg.norm(rib[:,0])
        if len(keep)<len(m): TU[n][:]=[TU[n][i] for i in keep]
    TU['mod/tube_rib_1'].append(rib)
    side=lambda x:R.p(x)-R.r(x)*aside(x)
    for n,last in(('mod/hooks',297.5),('mod/lamp_tunnel',299.)):
        q=[]
        for i,x in enumerate(at(TU,n)):
            if not SIDING[0]<x<SIDING[1]: q.append(TU[n][i]); continue
            if x>last: continue
            a,b=side(x),side(x+1.); X=(b-a)/np.linalg.norm(b-a); Y=np.cross(Z,X); Y/=np.linalg.norm(Y); q.append(M4(X,Y,np.cross(X,Y),a))
        TU[n][:]=q
    n='mod/ceil'; TU[n][:]=[M for M,x in zip(TU[n],at(TU,n)) if not 254<x<299]
    for n in [n for n in W if 'panel' in n or n.startswith('ballast')]:
        m=at(W,n); lo=254.1-.3; hi=270.84+.3; flip=[M[:,1]@(R.p(262.)-R.p(261.))<0 for M in W[n]]; m=np.where(np.array(flip)&(m>0),m-PAN,m); keep=[i for i,x in enumerate(m) if not lo<x<hi]
        if len(keep)<len(m): W[n][:]=[W[n][i] for i in keep]
def old():
    """of the great bridge only the stone edge stays, its rails and wires belong to the new line now"""
    for nm in sorted(os.listdir(PK)):
        if nm.startswith(('track_','portal_kit')) and nm.endswith('.glm'):
            H,v,n,c,f=glm.read(PK+nm); p=[q for q in H['parts'] if q[0]=='coping']
            if p: f=np.concatenate([f[a:a+k] for _,a,k in p]); u=np.unique(f); r=np.zeros(len(v),int); r[u]=np.arange(len(u)); out='edge_'+nm.replace('track_','')[:-4]; by=glm.write(PK+out+'.glm',v[u],n[u],c[u],r[f],[['coping',0,len(f)]],step=H['step'],cstep=H['cs'],name=out,lib=H['lib'],kind='solid',at=H['at']); print(out,len(f),by)
def split(v,l,f,far=.30):
    """cuts long triangles in halves until every edge is short"""
    for _ in range(40):
        e=np.stack([np.linalg.norm(v[f[:,(i+1)%3]]-v[f[:,i]],axis=1) for i in range(3)],1); j=e.argmax(1); big=e.max(1)>far
        if not big.any(): break
        q=f[big]; j=j[big]; a,b,c=q[np.arange(len(q)),j],q[np.arange(len(q)),(j+1)%3],q[np.arange(len(q)),(j+2)%3]; m=len(v)+np.arange(len(q)); v=np.concatenate([v,(v[a]+v[b])/2]); l=np.concatenate([l,(l[a]+l[b])/2]); f=np.concatenate([f[~big],np.stack([a,m,c],1),np.stack([m,b,c],1)])
    return v,l,f
def holes():
    """opens the ground at the tunnel mouths and paints rock around the opening. To be run after every tiles.py make"""
    G=Ground(); R=Rail(G); I=json.load(open(PK+'land/index.json')); done=0
    for x,s in [(a,-1.) for a,_ in TUNNEL if a>R.a]+[(b,1.) for _,b in TUNNEL if b<R.b]:
        o=R.p(x); d=(R.p(x+s*2)-o)*[1,1,0]; d/=np.linalg.norm(d); r=np.array([d[1],-d[0],0])
        for nm,(a,b,z,*_) in I.items():
            if not(a-4<o[0]<a+z+4 and b-4<o[1]<b+z+4): continue
            H,v,n,c,f=glm.read(PK+'land/'+nm+'.glm')
            if H.get('mouth') and any(abs(q-x)<.1 for q in H['mouth']): continue
            w=v.astype(float)+np.array(H['at'])-o; q=np.stack([w@d,w@r,w[:,2]],-1); t=q[f]; m=(t[...,0].max(1)>-1.8)&(t[...,0].min(1)<1.4)&(t[...,1].max(1)>-2.9)&(t[...,1].min(1)<2.9)&(t[...,2].max(1)>-.55)&(t[...,2].min(1)<6.2)
            if not m.any(): continue
            u,inv=np.unique(f[m],return_inverse=True); L=np.c_[n[u],c[u]].astype(float); V,L,F=split(q[u],L,inv.reshape(-1,3)); e=V[F].mean(1); op=(e[:,0]>-2.2)&(e[:,0]<1.6)&(((np.abs(e[:,1])<2.78)&(e[:,2]<2.95)&(e[:,2]>-.72))|((e[:,1]**2+(e[:,2]-2.95)**2<2.78**2)&(e[:,2]>=2.95))); F=F[~op]; st=np.unique(F); k=np.full(len(V),-1); k[st]=np.arange(len(st)); V,L,F=V[st],L[st],k[F]; up=V[:,2]>-.6; w=3+c.shape[1]; L[up,3+2]=1.; L[up,3+3]=0; L[up,3+4]=0; L[up,3+5]=0; N=L[:,:3]/np.linalg.norm(L[:,:3],axis=1,keepdims=True)
            nv=V[:,:1]*d+V[:,1:2]*r+V[:,2:]*Z+o-np.array(H['at']); v2=np.concatenate([v,nv]); n2=np.concatenate([n,N]); c2=np.concatenate([c,L[:,3:]]); assert len(H['parts'])==1; f2=np.concatenate([f[~m].astype(np.int64),F+len(v)]); info={k_:H[k_] for k_ in('name','lib','kind','at')}; by=glm.write(PK+'land/'+nm+'.glm',v2,n2,c2.astype(np.float32),f2,[[H['parts'][0][0],0,len(f2)]],step=H['step'],cstep=H['cs'],mouth=H.get('mouth',[])+[float(x)],**info); I[nm][5]=len(f2); I[nm][6]=by; done+=1; print('mouth',x,nm,'cut',int(m.sum()),'new',len(F))
    json.dump(I,open(PK+'land/index.json','w')); print('holes',done)
if __name__=='__main__':
    w=sys.argv[1:] or ['all']
    if w[0] in('parts','all'): parts()
    if w[0] in('place','all'): place()
    if w[0] in('old','all'): old()
    if w[0] in('holes','all'): holes()
