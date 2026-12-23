"""a picture of the village traffic between two rendered ones. Vehicles, legs, arms and all shadows move on ways that are known exactly:
every point is carried from the picture before and the one after to its place in between; what stands in front of them stays."""
import sys,types,json,math,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2; from scipy.spatial import cKDTree
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; I_=json.load(open(B+'geo/cars.json')); info=lambda n:I_['coupe' if n.startswith('coupe') else n.split('_')[0]]
def _T(x,y,z): M=np.eye(4); M[:3,3]=x,y,z; return M
def _R(a,ax): c,s=math.cos(a),math.sin(a); M=np.eye(4); i,j=dict(X=(1,2),Y=(2,0),Z=(0,1))[ax]; M[i,i]=M[j,j]=c; M[j,i]=s; M[i,j]=-s; return M
tm=lambda f:f-1000 if f>=900 else f                                                      # pictures 900 to 999 are the moments just before picture 0
class Drive:
    def __init__(s,n,way,d0,v,fps=25.,near=False,driver='driver',guests=(),seed=1):
        s.n,s.way,s.I,s.fps=n,way,info(n),fps; s.d=v if callable(v) else (lambda f:d0+v*f/fps); g=np.random.default_rng(seed); s.w=[(g.uniform(.5,2.6),g.uniform(0,6.28)) for _ in range(4)]; s.h=s.I['size']; ALL.append(s)
    def add(s,*a): pass
    def at(s,f):
        f=tm(f); fa,ra=s.I['axles'][0][0],s.I['axles'][1][0]; t=f/s.fps; k=.0022 if s.n=='bus_body' else .0016; roll=k*sum(math.sin(w*4*t+p) for w,p in s.w[:2])*1.6; M,_=s.way.stand(float(s.d(f)),fa,ra); pit=k*.6*sum(math.sin(w*4.6*t+p) for w,p in s.w[2:]); z=.35; return M@_T(0,0,z)@_R(roll,'Y')@_R(pit,'X')@_T(0,0,-z)
class Stroll:
    def __init__(s,n,way,d0,pace=1.,fps=25.,tag='',back=False):
        q=np.load(B+f'lib/walk/{n}.npz'); s.D=q['D']; s.S=float(q['S']); s.n=n; s.way=way; s.v=s.S/1.06*pace; s.d0=d0; s.fps=fps; p=np.load(B+f'geo/walkv/{n}.npz'); s.p=np.c_[p['v'],np.ones(len(p['v']),np.float32)]; s.i=p['i']; s.q=p['w']; s.C={}; ALL.append(s)
    def add(s,*a): pass
    def dist(s,f): return s.d0+s.v*tm(f)/s.fps
    def at(s,f):
        d=s.dist(f); p=s.way.at(d); h=(s.way.at(d+.35)-s.way.at(d-.35))[:2]; return _T(*(p+[0,0,.008]))@_R(math.atan2(h[0],-h[1]),'Z')
    def points(s,f):
        if f not in s.C:
            u=(s.dist(f)/s.S)%1.*len(s.D); i=int(u); w=u-i; D=s.D[i%len(s.D)]*(1-w)+s.D[(i+1)%len(s.D)]*w; x=np.zeros((len(s.p),3),np.float32)
            for k in range(4): x+=np.einsum('nij,nj->ni',D[s.i[:,k]],s.p)*s.q[:,k,None]
            M=s.at(f); s.C={k:v for k,v in list(s.C.items())[-5:]}; s.C[f]=x@M[:3,:3].T+M[:3,3]
        return s.C[f]
class Car(Drive):
    """one vehicle of the train: two pivots run on the curve"""
    def __init__(s,k,d0,v): from layout import rail,RZ; s.k,s.d0,s.v,s.rail,s.RZ=k,d0,v,rail,RZ; s.p,s.h=(3.10,(1.62,6.95,6.2)) if k==0 else (6.5,(1.62,9.5,4.5)); s.n='loco' if k==0 else 'coach'; s.C={}
    def at(s,f):
        if f not in s.C:
            d=s.d0+s.v*f-(0 if s.k==0 else 15.9+18.9*(s.k-1)); a,b=s.rail([d+s.p])[0][0][:2],s.rail([d-s.p])[0][0][:2]; y=(a-b)/np.linalg.norm(a-b); c=(a+b)/2; M=np.eye(4); M[:3,0]=y[1],-y[0],0; M[:3,1]=y[0],y[1],0; M[:3,3]=c[0],c[1],s.RZ; s.C[f]=M
        return s.C[f]
N8=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]
def shift(A,oy,ox):
    """the picture moved by one pixel, the edge repeated"""
    return np.roll(np.pad(A,((1,1),(1,1)),'edge'),(oy,ox),(0,1))[1:-1,1:-1]
def calm(K,dx,dy,zf,on):
    """way of every point without its noise: a point that does not belong to the thing all round it joins it, ways are smoothed by the middle value within one thing"""
    solid=(K>0)&(K<100)&(K!=99); n=sum(shift(solid.astype(np.uint8),*q) for q in N8); miss=on&~solid&(n>=5)
    if miss.any():
        a,b=np.nonzero(miss); H,W=K.shape; ks=np.stack([np.where(solid[np.clip(a+oy,0,H-1),np.clip(b+ox,0,W-1)],zf[np.clip(a+oy,0,H-1),np.clip(b+ox,0,W-1)],1e9) for oy,ox in N8]); j=np.argsort(ks,0)[1]; oy,ox=np.array(N8).T; ia,ib=np.clip(a+oy[j],0,H-1),np.clip(b+ox[j],0,W-1)
        for A in(K,dx,dy,zf): A[a,b]=A[ia,ib].copy()
        solid=(K>0)&(K<99)
    same=np.ones(K.shape,bool)
    for q in N8: same&=shift(K,*q)==K
    m=same&solid
    for A in(dx,dy):
        d=cv2.medianBlur(A.astype(np.float32),5); w=m&(np.abs(d-A)<np.maximum(3.,.2*np.abs(d))*8); A[w]=d[w]
    return K,dx,dy,zf
def dots(R):
    """single points brighter, darker or thinner than everything round them are holes of the method, not of the picture"""
    for _ in range(2):
        L=np.stack([R[...,:3].mean(-1),R[...,3]]); N=np.stack([np.stack([shift(v,*q) for q in N8]) for v in L]); lo,hi=N.min(1),N.max(1); me=np.median(N,1); bad=(L[0]>hi[0]*1.06+.004)|(L[0]<lo[0]*.94-.004)|(L[1]>hi[1]+.03)|(L[1]<lo[1]-.03)
        if not bad.any(): break
        a,b=np.nonzero(bad); H,W=bad.shape; C=np.stack([R[np.clip(a+oy,0,H-1),np.clip(b+ox,0,W-1)] for oy,ox in N8]); R[a,b]=np.median(C,0)
    return R
ALL=[]
def load(clip):
    if isinstance(clip,tuple): return [Car(k,*clip) for k in range(9)]                     # the train: where it is at picture 0, metres per picture
    global ALL; T=types.ModuleType('traffic'); T.Drive,T.Stroll=Drive,Stroll; sys.modules['traffic']=T; ALL.clear(); g=dict(kv=dict(clip=clip),MOV=[],UPD=[],np=np,math=math); exec(open(B+'py/mv_village.py').read(),g); return list(ALL)
def probe(A,u,v,out):
    """values of a picture at a list of places (the list folded, because a picture may not be higher than 32766 rows)"""
    n=len(u); m=-n%1024; q=lambda w:np.r_[w,np.zeros(m,np.float32)].astype(np.float32).reshape(-1,1024); return cv2.remap(A,q(u),q(v),interpolation=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=out).ravel()[:n]
class Moves:
    def __init__(s,S,clip,sun=160.,el=37.):
        s.S=S; s.O=load(clip); az,e=np.radians(sun),np.radians(el); s.L=np.array([-np.sin(az),-np.cos(az),0])/np.tan(e)                                    # way of a shadow per metre of height
        s.L[2]=-1.; s.M={}
    def world(s,sl,z): S=s.S; X=S.D[sl].astype(np.float64)*np.minimum(z,3e4)[...,None]; return X+S.E
    def zone(s,o,f,X,m=.35):
        """ground and grass that the shadow of a vehicle can reach: from there towards the sun the way meets its box, or it lies close beside it. Also where that is in the frame of the vehicle"""
        M=o.at(f); q=(X-M[:3,3])@M[:3,:3]; v=(-s.L)@M[:3,:3]; hx,hy,hz=o.h; hit=(np.abs(q[:,0])<hx+1.)&(np.abs(q[:,1])<hy+1.)&(np.abs(q[:,2])<.8); near=np.flatnonzero(~hit&(np.hypot(q[:,0],q[:,1])<hy+hz*1.6+2.)&(q[:,2]<hz)&(q[:,2]>-1.5)); w=q[near]; h=np.zeros(len(near),bool)
        for t in np.linspace(.03,hz+1.,30): u=w+v*t; h|=(np.abs(u[:,0])<hx+m)&(np.abs(u[:,1])<hy+m)&(u[:,2]<hz+m)&(u[:,2]>-.3)
        hit[near[h]]=True; return hit,q
    def place(s,X):
        """where a point of the world is in the picture"""
        S=s.S; q=X-S.E; z=np.maximum(q@S.F,.2); return (S.W/2+S.FL*(q@S.R)/z-.5).astype(np.float32),(S.H/2-S.FL*(q@S.U)/z-.5).astype(np.float32)
    def under(s,o,f,g0,g1,sl,A,B_,so):
        """shadows of the vehicles at f: every point of the ground looks up what lay at the same place beside the vehicle in the two rendered pictures. Grass and other things that stand up keep their place and fade from one to the other"""
        S=s.S; t=(tm(f)-tm(g0))/(tm(g1)-tm(g0)); X=s.world(sl,S.Z[sl]).reshape(-1,3); free=np.flatnonzero(~so.ravel()); H,W=so.shape; a=o[...,3].ravel().copy(); c=o[...,:3].reshape(-1,3).copy(); y0,x0=sl[0].start,sl[1].start
        for n in s.O:
            if not isinstance(n,Drive): continue
            M=n.at(f); j=free[np.hypot(X[free,0]-M[0,3],X[free,1]-M[1,3])<n.h[1]+n.h[2]*1.6+3.]
            if not len(j): continue
            hit,q=s.zone(n,f,X[j]); j,q=j[hit],q[hit]
            if not len(j): continue
            num=np.zeros(len(j)); den=np.zeros(len(j)); ns=np.zeros(len(j)); ds=np.zeros(len(j))
            for (L,V),g,w in((A,g0,1-t),(B_,g1,t)):
                N=n.at(g); u,v=s.place(q@N[:3,:3].T+N[:3,3]); l=probe(L*V,u-x0,v-y0,0.); e=probe(V,u-x0,v-y0,1.); e=np.where(e<.35,0.,e); num+=w*np.where(e>0,l,0); den+=w*e; ns+=w*(L*V).ravel()[j]; ds+=w*V.ravel()[j]
            flat=(np.abs(q[:,2])<.16)|(S.ix[sl].ravel()[j]!=9)&(np.abs(q[:,2])<.7); sure=flat&(den>.02); moved=num/np.maximum(den,1e-6); still=ns/np.maximum(ds,1e-6); r=np.where(sure,moved,np.where(ds>.02,still,np.where(den>.02,moved,a[j]))); lost=np.flatnonzero(flat&~sure)
            if len(lost) and sure.any():                                                       # right beside the body neither picture shows the ground: it takes the value of the ground next to it
                m=np.ones(H*W,np.uint8); m[j[sure]]=0; d,lb=cv2.distanceTransformWithLabels(m.reshape(H,W),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1); u[lb.ravel()[j[sure]]]=moved[sure]; k=d.ravel()[j[lost]]<14; r[lost[k]]=u[lb.ravel()[j[lost[k]]]]
            a[j]=r; c[j]=0.
        return np.dstack([c.reshape(H,W,3),a.reshape(H,W)]).astype(np.float32)
    def cls(s,g,f,sl,T,c,z):
        """for the pixels of a rendered piece: what they belong to (0 nothing, n vehicle or person, 100+n its shadow) and where they are at f"""
        S=s.S; a=1-T; lu=c.max(-1); on=(a>.02)|(lu>1e-3); h,w=a.shape; K=np.zeros((h,w),np.int16); P=np.zeros((h,w,3),np.float64); X=s.world(sl,z); I=np.flatnonzero(on.ravel()); x=X.reshape(-1,3)[I]; k=np.zeros(len(I),np.int16); y=x.copy(); best=np.full(len(I),1e9)
        for n,o in enumerate(s.O,1):
            M,N=o.at(g),o.at(f); q=(x-M[:3,3])@M[:3,:3]
            if isinstance(o,Drive):
                hx,hy,hz=o.h; m=(np.abs(q[:,0])<hx+.16)&(np.abs(q[:,1])<hy+.2)&(q[:,2]>.03)&(q[:,2]<hz+.3)&(best>.0); k[m]=n; y[m]=q[m]@N[:3,:3].T+N[:3,3]; best[m]=0.
            else:
                m=(np.abs(q[:,0])<.8)&(np.abs(q[:,1])<.95)&(q[:,2]>-.03)&(q[:,2]<2.1)
                if m.any():
                    A,B_=o.points(g),o.points(f); d,i=cKDTree(A).query(x[m],k=8,distance_upper_bound=.16); r=np.flatnonzero(m); t=np.isfinite(d[:,0]); r,i,d=r[t],i[t],d[t]; t=d[:,0]<best[r]; r,i,d=r[t],i[t],d[t]; k[r]=n; w_=np.where(np.isfinite(d),1/(d+.004)**2*(d<d[:,:1]+.018),0.); i=np.minimum(i,len(A)-1); y[r]=x[r]+((B_[i]-A[i])*w_[...,None]).sum(1)/w_.sum(1)[:,None]; best[r]=d[:,0]
        r=np.flatnonzero(k==0)                                                                 # shadows on the ground: back towards the sun until something is hit
        if len(r):
            xs=x[r]; bs=np.full(len(r),1e9); ks=np.zeros(len(r),np.int16); ys=xs.copy()
            for n,o in enumerate(s.O,1):
                M,N=o.at(g),o.at(f); nr=np.hypot(*(xs[:,:2]-M[:2,3]).T)<(o.h[1]+o.h[2]*1.6+3. if isinstance(o,Drive) else 5.)
                if not nr.any(): continue
                j=np.flatnonzero(nr)
                if isinstance(o,Drive): hit,q=s.zone(o,g,xs[j]); j=j[hit]; ks[j]=100+n; bs[j]=0; ys[j]=q[hit]@N[:3,:3].T+N[:3,3]
                else:
                    A,B_=o.points(g),o.points(f); z0,z1=M[2,3],N[2,3]; pa=A[:,:2]+s.L[:2]*(A[:,2:]-z0); pb=B_[:,:2]+s.L[:2]*(B_[:,2:]-z1); d,i=cKDTree(pa).query(xs[j][:,:2]-s.L[:2]*(z0-xs[j][:,2:])*0,distance_upper_bound=.25); t=np.isfinite(d)&(d<bs[j]); j,i,d=j[t],i[t],d[t]; ks[j]=100+n; bs[j]=d; ys[j,:2]=xs[j,:2]+(pb[i]-pa[i]); ys[j,2]=xs[j,2]
            k[r]=ks; y[r]=ys
        K.ravel()[I]=k; P.reshape(-1,3)[I]=y; q=P-S.E; zf=np.maximum(q@S.F,.2); u=(S.W/2+S.FL*(q@S.R)/zf-.5).astype(np.float32); v=(S.H/2-S.FL*(q@S.U)/zf-.5).astype(np.float32); yy,xx=np.mgrid[sl[0],sl[1]].astype(np.float32); dx,dy=u-xx,v-yy
        solid=(K>0)&(K<100); fr=on&~solid&(lu>.02*np.maximum(a,.02)*max(float(np.median(lu[solid])) if solid.any() else 1.,1e-3)*4)                # soft edges in motion: they go with what is next to them
        if solid.any():
            D,lb=cv2.distanceTransformWithLabels((~solid).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); t=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(solid.ravel()); t[lb.ravel()[r]]=r; j=t[lb.ravel()].reshape(h,w); m=fr&(D<max(40.,.03*S.W)); dx[m]=dx.ravel()[j[m]]; dy[m]=dy.ravel()[j[m]]; K[m]=K.ravel()[j[m]]; zf[m]=zf.ravel()[j[m]]
        left=on&(K==0); dx[left]=dy[left]=0.; K[left]=99; K,dx,dy,zf=calm(K,dx,dy,zf,on); return on,K,dx,dy,zf
    def carry(s,g,f,sl):
        """the piece of picture g as it looks at f: light, what comes through, depth, trust"""
        S=s.S; y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop; H,W=y1-y0,x1-x0; C=np.zeros((H,W,4),np.float32); KS=np.zeros((H,W),np.int16); ZB=np.full((H,W),1e9,np.float32); DX=np.zeros((H,W),np.float32); DY=np.zeros((H,W),np.float32); KT=np.zeros((H,W),np.int16); cars=[100+n for n,o in enumerate(s.O,1) if type(o) is Drive]
        for q,T,c,z in s.parts(g):
            on,K,dx,dy,zf=s.cls(g,f,q,T,c,z); o=(slice(q[0].start-y0,q[0].stop-y0),slice(q[1].start-x0,q[1].stop-x0)); C[o][...,:3]=c; C[o][...,3]=1-T; KS[o]=np.where(on,K,KS[o]); I=np.flatnonzero((on&~np.isin(K,cars)).ravel()); w=q[1].stop-q[1].start; yy,xx=np.divmod(I,w); tx=xx+o[1].start+dx.ravel()[I]; ty=yy+o[0].start+dy.ravel()[I]; k=K.ravel()[I]; zz=zf.ravel()[I]+np.where(k>=99,2.e3,0.)
            for ox,oy in((0,0),(.5,0),(0,.5),(-.5,0),(0,-.5)):                                                              # nearest thing wins; half steps close the gaps
                ix,iy=np.round(tx+ox).astype(int),np.round(ty+oy).astype(int); m=(ix>=0)&(ix<W)&(iy>=0)&(iy<H); r=np.flatnonzero(m); r=r[np.argsort(-zz[r],kind='stable')]; a,b=iy[r],ix[r]; e=zz[r]+(0 if ox==oy==0 else .02); u=e<ZB[a,b]; r,a,b,e=r[u],a[u],b[u],e[u]; ZB[a,b]=e; DX[a,b]=dx.ravel()[I][r]; DY[a,b]=dy.ravel()[I][r]; KT[a,b]=k[r]; u=ZB[a,b]!=e.astype(np.float32); a,b,r=a[~u],b[~u],r[~u]; DX[a,b]=dx.ravel()[I][r]; DY[a,b]=dy.ravel()[I][r]; KT[a,b]=k[r]
        for _ in range(2):                                                                         # single stray points take the way of their neighbours
            md=cv2.medianBlur(np.minimum(ZB,5e3),3); bad=np.abs(np.minimum(ZB,5e3)-md)>.03+.003*np.minimum(md,300); a,b=np.nonzero(bad)
            if not len(a): break
            be=np.full(len(a),1e9,np.float32); ia,ib=a.copy(),b.copy()
            for oy in(-1,0,1):
                for ox in(-1,0,1):
                    if ox or oy: q,r=np.clip(a+oy,0,H-1),np.clip(b+ox,0,W-1); e=np.abs(np.minimum(ZB[q,r],5e3)-md[a,b]); u=e<be; be[u]=e[u]; ia[u]=q[u]; ib[u]=r[u]
            ZB[a,b],DX[a,b],DY[a,b],KT[a,b]=ZB[ia,ib].copy(),DX[ia,ib].copy(),DY[ia,ib].copy(),KT[ia,ib].copy()
        for _ in range(2):                                                                         # small gaps between points that moved apart
            on=ZB<1e8; n=sum(shift(on.astype(np.uint8),*q) for q in N8); a,b=np.nonzero(~on&(n>=5))
            if not len(a): break
            z8=np.stack([ZB[np.clip(a+oy,0,H-1),np.clip(b+ox,0,W-1)] for oy,ox in N8]); j=np.argsort(z8,0)[1]; oy,ox=np.array(N8).T; ia,ib=np.clip(a+oy[j],0,H-1),np.clip(b+ox[j],0,W-1); ZB[a,b],DX[a,b],DY[a,b],KT[a,b]=ZB[ia,ib].copy(),DX[ia,ib].copy(),DY[ia,ib].copy(),KT[ia,ib].copy()
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); on=ZB<1e8; mx,my=xx-DX,yy-DY; R=cv2.remap(C,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); ks=KS[np.clip(np.round(my),0,H-1).astype(int),np.clip(np.round(mx),0,W-1).astype(int)]; same=(ks%100)==(KT%100); w=np.where(on,np.where(same,1.,.08),0.).astype(np.float32); out=(mx+x0<.6)|(mx+x0>S.W-1.6)|(my+y0<.6)|(my+y0>S.H-1.6); w=np.where(out,w*.01,w).astype(np.float32); R=dots(np.maximum(R,0)*on[...,None]); body=cv2.dilate(((KS>0)&(KS<99)).astype(np.uint8),np.ones((3,3),np.uint8))>0; s.low=(np.where(body,0,C[...,3]).astype(np.float32),(~body).astype(np.float32)); return R,np.where(ZB>1e3,np.where(on,ZB-2e3,1e10),ZB),w,KT,on
    def make(s,f,g0,g1,parts):
        S=s.S; s.parts=parts; Q=parts(g0)+parts(g1)
        if not Q: return []
        y0=max(min(q[0][0].start for q in Q)-2,0); y1=min(max(q[0][0].stop for q in Q)+2,S.H); x0=max(min(q[0][1].start for q in Q)-2,0); x1=min(max(q[0][1].stop for q in Q)+2,S.W); sl=np.s_[y0:y1,x0:x1]
        A,za,wa,ka,oa=s.carry(g0,f,sl); la=s.low; B_,zb,wb,kb,ob=s.carry(g1,f,sl); lb=s.low; t=(tm(f)-tm(g0))/(tm(g1)-tm(g0)); solid=lambda k:(k>0)&(k<99); wa=wa*(1-t); wb=wb*t; sa,sb=solid(ka),solid(kb); wa=np.where(sb&~sa,wa*.02,wa); wb=np.where(sa&~sb,wb*.02,wb); near=np.abs(za-zb)<.045+.0035*np.minimum(za,300.); wa=np.where(sa&sb&~near&(za>zb),wa*.05,wa); wb=np.where(sa&sb&~near&(zb>za),wb*.05,wb)
        n=wa+wb; k=n[...,None]>1e-6; o=np.where(k,(A*wa[...,None]+B_*wb[...,None])/np.maximum(n,1e-6)[...,None],0); only=(oa^ob); z=np.where(wa>=wb,za,zb); so=np.where(wa>=wb,sa,sb); o=dots(o.astype(np.float32)); o=s.under(o,f,g0,g1,sl,la,lb,so) if any(type(q) is Drive for q in s.O) else o; o=s.seams(o,g0,g1,sl); Zs=S.Z[sl]; vis=np.where(so&(Zs<z-np.maximum(.22,.006*z)),0.,1.).astype(np.float32); vis=cv2.GaussianBlur(vis,(0,0),.55); vis=np.where(vis>.98,1.,vis); o=o*vis[...,None]; al=np.clip(o[...,3],0,1); return [(sl,(1-al).astype(np.float32),o[...,:3].astype(np.float32),np.where(so&(al>.3),z,1e10).astype(np.float32))]
    def seams(s,o,g0,g1,sl):
        """a thin gap in the thing (between two legs, say) that is in neither rendered picture is closed with what is beside it"""
        k5=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)); H,W=o.shape[:2]; have=np.zeros((H,W),np.float32); al=np.clip(o[...,3],0,1)
        for g in(g0,g1):
            a=np.zeros((H,W),np.float32)
            for q,T,c,z in s.parts(g): a[q[0].start-sl[0].start:q[0].stop-sl[0].start,q[1].start-sl[1].start:q[1].stop-sl[1].start]=1-T
            have=np.maximum(have,cv2.dilate(cv2.morphologyEx(a,cv2.MORPH_CLOSE,k5)-a,np.ones((9,9),np.uint8)))
        cl=cv2.morphologyEx(al,cv2.MORPH_CLOSE,k5); m=np.where((cl-al>.04)&(cl>.5)&(have<.25*(cl-al)+.02),1.,0.).astype(np.float32)
        if not m.any(): return o
        w=((al>.93)&(m==0)).astype(np.float32); n=cv2.GaussianBlur(w,(0,0),1.6); L=cv2.GaussianBlur(o[...,:3]*w[...,None],(0,0),1.6)/np.maximum(n,1e-4)[...,None]; m=np.where(n>.02,m,0.); new=np.concatenate([L*cl[...,None],cl[...,None]],-1); return np.where(m[...,None]>0,new,o).astype(np.float32)
